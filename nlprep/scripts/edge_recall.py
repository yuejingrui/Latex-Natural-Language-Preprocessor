#!/usr/bin/env python3
"""Mechanical recall of the dependency graph against annotations.

    python3 edge_recall.py --annotations FILE.csv --graphs ~/nlprep-data/graphall
    python3 edge_recall.py --annotations FILE.csv --graphs DIR --truncate 10

The annotations are the only human input: each row names a proposition A, a sentence
sid B that A needs, and what B provides.  Everything here is lookup and counting.
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import os
import sys

FALLBACK = {"position", "symbol"}
ORDER = ["ref", "handnum", "assume-label", "external", "section-ref", "table",
         "convention", "in-section", "context", "title", "restates",
         "proof-notation", "anaphora", "symbol-near", "symbol", "position"]


def load_graph(root, paper):
    path = os.path.join(root, paper, "graph.jsonl")
    if not os.path.exists(path):
        return None
    nodes, sid_node, adj = {}, {}, collections.defaultdict(list)
    for line in open(path, encoding="utf-8"):
        if not line.strip():
            continue
        r = json.loads(line)
        if r["type"] == "node":
            nodes[r["node"]] = r
            for sid in r.get("sids") or []:
                sid_node.setdefault(sid, r["node"])
        else:
            adj[r["from"]].append((r["to"], r["kind"]))
    return {"nodes": nodes, "sid_node": sid_node, "adj": adj}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--annotations", required=True)
    ap.add_argument("--graphs", default=os.path.expanduser("~/nlprep-data/graphall"))
    ap.add_argument("--truncate", type=int, default=0)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    rows = list(csv.DictReader(open(a.annotations, encoding="utf-8-sig")))
    rows = [r for r in rows if (r.get("sid") or "").strip()]
    graphs = {}
    direct = indirect = missed = 0
    kinds_matched = collections.Counter()
    sole = collections.Counter()
    by_what = collections.defaultdict(lambda: [0, 0])
    generated = collections.Counter()
    kinds_seen = set()
    trunc_lost = 0
    no_fb_linked = 0
    for r in rows:
        paper = r["paper"].strip()
        if paper not in graphs:
            graphs[paper] = load_graph(a.graphs, paper)
        g = graphs[paper]
        if not g:
            missed += 1
            continue
        kinds_seen.update(k for vs in g["adj"].values() for _, k in vs)
        A = r["prop"].strip()
        if not A.startswith("prop:"):
            A = "prop:" + A
        target = g["sid_node"].get(r["sid"].strip())
        what = (r.get("what") or "other").strip() or "other"
        by_what[what][1] += 1
        if target is None:
            missed += 1
            continue
        outs = g["adj"].get(A, [])
        hit = {k for to, k in outs if to == target}
        if hit:
            direct += 1
            by_what[what][0] += 1
            kinds_matched.update(hit)
            if hit - FALLBACK:
                no_fb_linked += 1
            if len(hit) == 1:
                sole[next(iter(hit))] += 1
            if a.truncate:
                kept = sorted(outs, key=lambda x: ORDER.index(x[1])
                              if x[1] in ORDER else 99)[:a.truncate]
                if not any(to == target for to, _ in kept):
                    trunc_lost += 1
            continue
        via = False
        for mid, _ in outs:
            if any(to == target for to, _ in g["adj"].get(mid, [])):
                via = True
                break
        if via:
            indirect += 1
            by_what[what][0] += 1
        else:
            missed += 1
    total = len(rows)
    for paper, g in graphs.items():
        if not g:
            continue
        for outs in g["adj"].values():
            for _, k in outs:
                generated[k] += 1
    summary = {
        "annotations": total, "direct": direct, "indirect": indirect,
        "missed": missed,
        "direct_recall": round(direct / total, 3) if total else None,
        "indirect_recall": round((direct + indirect) / total, 3) if total else None,
        "no_fallback_linked": no_fb_linked,
        "by_what": {k: {"linked": v[0], "total": v[1],
                        "recall": round(v[0] / v[1], 3) if v[1] else None}
                    for k, v in by_what.items()},
        "kinds": {k: {"generated": generated.get(k, 0),
                      "matched": kinds_matched.get(k, 0),
                      "sole": sole.get(k, 0)}
                  for k in sorted(kinds_seen)},
        "truncate": a.truncate, "truncated_loss": trunc_lost if a.truncate else None,
    }
    if total:
        summary["recall_without_fallback"] = round(no_fb_linked / total, 3)
    if a.out:
        json.dump(summary, open(a.out, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
