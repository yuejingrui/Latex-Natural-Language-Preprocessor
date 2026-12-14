"""High-precision surface decisions, followed by mechanical validation of model replies."""
from collections import Counter
import re

from .features import SYMBOL, bare_clause, extract, small_formula, surface, terms
from .inputs import check


def units(catalog, targets):
    return {unit for k in targets for unit in catalog[k]['units']}


def type_context(view, node, names, arguments):
    """Names supported by an argument type or an instance for those arguments."""
    result = set()
    for ref in node['refs']:
        var = view['bindings'][ref]
        if names[ref] in arguments:
            result.update(extract(var['type'])['symbols'])
        elif (var.get('binder_info') == 'Lean.BinderInfo.instImplicit'
              and not var.get('is_proposition') and ref in view['catalog']):
            participants = {names[p] for p in view['catalog'][ref]['refs']}
            if participants.intersection(arguments):
                result.update(participants)
    return result - set(arguments)


def direct_match(block, view):
    """Restrict automatic decisions to complete short clauses with an unambiguous reading."""
    text = bare_clause(block['text'])
    exact = small_formula(text)
    descriptor = re.fullmatch(rf"({SYMBOL})\s+(?:is\s+)?([a-zA-Z]{{3,}})", text)
    relation = re.fullmatch(rf"({SYMBOL})\s+is\s+(?:({SYMBOL})\s*-\s*)?([A-Za-z]{{3,}})\s+to\s+({SYMBOL})", text)
    if not (exact or descriptor or relation):
        return None
    if block['role'] == 'declaration' or block['features']['cues'] and set(block['features']['cues']) - {'condition', 'result'}:
        return None
    if descriptor and (not terms(descriptor[2]) or descriptor[2].lower() in {'not', 'never', 'nil'}):
        return None
    names = {k: surface(v['name']).strip() for k, v in view['bindings'].items()}
    count = Counter(names.values())
    hits = []
    for key, node in view['catalog'].items():
        if node['kind'] not in ('atom', 'outer') or node['role'] == 'declaration':
            continue
        expr = node.get('expression', node['text'])
        refs = [names[k] for k in node['refs']]
        if exact:
            if small_formula(expr) != exact:
                continue
            symbols = re.findall(SYMBOL, text)
            if not symbols or any(count[s] != 1 or s not in refs for s in symbols):
                continue
            reason = '完整短公式逐项相同，显式变量各有唯一同名绑定'
        elif relation:
            left, qualifier, word, right = relation.groups()
            head = (node.get('predicate') or '').split('.')[-1]
            if word.lower() != head.lower() or not terms(word):
                continue
            arguments = ([qualifier] if qualifier else []) + [left, right]
            tokens = surface(expr).split()
            if (len(tokens) <= len(arguments) or tokens[0].split('.')[-1] != head
                    or tokens[-len(arguments):] != arguments):
                continue
            if not all(count[s] == 1 and s in refs for s in tokens[1:]):
                continue
            # Leading parameters must be directly referenced type context, never extra operands.
            context = type_context(view, node, names, arguments)
            if not set(tokens[1:-len(arguments)]) <= context:
                continue
            reason = f'完整关系词 {word} 与有序参数 {", ".join(arguments)} 一致，前置参数限于类型背景'
        else:
            subject, adjective = descriptor.groups()
            if subject not in refs or count[subject] != 1:
                continue
            head = (node.get('predicate') or '').split('.')[-1]
            word = re.sub(r'^Is(?=[A-Z])', '', head)
            if word.lower() != adjective.lower():
                continue
            tokens = surface(expr).split()
            if (len(tokens) < 2 or tokens[0].split('.')[-1] != head or
                    not re.fullmatch(r"[\w.]+", tokens[0]) or tokens[-1].lstrip('⇑↑') != subject):
                continue
            context = type_context(view, node, names, [subject])
            if not all(count[p] == 1 and p in refs and p in context for p in tokens[1:-1]):
                continue
            reason = f'简单主谓短句，{subject} 的同名绑定唯一且为末参数，{adjective} 在谓词名中完整出现'
        hits.append((key, reason))
    if len(hits) != 1:
        return None
    target, reason = hits[0]
    return dict(blocks=[block['id']], targets=[target], status='matched', by='program',
                reason=reason, remaining='')


def decide(case, candidates):
    view = case['views'][case['active']]
    fixed = []
    for b in case['nl']['blocks']:
        if candidates[b['id']]['attached']:
            continue
        item = direct_match(b, view)
        if item:
            fixed.append(item)
    count = Counter(k for it in fixed for k in it['targets'])
    return [it for it in fixed if count[it['targets'][0]] == 1]


def undecided(block, reason):
    return dict(blocks=[block], targets=[], status='undetermined', by='unresolved',
                reason=reason, remaining=reason)


def _strings(value):
    return (isinstance(value, list) and all(isinstance(k, str) and k.strip() for k in value)
            and len(value) == len(set(value)))


