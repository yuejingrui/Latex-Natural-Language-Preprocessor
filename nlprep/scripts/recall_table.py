#!/usr/bin/env python3
"""Recall in two separate tables: edges (assumption/convention/setting/ref) and
definitions (notation/definition via definitions.jsonl).

    python3 recall_table.py --annotations FILE.csv --graphs DIR

An annotation's `what` decides which table it is measured against:
  definition / notation -> is B the definition node of a term A uses?
  assumption / convention / setting / ref -> does an edge reach B's node?
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import os

DEF_KINDS = {"definition", "notation"}


def load_graph(paper, root):
    sid_node, adj = {}, {}
    path = os.path.join(root, paper, "graph.jsonl")
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            r = json.loads(line)
            if r["type"] == "node":
                for s in r.get("sids") or []:
                    sid_node.setdefault(s, r["node"])
            else:
                adj.setdefault(r["from"], []).append(r)
    return sid_node, adj


def load_defs(paper, root):
    path = os.path.join(root, paper, "definitions.jsonl")
    if not os.path.exists(path):
        return []
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--annotations", required=True)
    ap.add_argument("--graphs", default=os.path.expanduser("~/nlprep-data/graphall"))
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    rows = [r for r in csv.DictReader(open(a.annotations, encoding="utf-8-sig"))
            if (r.get("sid") or "").strip()]

    cache = {}

    def g(paper):
        if paper not in cache:
            cache[paper] = (load_graph(paper, a.graphs),
                            load_defs(paper, a.graphs))
        return cache[paper]

    edge = collections.defaultdict(lambda: [0, 0])   # what -> [hit, total]
    defn = collections.defaultdict(lambda: [0, 0])
    misses = []
    for r in rows:
        paper, prop, sid = r["paper"], r["prop"], r["sid"]
        if not prop.startswith("prop:"):
            prop = "prop:" + prop
        what = (r.get("what") or "other").strip() or "other"
        (sid_node, adj), defs = g(paper)
        node = sid_node.get(sid)
        if node is None:
            continue
        if what in DEF_KINDS:
            defn[what][1] += 1
            hit = False
            for d in defs:
                if node in d.get("definition_nodes", []) and \
                        prop in d.get("use_nodes", []):
                    hit = True
                    break
            defn[what][0] += hit
            if not hit:
                misses.append({"paper": paper, "prop": prop, "sid": sid,
                               "what": what, "table": "definitions"})
        else:
            edge[what][1] += 1
            hit = any(e["to"] == node for e in adj.get(prop, []))
            edge[what][0] += hit
            if not hit:
                misses.append({"paper": paper, "prop": prop, "sid": sid,
                               "what": what, "table": "edges"})

    def summarize(bucket, name):
        tot = sum(v[1] for v in bucket.values())
        hit = sum(v[0] for v in bucket.values())
        print("[%s] %d/%d = %.1f%%" % (name, hit, tot,
                                        100.0 * hit / tot if tot else 0))
        for k, (h, t) in sorted(bucket.items()):
            print("   %-14s %d/%d" % (k, h, t))

    summarize(edge, "edge recall")
    summarize(defn, "definition recall")
    summary = {
        "edge": {k: {"hit": v[0], "total": v[1]} for k, v in edge.items()},
        "definition": {k: {"hit": v[0], "total": v[1]} for k, v in defn.items()},
        "misses": misses,
    }
    if a.out:
        json.dump(summary, open(a.out, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    main()
