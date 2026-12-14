"""Minimise the data sent to the text-only model."""
from hashlib import sha256
from pathlib import Path
import json

PROMPT = Path(__file__).resolve().parents[1] / 'prompts/match.md'


def compact_json(item):
    return json.dumps(item, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def request(case, candidates, fixed, prompt=None):
    view = case['views'][case['active']]
    done = {b for item in fixed for b in item['blocks']}
    pending = [b['id'] for b in case['nl']['blocks'] if b['id'] not in done]
    if not pending:
        return None
    catalog = {}
    for key, n in view['catalog'].items():
        row = dict(text=n['text'], role=n['role'], within=n['within'])
        if n['children']:
            row['children'] = n['children']
        if n['mode'] == 'head_only':
            row['binds'] = n['binders']
        local = [ref for ref in n['refs'] if ref not in view['catalog']]
        if local:
            row['local_refs'] = local
        catalog[key] = row
    nl = case['nl']
    original = case['views']['original']['catalog']
    folded = [dict(text=n['text'], path=n['paths'][0],
                   expanded_keys=[k for k, m in view['catalog'].items()
                                  if m['paths'][0].startswith(n['paths'][0] + '.expanded')])
              for n in original.values() if n['kind']=='atom' and case['active'] == 'expanded']
    brief = {
        'pending':pending, 'fixed':fixed, 'formula':view['formula'], 'view':view['view'],
        'blocks':[{k:b[k] for k in ('id','text','role','sentence','declaration_spans','subject_from') if k in b}
                  for b in nl['blocks']],
        'prefixes':nl['prefixes'], 'relations':nl['relations'], 'warnings':nl['warnings'],
        'catalog':catalog, 'folded':[f for f in folded if f['expanded_keys']],
        'shortlist':{b:dict(top=[r['key'] for r in candidates[b]['ranked'][:6] if r['shared']],
                            groups=[r['targets'] for r in candidates[b]['combinations'][:4]],
                            attached=candidates[b]['attached']) for b in pending},
    }
    if prompt is None:
        prompt = PROMPT.read_text(encoding='utf-8')
    return dict(task=prompt, files=compact_json(brief), mode='analyze')


def fingerprint(req):
    return sha256(compact_json(req).encode()).hexdigest()
