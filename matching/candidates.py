"""Rank inspection ranges. Ranking never establishes a match."""
from collections import defaultdict
from math import log2

from .features import surface, terms


def attachments(nl):
    descendants, groups = {}, defaultdict(set)
    block_ids = {b['id'] for b in nl['blocks']}
    for rel in nl['relations']:
        members = set()
        for arg in rel['args']:
            if arg in block_ids:
                members.add(arg)
            else:
                members.update(descendants.get(arg, ()))
        descendants[rel['id']] = members
        parent = rel.get('within')
        if parent in block_ids:
            groups[parent].update(members - {parent})
    return {k: sorted(v) for k, v in groups.items() if v}


def index_view(view):
    catalog = view['catalog']
    fields = {}
    for key, node in catalog.items():
        features = node['features']
        values = {k: set(features[k]) for k in ('terms', 'symbols', 'operators')}
        values['symbols'].update(surface(n).strip() for n in node['names'])
        # Referencing a local definition should find the name and also the definition's cues.
        for ref in node['refs']:
            var = view['bindings'][ref]
            if var.get('id') and var.get('name'):
                values['terms'].update(terms(var['name']))
        fields[key] = values
    aliases = {v: k for k, n in catalog.items() if n['mode'] == 'head_only' and n['kind'] == 'let'
               for v in n['binders']}
    for key, node in catalog.items():
        for ref in node['refs']:
            alias = aliases.get(ref)
            if alias:
                for field in fields[key]:
                    fields[key][field].update(fields[alias][field])
    for key, node in catalog.items():
        for other in node['units']:
            for field in fields[key]:
                fields[key][field].update(fields[other][field])
    # Context features common to most nodes (typically a space or a ring) have low weight.
    freq = defaultdict(int)
    for values in fields.values():
        for field, tokens in values.items():
            for token in tokens:
                freq[field, token] += 1
    weights = {k: 1 + log2((len(fields) + 1) / (v + 1)) for k, v in freq.items()}
    return fields, weights


def score(block, node, field, weights, attached):
    features = block['features']
    shared = {k: sorted(set(features[k]) & field[k]) for k in field}
    gains = {'symbols': 1, 'terms': 2, 'operators': 0.7}
    total = sum(gains[k] * weights[k, token] for k, values in shared.items() for token in values)
    bases = (set(features['index_bases']) & field['symbols']) - set(shared['symbols'])
    if bases:
        total += sum(0.4 * weights['symbols', token] for token in sorted(bases))
        shared['index_bases'] = sorted(bases)
    cues = set(features['cues'])
    reasons = []
    if node['role'] == block['role']:
        reasons.append('角色相同')
        total += 0.5
    if node['kind'] == 'outer' and block['role'] == 'declaration':
        total += 0.6
    if node['kind'] in cues or (node['kind'] == 'exists_unique' and 'unique' in cues):
        reasons.append('量词提示')
        total += 2
    if node['mode'] == 'head_only' and attached:
        reasons.append('原文另有附属块')
        total += 2
    if node['mode'] == 'whole_subtree' and node['children']:
        if not attached and cues & {'exists', 'forall'}:
            reasons.append('量词和正文可合看')
            total += 1
        total -= 0.35 * log2(len(node['units']))
    if node['mode'] == 'head_only' and not attached and not features['declared']:
        total -= 0.5
    return round(total, 4), {k: v for k, v in shared.items() if v}, reasons


def bundles(view, block, ranked, attached):
    catalog, relations = view['catalog'], view['relations']
    result = []
    seen = set()

    def offer(keys, why):
        keys = list(dict.fromkeys(keys))
        frozen = frozenset(keys)
        if len(keys) > 1 and frozen not in seen:
            result.append(dict(targets=keys, reason=why))
            seen.add(frozen)

    related = [it['key'] for it in ranked[:6] if it['shared']]
    # For a declaration with separate restrictions, a property can be a whole branch.
    if attached or block['features']['declared'] or 'exists' in block['features']['cues']:
        for key in related:
            parent = key.removeprefix('^')
            node = catalog[parent]
            children = list(dict.fromkeys(node['children']))
            if len(children) > 1:
                for child in children:
                    offer(['^' + parent, child], '绑定头与单个完整性质分支')
    for key in related:
        node = catalog[key]
        head = node['within']
        if head and len(set(catalog[head]['children'])) > 1:
            offer(['^' + head, key], '量词头或别名与单个分支')
    for rel in relations:
        if rel['kind'] != 'and' or not all(k in catalog for k in rel['args']):
            continue
        args = rel['args']
        if len(set(related).intersection(args)) < 2:
            continue
        head = rel.get('within')
        offer(args, '同域合取分组')
        if head and '^' + head in catalog and set(args) != set(catalog[head]['children']):
            offer(['^' + head, *args], '局部绑定与合取分支')
    for key in related:
        node = catalog[key]
        if node['mode'] == 'whole_subtree':
            params = [p for p in node['refs'] if p in related and catalog[p]['kind'] == 'outer']
            conditions = [p for p in sorted(related) if catalog[p]['kind'] == 'outer'
                          and catalog[p]['role'] == 'condition' and set(catalog[p]['refs']) & set(params)]
            if block['features']['declared'] or block['role'] == 'declaration':
                offer([key, *params, *conditions], '内容与显式声明或外层限制')
    return result


def retrieve(case):
    nl, view = case['nl'], case['views'][case['active']]
    attached = attachments(nl)
    fields, weights = index_view(view)
    results = {}
    for block in nl['blocks']:
        ranked = []
        for key, node in view['catalog'].items():
            value, common, reasons = score(block, node, fields[key], weights, block['id'] in attached)
            ranked.append(dict(key=key, score=value, shared=common, reasons=reasons))
        ranked.sort(key=lambda row: (-row['score'], row['key']))
        results[block['id']] = dict(ranked=ranked, combinations=bundles(view, block, ranked, block['id'] in attached),
                                    attached=attached.get(block['id'], []))
    return results
