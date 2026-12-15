#!/usr/bin/env python3
"""Publish only a complete, validated pipeline snapshot. Counts are model judgements."""
import argparse
from collections import Counter
from pathlib import Path

import candidates as C
from flow_io import STAGES, digest, dump, lines, read, write
from flow_match import LABELS, residual


def generate(root, state):
    if any(state['stages'].get(k, {}).get('status') != 'COMPLETE' for k in STAGES[:-1]):
        raise ValueError('incomplete upstream stages')
    rows = C.load_jsonl(root / 'candidates.jsonl')
    pairs = [r for r in rows if r['kind'] == 'pair']
    audits = C.load_jsonl(root / 'unmatched.jsonl')
    if (len(pairs) != state['stages']['merge']['pairs'] or len({C.key(r) for r in pairs}) != len(pairs)
            or rows != pairs + audits):
        raise ValueError('candidate snapshot incomplete')
    nl = {n['sid'] for n in C.load_jsonl(root / 'nl-nodes.jsonl')}
    fl = {g['group'] for g in C.load_jsonl(root / 'fl-nodes.jsonl')}
    joint = {}
    for row in pairs:
        sid, gid = C.key(row)
        j = row['judgement']
        if (sid not in nl or gid not in fl or row['status'] != 'success'
                or j.get('structure') not in C.STRUCTURES or j.get('semantic') not in C.SEMANTICS
                or j.get('joint_coverage') not in C.COVERAGES or j.get('joint_semantic') not in C.SEMANTICS):
            raise ValueError('unjudged or invalid pair')
        value = (j['joint_coverage'], j['joint_semantic'], row['provenance']['input_hash'])
        if joint.setdefault(sid, value) != value:
            raise ValueError('mixed joint judgements: ' + sid)
    left, right = residual(nl, fl, pairs)
    wanted = {(s, '') for s in left} | {('', g) for g in right}
    if len(audits) != len(wanted) or {C.key(r) for r in audits} != wanted:
        raise ValueError('audit does not cover the current residual set')
    counts = {'nl': Counter(), 'fl': Counter()}
    for r in audits:
        side = 'nl' if r['nl_id'] else 'fl'
        label = r['judgement']['label']
        if r['status'] != 'success' or label not in LABELS[side]:
            raise ValueError('invalid final audit')
        counts[side][label] += 1
    data = {'paper': state['paper'], 'nl_nodes': len(nl), 'fl_groups': len(fl),
            'pairs': len(pairs), 'judged': len(pairs), 'joint_items': len(joint),
            'structure': dict(Counter(r['judgement']['structure'] for r in pairs)),
            'semantic': dict(Counter(r['judgement']['semantic'] for r in pairs)),
            'coverage': dict(Counter(v[0] for v in joint.values())),
            'joint_semantic': dict(Counter(v[1] for v in joint.values())),
            'unmatched_nl': dict(counts['nl']), 'unmatched_fl': dict(counts['fl']),
            'snapshot': digest(rows), 'anchor_stop': state['stages']['refine']['stop']}
    lines(root / 'alignments.jsonl', pairs)
    lines(root / 'semantic-differences.jsonl', [r for r in pairs if
          any(r['judgement'][k] in ('fl_stronger', 'fl_weaker', 'mismatch')
              for k in ('semantic', 'joint_semantic')) or r['evidence'].get('differences')])
    md = ['# 语义核对：' + state['paper'], '', '统计为模型判断，并非人工准确率。', '',
          f'候选关系 {len(pairs)} 对；联合判断 {len(joint)} 个 NL 条目。',
          f'待解释或未完整对应：NL {len(left)} 条，FL {len(right)} 组。']
    for key, name in [('structure', '关系结构（对）'), ('semantic', '局部语义（对）'),
                      ('coverage', '联合覆盖（条目）'), ('joint_semantic', '联合语义（条目）'),
                      ('unmatched_nl', 'NL 审计'), ('unmatched_fl', 'FL 审计')]:
        md.extend(['', '## ' + name, ''] + [f'- {k}: {v}' for k, v in sorted(data[key].items(), key=lambda kv: -kv[1])])
    write(root / 'report.md', '\n'.join(md) + '\n')
    dump(root / 'report.json', data)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    path = parser.parse_args().root
    generate(path, read(path / 'status.json'))
