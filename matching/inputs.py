"""Read the existing NL and Lean projections without rewriting either."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

from .features import extract


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def check(condition, description):
    if not condition:
        raise ValueError(description)


def compact(text):
    return ''.join(text.split())


def natural(data, source):
    offsets = [i for i, ch in enumerate(source) if not ch.isspace()]
    plain = compact(source)
    pos, seen = 0, set()
    blocks, declarations, prefixes = [], [], {}
    for sentence in data['sentences']:
        prefix = sentence.get('prefix', '')
        prefixes[sentence['id']] = prefix
        check(plain.startswith(compact(prefix), pos), '句前缀与原文不符')
        pos += len(compact(prefix))
        for b in sentence['blocks']:
            key = b['id']
            check(key not in seen and isinstance(key, str) and key, '块号重复或为空')
            seen.add(key)
            chunk = compact(b['text'])
            end = pos + len(chunk)
            check(chunk and plain[pos:end] == chunk, f'{key} 与原文不符')
            declared = b.get('declaration_spans') or []
            declarations.extend(declared)
            cues = extract(b['text'], declarations)
            cues['declared'] = extract('', declared)['declared']
            blocks.append(dict(b, sentence=sentence['id'], span=[pos, end],
                               source_span=[offsets[pos], offsets[end - 1] + 1], features=cues))
            pos = end
    check(pos == len(plain) and blocks, '原文覆盖不完整')
    warnings, known = [], {}
    relations = data.get('relations', [])
    for rel in relations:
        rid, within = rel['id'], rel.get('within')
        check(rid not in known and rid not in seen, f'{rid} 重复引用 ID')
        if within is not None and within not in seen:
            warnings.append(f'{rid} 附着头无效 {within}')
        for arg in rel['args']:
            if arg not in seen and arg not in known:
                warnings.append(f'{rid} 引用了无效或前向位置 {arg}')
            if arg in known and known[arg] != within:
                warnings.append(f'{rid} within={within} 引用 {arg} within={known[arg]}')
        known[rid] = within
    return dict(blocks=blocks, relations=relations, warnings=warnings, prefixes=prefixes,
                source=source, issues=data.get('issues', []))


def _head(b):
    label = dict(forall='∀', exists='∃', exists_unique='∃!', let='let')[b['kind']]
    binders = ', '.join(f"{v['name']} : {v['type']}" for v in b['binders'])
    return label + ' ' + binders + (' := ' + b['value'] if b.get('value') else '')


def project(raw):
    """One view per catalog. A whole head owns its own head unit and the units below it."""
    catalog, names, binders = {}, {}, {}
    for comp in raw['external_components']:
        b = comp['binder']
        key = b['id']
        check(key and not key.startswith('^') and key not in catalog, f'外层组件编号重复或无效 {key}')
        check(set(comp['type_tree']['references']) <= catalog.keys(), f'{key} 的外层引用不存在或在后文才引入')
        name = b.get('display_name', b['name'])
        names[key] = name
        binders[key] = dict(b, name=name)
        catalog[key] = dict(kind='outer', role=b['role'], text=f"{name} : {b['type']}",
                            expression=b['type'], units=[key], paths=[key], scope=[],
                            refs=comp['type_tree']['references'], binders=[key], within=None,
                            predicate=comp['type_tree'].get('head'), children=[])
    blocks = {b['id']: b for b in raw['blocks']}
    rels = {r['id']: r for r in raw['relations']}
    check(len(blocks) == len(raw['blocks']) and len(rels) == len(raw['relations'])
          and not (blocks.keys() & rels.keys()), '形式节点编号冲突')
    for key, b in blocks.items():
        check(not key.startswith('^') and key not in catalog, f'非法字母 {key}')
        for var in b.get('binders', []):
            check(var['id'] not in binders, '重复变量 ID')
            names[var['id']] = var['name']
            binders[var['id']] = var
    active, visited = set(), Counter()

    def walk(key, parent, scope):
        check(key not in active, '形式树循环')
        check(key in rels or key in blocks, f'缺失的形式位置 {key}')
        active.add(key)
        visited[key] += 1
        if key in rels:
            rel = rels[key]
            check(rel['within'] == parent, f'{key} 归属不一致')
            result = [k for arg in rel['args'] for k in walk(arg, parent, scope)]
        else:
            b = blocks[key]
            check(b['within'] == parent, f'{key} 归属不一致')
            refs = b['subtree']['references']
            check(set(b['scope']) <= scope, f'{key} 作用域含不可见变量')
            check(set(refs) <= set(b['scope']) and set(refs) <= names.keys(), f'{key} 绑定引用失效')
            atom = b['kind'] == 'atom'
            introduced = {v['id'] for v in b.get('binders', [])}
            children = [] if atom else walk(b['body_root'], key, scope | introduced)
            paths = [o['node_id'] for o in b['occurrences']]
            check(paths and all(paths) and b['subtree_node_id'] in paths
                  and len(paths)==len(set(paths)), f'{key} 子树路径缺失或重复')
            common = dict(kind=b['kind'], role=b['role'], within=parent, refs=refs, scope=b['scope'],
                          binders=[x['id'] for x in b.get('binders', [])], paths=paths,
                          predicate=b['subtree'].get('head'), children=children,
                          body=b.get('body_formula'), value=b.get('value'))
            if atom:
                units = [key]
            else:
                head = '^' + key
                units = [head]
                for child in children:
                    units.extend(catalog[child]['units'])
                # A parent expression's free references include the body. Only the head text
                # and its introduced binders are reliable cues at head granularity.
                catalog[head] = dict(common, text=_head(b), units=[head], children=[], refs=[],
                                     paths=b.get('head_node_ids') or paths, body=None)
            catalog[key] = dict(common, text=b['text'] if atom else _head(b) + ' · ' + b['body_formula'],
                                units=list(dict.fromkeys(units)))
            result = [key]
        active.remove(key)
        return result

    roots = walk(raw['root'], None, set(catalog))
    check(blocks.keys() <= visited.keys(), '形式树缺少可达节点')
    # A one-child attachment can be recorded alongside a direct body_root edge.
    for key in rels.keys() - visited.keys():
        rel = rels[key]
        owner = blocks.get(rel['within'])
        check(owner and owner['kind'] != 'atom' and rel['kind'] is None
              and rel['args'] == [owner['body_root']], f'{key} 是不可达关系')
    for key, item in catalog.items():
        item['mode'] = ('type_or_context' if item['kind'] == 'outer' else
                        'head_only' if key.startswith('^') else 'whole_subtree')
        content = _head(blocks[key]) if item['children'] else item['text']
        item['features'] = extract(content)
        item['names'] = [names[v] for v in item['refs'] + item['binders'] if v in names]
    for key, b in blocks.items():
        check(visited[key] == len(b['occurrences']), f'{key} 出现次数不符')
    return dict(view=raw['view'], formula=raw['formula'], roots=roots, catalog=catalog,
                relations=raw['relations'], bindings=binders)


def identifier(value):
    check(isinstance(value, str) and re.fullmatch(r'[\w-]+', value), '输入编号须为字母、数字、横线或下划线')
    return value


def load_case(config, pid, rnd, preference='auto'):
    folder = config['formal'] / identifier(pid)
    nlp = config['rounds'][identifier(rnd)] / f'{pid}.json'
    files = [nlp, folder / 'structure.json', folder / 'conclusion/conclusion.json']
    data, structure, raw = map(read, files)
    check(all(item['id'] == pid for item in (data, structure, raw)), '两侧命题编号不一致')
    source = structure['natural_language']
    check(raw['view'] == 'original', '原始视图标签异常')
    nl = natural(data, source)
    views = {'original': project(raw)}
    expanded = folder / 'conclusion_expanded/conclusion.json'
    if expanded.is_file():
        files.append(expanded)
        projection = read(expanded)
        check(projection['id'] == pid and projection['view'] == 'expanded', '展开视图来源不一致')
        views['expanded'] = project(projection)
        outer = lambda v: {k: x for k, x in v['catalog'].items() if x['kind'] == 'outer'}
        check(outer(views['original']) == outer(views['expanded']), '两视图外层组件不一致')
    view = ('expanded' if 'expanded' in views else 'original') if preference == 'auto' else preference
    check(view in views, '本题无指定展开视图')
    return dict(id=pid, round=rnd, title=structure.get('title', pid), baseline=config['baseline'],
                nl=nl, views=views, active=view, input_hashes={str(p): sha(p) for p in files})
