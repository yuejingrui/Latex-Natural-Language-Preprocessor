#!/usr/bin/env python3
"""Propose neighbour pairs, never semantic judgements.

propose() reads the two graphs and a snapshot of merged pairs. The CLI additionally
preserves past proposals (including their provenance) across refinement rounds.
"""
import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import tempfile

import candidates as C


def strip_ns(full):
    parts = full.split('.', 2)
    if len(parts) == 3 and parts[0] == 'Papers' and parts[1].startswith('arxiv_'):
        return parts[2]
    return full


def groups_map(root):
    plan = json.loads((Path(root) / 'align-plan.json').read_text(encoding='utf-8'))
    members = {g['group']: g['members'] for g in plan['groups']}
    owners, aliases = defaultdict(set), defaultdict(set)
    for gid, names in members.items():
        for name in names:
            owners[name].add(gid)
            short = strip_ns(name)
            if short != name:
                aliases[short].add(gid)
    # Exact full-name identities win; short aliases are only a legacy fallback
    # and must be unambiguous.
    out = {m: next(iter(gs)) for m, gs in owners.items() if len(gs) == 1}
    for m, gs in aliases.items():
        if m not in out and len(gs) == 1:
            out[m] = next(iter(gs))
    return out, members


def lean_graph(root, member_of):
    doc = json.loads((Path(root) / 'lean-deps.json').read_text(encoding='utf-8'))
    adj = defaultdict(set)
    for edge in doc['edges']:
        if edge.get('scope', 'paper') != 'paper':
            continue
        def lookup(name):
            return member_of.get(name) or member_of.get(strip_ns(name))
        a, b = (lookup(edge[k]) for k in ('from', 'to'))
        if a and b and a != b:
            adj[a].add(b)
            adj[b].add(a)
    return adj


def paper_graph(root, graph, known):
    """Map original sids to graph nodes, and graph nodes to judgeable NL ids."""
    props = {nl for nl in known if nl.startswith('prop:')}
    for path in Path(root).glob('items-*.jsonl'):
        props.update(r['sid'] for r in C.load_jsonl(path) if r.get('sid', '').startswith('prop:'))
    targets, owners, adj = {}, defaultdict(set), defaultdict(set)
    for r in C.load_jsonl(graph):
        if r.get('type') == 'node':
            node, sids = r['node'], r.get('sids') or []
            owners[node].add(node)
            for sid in sids:
                owners[sid].add(node)
            targets[node] = [node] if node in props else sids
        elif r.get('type') == 'edge' and r['from'] != r['to']:
            a, b = r['from'], r['to']
            adj[a].add((b, r.get('kind') or 'unknown'))
            adj[b].add((a, r.get('kind') or 'unknown'))
    return targets, owners, adj


def eligible(row, members):
    """Require independently whole equivalence, not equivalence of a subspan.

    The judge checks spans against expanded source texts before setting success.
    Do not infer a member-to-item anchor from a joint result for a cluster.
    """
    j, ev = row.get('judgement') or {}, row.get('evidence') or {}
    return (row.get('status') == 'success'
            and j.get('structure') == 'whole'
            and j.get('semantic') == j.get('joint_semantic') == 'equivalent'
            and j.get('joint_coverage') == 'complete'
            and len(members.get(row['fl_id'], [])) == 1
            and len(row.get('fl_members') or []) <= 1
            and all(d.get('evidence_valid', True) is True for d in (row, j, ev))
            and all(isinstance(ev.get(f), str) and ev[f].strip()
                    for f in ('nl_span', 'fl_span')))


def _paths(root, graph, pairs, max_neighbors=None):
    member_of, members = groups_map(root)
    fl_adj = lean_graph(root, member_of)
    targets, owners, nl_adj = paper_graph(root, graph, {r['nl_id'] for r in pairs})
    paths = defaultdict(set)
    for row in pairs:
        if not eligible(row, members):
            continue
        nl, fl = C.key(row)
        groups = sorted(fl_adj[fl])[:max_neighbors]
        for node in owners[nl]:
            for other, edge in sorted(nl_adj[node])[:max_neighbors]:
                for sid in targets.get(other, []):
                    for gid in groups:
                        paths[sid, gid].add((nl, fl, edge, 'ref'))
    return paths


def _evidence(paths):
    # Distinct edge kinds are useful evidence, but each anchor gets one vote.
    return {'via': [{'anchor': [nl, fl], 'nl_edge': e, 'fl_edge': f}
                    for nl, fl, e, f in sorted(paths)],
            'support': len({(nl, fl) for nl, fl, _, _ in paths})}


def _new(paths, existing, limit):
    if limit < 0:
        raise ValueError('limit must be nonnegative')
    rows = [C.record(nl, fl, 'anchor-prop', evidence=_evidence(vias),
                     provenance={'stage': 'anchor-prop', 'version': 2})
            for (nl, fl), vias in paths.items() if (nl, fl) not in existing]
    return sorted(rows, key=lambda r: (-r['evidence']['support'], C.key(r)))[:limit]


def propose(root, graph, pairs, limit=60):
    """Return only new proposals relative to pairs; no writes or hidden round state."""
    pairs = [r for r in pairs if C.kind(r) == 'pair']
    return _new(_paths(root, graph, pairs), {C.key(r) for r in pairs}, limit)


def accumulate(previous, paths, new):
    """Union the observed paths for each saved pair, even on no-new-pair rounds."""
    rows, history = {}, defaultdict(set)
    for row in previous + new:
        key = C.key(row)
        rows.setdefault(key, dict(row))
        for via in row['evidence']['via']:
            nl, fl = via['anchor']
            history[key].add((nl, fl, via['nl_edge'], via['fl_edge']))
    for key, row in rows.items():
        evidence = _evidence(history[key] | paths.get(key, set()))
        row['evidence'] = dict(row['evidence'], **evidence)
    return list(rows.values())


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--root', required=True, type=Path)
    ap.add_argument('--graph', required=True, type=Path)
    ap.add_argument('--out', type=Path)
    ap.add_argument('--max-per-anchor', type=int, help='optional neighbour budget per side')
    ap.add_argument('--limit', type=int, default=60, help='maximum new pairs per round')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args(argv)
    if a.limit < 0 or (a.max_per_anchor is not None and a.max_per_anchor < 0):
        ap.error('budgets must be nonnegative')
    out = a.out or a.root / 'anchor-candidates.jsonl'
    pairs = [r for r in C.load_jsonl(a.root / 'candidates.jsonl') if C.kind(r) == 'pair']
    previous = C.load_jsonl(out) if out.exists() else []
    paths = _paths(a.root, a.graph, pairs, a.max_per_anchor)
    new = _new(paths, {C.key(r) for r in pairs + previous}, a.limit)
    rows = accumulate(previous, paths, new)
    print('新增 %d 对，累计 %d 对 → %s' % (len(new), len(rows), out))
    if a.dry_run:
        for r in new[:10]:
            print(*C.key(r), 'support=%d' % r['evidence']['support'])
    elif rows != previous or not out.exists():
        with tempfile.NamedTemporaryFile(dir=out.parent, delete=False) as tmp:
            path = Path(tmp.name)
        try:
            C.dump_jsonl(path, rows)
            os.replace(path, out)
        finally:
            path.unlink(missing_ok=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
