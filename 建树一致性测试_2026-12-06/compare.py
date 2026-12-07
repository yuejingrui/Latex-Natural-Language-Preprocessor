"""Compare saved outputs; never modify agent artifacts or regenerate trees.

The structural views are diagnostic projections, not semantic-equivalence tests.
"""
from pathlib import Path
import json
import re
from collections import Counter

BASE = Path(__file__).resolve().parent
FIELDS = ['parameters', 'definitions', 'assumptions', 'conclusion']
ALIASES = {'Eq': '=', 'Le': '≤', 'Lt': '<', 'Ge': '≥', '↦': 'Lambda'}
CORE = {'Forall', 'Exists', 'ExistsUnique', 'Iff', 'Implies', 'And', 'Or',
        'Not', 'Xor', 'Apply', 'Let', 'Eq', 'Lambda'}

def walk(x, path=()):
    yield path, x
    if isinstance(x, dict):
        for k, v in x.items():
            yield from walk(v, path + (k,))
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from walk(v, path + (i,))

def structural_view(row, limited_rewrites=False):
    operators = {o['id']: o for o in row['operators']}
    variables = {}
    def var(v):
        if v not in variables:
            variables[v] = f'v{len(variables)}'
        return variables[v]
    def expr(x):
        if isinstance(x, str):
            return '$' + var(x[1:]) if x.startswith('$') else x
        if isinstance(x, list):
            return [expr(v) for v in x]
        if not isinstance(x, dict):
            return x
        out = {}
        if 'bind' in x:
            out['bind'] = [var(v) for v in x['bind']]
        for k, v in x.items():
            if k in {'id', 'bind'}:
                continue
            if k == 'op':
                symbol = operators.get(v, {}).get('symbol', v)
                out[k] = ALIASES.get(symbol, symbol)
            else:
                out[k] = expr(v)
        if limited_rewrites and out.get('op') == '≥':
            out['op'] = '≤'
            out['args'] = list(reversed(out['args']))
        return out
    result = {k: expr(row['tree'][k]) for k in FIELDS}
    if limited_rewrites:
        def flatten(x):
            if isinstance(x, dict) and x.get('op') == 'And':
                return [v for arg in x['args'] for v in flatten(arg)]
            return [x]
        result['assumptions'] = [v for x in result['assumptions'] for v in flatten(x)]
    return result

def validate(row):
    errors, cautions = [], []
    required = {'id', 'objects', 'operators', 'tree', 'status'}
    if not required.issubset(row):
        errors.append('Missing top-level fields')
    if set(row['tree']) != set(FIELDS):
        errors.append('Tree fields differ from required schema')
    for field in FIELDS[:3]:
        if not isinstance(row['tree'][field], list):
            errors.append(f'{field} is not an array')
    objects = {o['id']: o for o in row['objects']}
    operators = {o['id']: o for o in row['operators']}
    nodes = {v['id']: (p, v) for p, v in walk(row['tree']) if isinstance(v, dict) and 'id' in v}
    ids = [row['id']] + [o['id'] for o in row['objects']] + [o['id'] for o in row['operators']] + list(nodes)
    for identity, n in Counter(ids).items():
        if n > 1:
            errors.append(f'Duplicate ID: {identity}')
    def in_scope(record, path):
        scope = record.get('scope')
        if not isinstance(scope, dict):
            return False
        owner = scope.get('at')
        if owner == row['id']:
            return True
        if owner not in nodes:
            return False
        prefix, _ = nodes[owner]
        if 'args' in scope:
            return any(path[:len(prefix)+2] == prefix+('args', i) for i in scope['args'])
        return path[:len(prefix)] == prefix
    for p, v in walk(row['tree']):
        loc = '/'.join(map(str, p))
        if isinstance(v, str) and v.startswith('$'):
            oid = v[1:]
            if oid not in objects:
                errors.append(f'Unknown object {oid} at {loc}')
            elif not in_scope(objects[oid], p):
                errors.append(f'Object outside declared scope: {oid} at {loc}')
        if not isinstance(v, dict) or 'op' not in v:
            continue
        op, args = v['op'], v.get('args')
        if not isinstance(args, list):
            errors.append(f'Node args not array at {loc}')
            continue
        if op in operators and not in_scope(operators[op], p):
            errors.append(f'Operator outside declared scope: {op} at {loc}')
        if op not in operators and op not in CORE:
            errors.append(f'Unregistered non-core operator: {op} at {loc}')
        if op == 'Let' and len(args) != 2:
            errors.append(f'Let arity must be 2, got {len(args)} at {loc}')
        if op in {'Forall', 'Exists', 'ExistsUnique'} and len(args) != 1:
            errors.append(f'Quantifier arity must be 1 at {loc}')
        if op in {'Forall', 'Exists', 'ExistsUnique', 'Let', 'Lambda'} and ('id' not in v or not v.get('bind')):
            errors.append(f'Missing binder id/bind at {loc}')
        for oid in v.get('bind', []):
            if oid not in objects:
                errors.append(f'Binder uses unknown object {oid} at {loc}')
        if op == 'Let' and args:
            for subpath, ref in walk(args[0]):
                if isinstance(ref, str) and ref.startswith('$') and ref[1:] in v.get('bind', []):
                    errors.append(f'Nonrecursive Let references newly bound object in its value: {ref} at {loc}')
    for record in row['objects'] + row['operators']:
        scope = record.get('scope')
        if not isinstance(scope, dict) or scope.get('at') not in {row['id'], *nodes}:
            errors.append(f'Invalid/unknown scope owner: {record["id"]}')
        if isinstance(scope, dict) and 'args' in scope and scope.get('at') in nodes:
            owner = nodes[scope['at']][1]
            if any(not isinstance(i, int) or i < 0 or i >= len(owner.get('args', [])) for i in scope['args']):
                errors.append(f'Invalid scope.args: {record["id"]}')
    for op in row['operators']:
        if op.get('basis') not in {'standard', row['id'], *nodes}:
            errors.append(f'Unknown operator basis: {op["id"]}')
    if row['status'] not in {'resolved', 'candidate', 'unknown'}:
        errors.append('Invalid status')
    if row['status'] in {'candidate', 'unknown'} and not row.get('issues'):
        errors.append('Missing issues for non-resolved status')
    if any(v.get('op') == 'Eq' for _, v in walk(row['tree']) if isinstance(v, dict)) and 'Eq' not in operators:
        cautions.append('Eq is used as a built-in without an operator record; v0.5 does not explicitly enumerate all built-ins')
    return {'errors': errors, 'cautions': cautions}