def validate_row(raw, allowed, catalog, locked):
    check(isinstance(raw, dict), '输出行不是对象')
    blocks, targets = raw.get('blocks'), raw.get('targets')
    check(_strings(blocks) and blocks and set(blocks) <= allowed, '块号无效或试图改动程序结果')
    check(_strings(targets) and set(targets) <= catalog.keys(), '目标不存在或重复')
    status = raw.get('status')
    check(status in ('matched', 'partial', 'undetermined'), '状态无效')
    check(bool(targets) == (status != 'undetermined'), '状态与目标数量不符')
    reason = raw.get('reason')
    remaining = raw.get('remaining')
    check(isinstance(reason, str) and reason.strip() and isinstance(remaining, str), '需要文字理由')
    check((status != 'partial' or remaining.strip()) and (status != 'matched' or not remaining.strip()),
          '局部判断须保留未判定原因，完整判断的剩余项应为空')
    coverage = Counter(u for key in targets for u in catalog[key]['units'])
    check(all(n == 1 for n in coverage.values()), '同一行重复选择了父树和内部位置')
    check(not coverage.keys() & locked, '与程序锁定位置重叠')
    return dict(blocks=blocks, targets=targets, status=status, by='model', reason=reason,
                remaining=remaining or (reason if status == 'undetermined' else ''))


def merge(case, fixed, reply=None, absent='未启用模型'):
    """Keep valid rows. No guessing, no retries to make a model agree with program output."""
    catalog = case['views'][case['active']]['catalog']
    order = {b['id']: i for i, b in enumerate(case['nl']['blocks'])}
    locked = units(catalog, [key for row in fixed for key in row['targets']])
    allowed = order.keys() - {b for row in fixed for b in row['blocks']}
    accepted, errors = [], []
    if reply is not None:
        if not isinstance(reply, dict) or not isinstance(reply.get('matches'), list):
            errors.append('模型返回缺少 matches 数组')
        else:
            for i, raw in enumerate(reply['matches']):
                try:
                    accepted.append(validate_row(raw, allowed, catalog, locked))
                except ValueError as e:
                    errors.append(f'第 {i + 1} 行无效，{e}')
    nblocks = Counter(b for row in accepted for b in row['blocks'])
    keys_by_unit = {}
    for i, row in enumerate(accepted):
        for key in row['targets']:
            for u in catalog[key]['units']:
                keys_by_unit.setdefault(u, []).append((key, i))
    conflicts, disputed = set(), {}
    for u, owners in keys_by_unit.items():
        if len({key for key, _ in owners}) <= 1:
            continue
        clear = {key for key, i in owners if accepted[i]['status'] == 'matched'}
        partial = {key for key, i in owners if accepted[i]['status'] == 'partial'}
        # A tentative internal reference must not erase an independent full decision.
        if (len(clear) == len(partial) == 1 and clear != partial
                and all(nblocks[b] == 1 for _,i in owners for b in accepted[i]['blocks'])):
            for key, i in owners:
                if key in partial:
                    disputed.setdefault(i, set()).add(u)
        else:
            conflicts.update(i for _, i in owners)
            errors.append(f'不同原文行同时取整树和内部节点 {u}')
    rows = list(fixed)
    for i, row in enumerate(accepted):
        if any(nblocks[b] != 1 for b in row['blocks']):
            errors.append('同一块出现多个模型判定 ' + ', '.join(row['blocks']))
        elif i in conflicts:
            continue
        elif i in disputed:
            affected = sorted(disputed[i])
            description = ('模型的部分候选 ' + ' + '.join(row['targets']) +
                           ' 与另一行明确定位的范围重叠，涉及 ' + '、'.join(affected) + '。未采用该候选。')
            rows.append(dict(blocks=row['blocks'], targets=[], status='undetermined', by='unresolved',
                             reason=description, remaining=row['remaining'], disputed=row,
                             conflicting_units=affected))
        else:
            rows.append(row)
    covered = {b for row in rows for b in row['blocks']}
    for key in (key for key in order if key not in covered):
        reason = absent if reply is None else '模型遗漏或引用、范围校验失败'
        rows.append(undecided(key, reason))
        if reply is not None:
            errors.append(f'{key} 无有效模型行')
    rows.sort(key=lambda r: min(order[b] for b in r['blocks']))
    return rows, errors


def resolve_paths(case, rows):
    catalog = case['views'][case['active']]['catalog']
    used = Counter(k for row in rows for k in row['targets'])
    for row in rows:
        row['locations'] = [
            dict(key=key, mode=catalog[key]['mode'], view=case['active'], paths=catalog[key]['paths'],
                 within=catalog[key]['within'], scope=catalog[key]['scope'], binders=catalog[key]['binders'],
                 units=catalog[key]['units'], shared=used[key] > 1)
            for key in row['targets']]
    return rows
