#!/usr/bin/env python3
"""Offline checks for anchor admission, support ranking and multi-round persistence."""
import copy
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import anchor_prop as A
import candidates as C


def seed(nl, fl):
    return C.record(nl, fl, 'judge-embed', judgement={
        'structure': 'whole', 'semantic': 'equivalent',
        'joint_coverage': 'complete', 'joint_semantic': 'equivalent',
    }, evidence={'nl_span': 'A is closed', 'fl_span': 'IsClosed A'})


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        graph = root / 'graph.jsonl'
        out = root / 'anchor-candidates.jsonl'
        table = root / 'candidates.jsonl'
        groups = [{'group': 'g' + name, 'members': [name]} for name in 'abc']
        groups.append({'group': 'gd', 'members': ['d', 'd2']})
        (root / 'align-plan.json').write_text(json.dumps({'groups': groups}))
        edges = [{'from': 'Papers.arxiv_2204_10309.b', 'to': x} for x in 'aacd']
        (root / 'lean-deps.json').write_text(json.dumps({'edges': edges}))
        C.dump_jsonl(root / 'items-example.jsonl', [{'sid': 'prop:B', 'sids': ['s2', 's3']}])
        nodes = {'prop:A': ['s1'], 'prop:B': ['s2', 's3'], 'prose:1': ['s4', 's5'],
                 'prop:C': ['s6'], 'proof:2': ['s7', 's8']}
        links = [('prop:A', 'prop:B', 'ref'), ('prop:B', 'prop:A', 'ref'),
                 ('prop:A', 'prop:B', 'symbol'), ('prop:A', 'prose:1', 'context'),
                 ('prop:A', 'proof:2', 'proof-ref'), ('prop:C', 'prop:B', 'ref')]
        C.dump_jsonl(graph, [{'type': 'node', 'node': k, 'sids': v} for k, v in nodes.items()]
                     + [{'type': 'edge', 'from': a, 'to': b, 'kind': kind}
                        for a, b, kind in links])
        first, second = seed('prop:A', 'ga'), seed('s6', 'gc')
        for field, bad in [('structure', 'fl_embedded_in_nl'), ('structure', 'overlap'),
                           ('semantic', 'fl_weaker'), ('joint_coverage', 'partial'),
                           ('joint_semantic', 'unknown')]:
            for invalid in (None, bad):
                row = copy.deepcopy(first)
                row['judgement'][field] = invalid
                assert not A.propose(root, graph, [row]), (field, invalid)
        for invalid in (dict(first, status='invalid_evidence'), dict(first, status=None),
                        dict(first, evidence={}), dict(first, fl_members=['a', 'b']),
                        dict(first, evidence=dict(first['evidence'], evidence_valid=False)),
                        dict(first, evidence=dict(first['evidence'], nl_span='  ')),
                        dict(first, evidence=dict(first['evidence'], fl_span='')),
                        seed('s1', 'gd')):
            assert not A.propose(root, graph, [invalid]), invalid
        print('严格的整体、联合、单成员及双侧证据门槛 green')

        inputs = [first, second, first]
        snapshot = copy.deepcopy(inputs)
        results = A.propose(root, graph, inputs)
        assert inputs == snapshot and not out.exists()
        assert results == A.propose(root, graph, list(reversed(inputs)))
        assert [C.key(r) for r in results] == [(s, 'gb') for s in
                                               ('prop:B', 's4', 's5', 's7', 's8')]
        assert all(not r['judgement'] and r['source'] == 'anchor-prop' for r in results)
        assert results[0]['evidence']['support'] == 2
        assert len(results[0]['evidence']['via']) == 3
        assert A.propose(root, graph, inputs, 1) == results[:1]
        assert A.propose(root, graph, inputs, 0) == []
        assert not A.propose(root, graph, inputs + results)
        assert A.propose(root, graph, [seed('s1', 'ga')]) == A.propose(
            root, graph, [seed('s1', 'ga')], 60)
        print('保留完整命题及全部非命题句号，重复边不增加支持度 green')

        args = ['--root', tmp, '--graph', str(graph)]
        C.dump_jsonl(table, [first])
        assert A.main(args + ['--dry-run']) == 0 and not out.exists()
        assert A.main(args + ['--limit', '1']) == 0
        saved = C.load_jsonl(out)
        assert len(saved) == 1 and saved[0]['evidence']['support'] == 1
        assert A.main(args + ['--limit', '1']) == 0
        assert len(C.load_jsonl(out)) == 2  # even before merging into candidates
        C.dump_jsonl(table, [second] + saved)
        assert A.main(args) == 0
        updated = C.load_jsonl(out)
        assert len(updated) == 2 and updated[0]['evidence'] == results[0]['evidence']
        before = out.read_bytes()
        assert A.main(args) == 0 and out.read_bytes() == before
        C.dump_jsonl(table, [])
        assert A.main(args + ['--limit', '0']) == 0 and out.read_bytes() == before
        print('多轮保留候选和来源，零新增及重跑不覆盖 green')
    print('probe_anchor: all green')


if __name__ == '__main__':
    main()