def diff(a, b, path=''):
    if type(a) is not type(b):
        return [{'path': path, 'a': a, 'b': b}]
    if isinstance(a, dict):
        result = []
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                result.append({'path': path+'/'+k, 'a': a.get(k), 'b': b.get(k)})
            else:
                result += diff(a[k], b[k], path+'/'+k)
        return result
    if isinstance(a, list):
        if len(a) != len(b):
            return [{'path': path+'/length', 'a': len(a), 'b': len(b)}]
        return [d for i, (x, y) in enumerate(zip(a, b)) for d in diff(x, y, path+'/'+str(i))]
    return [] if a == b else [{'path': path, 'a': a, 'b': b}]

def main():
    cases = json.loads((BASE/'agent_a/cases.json').read_text(encoding='utf-8-sig'))
    a = json.loads((BASE/'agent_a/outputs.json').read_text(encoding='utf-8-sig'))
    b = json.loads((BASE/'agent_b/outputs.json').read_text(encoding='utf-8-sig'))
    assert [r['id'] for r in a] == [r['id'] for r in b] == [r['id'] for r in cases]
    rows = []
    for x, y in zip(a, b):
        sx, sy = structural_view(x), structural_view(y)
        nx, ny = structural_view(x, True), structural_view(y, True)
        rows.append({'id': x['id'], 'json_equal': x == y, 'structure_equal': sx == sy,
                     'limited_rewrite_equal': nx == ny, 'status_equal': x['status'] == y['status'],
                     'status_a': x['status'], 'status_b': y['status'],
                     'structural_diffs': diff(sx, sy), 'remaining_diffs': diff(nx, ny),
                     'validation_a': validate(x), 'validation_b': validate(y)})
    result = {'total': len(rows), 'counts': {k: sum(r[k] for r in rows) for k in ['json_equal', 'structure_equal', 'limited_rewrite_equal', 'status_equal']},
              'method': {'structure': 'Preserve tree fields/order, binders, references and literal types; alpha-rename objects by first structural occurrence; drop node IDs; resolve operator IDs to symbols and Eq/Le/Lt/Ge/Lambda aliases. Does NOT compare object types/scopes, operator meaning/basis/scopes, status/issues, or prove equivalence.',
                         'limited_rewrites': 'Additionally reverse Ge(a,b) to Le(b,a), and flatten And entries of the top-level assumptions array. No other logical rewrites.'},
              'cases': rows}
    (BASE/'comparison.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    for label, data in [('a', a), ('b', b)]:
        (BASE/f'structure_{label}.json').write_text(json.dumps([{'id': r['id'], 'tree': structural_view(r)} for r in data], ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'counts': result['counts'], 'cases': [{k: r[k] for k in ['id','structure_equal','limited_rewrite_equal','status_a','status_b']} | {'errors_a': len(r['validation_a']['errors']), 'errors_b': len(r['validation_b']['errors'])} for r in rows]}, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
