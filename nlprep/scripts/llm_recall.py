#!/usr/bin/env python3
"""Recall of the model edge decisions against human annotations.

    python3 llm_recall.py --annotations FILE.csv --graphs DIR --windows FILE.jsonl
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import os

POS = {"premise", "notation"}
PRIORITY = {"premise": 0, "notation": 1, "reference": 2, "unrelated": 3,
            "abstain": 4}


def load_windows(path):
    out = {}
    for line in open(path, encoding="utf-8"):
        if not line.strip():
            continue
        r = json.loads(line)
        if not r.get("node"):
            continue
        key = (r["paper"], r["prop"], r["node"])
        dec = r["decision"]
        cur = out.get(key)
        if cur is None or PRIORITY[dec] < PRIORITY[cur]:
            out[key] = dec
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--annotations", required=True)
    ap.add_argument("--graphs", default=os.path.expanduser("~/nlprep-data/graphall"))
    ap.add_argument("--windows", required=True)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    rows = [r for r in csv.DictReader(open(a.annotations, encoding="utf-8-sig"))
            if (r.get("sid") or "").strip()]
    graphs = {}

    def load(paper):
        if paper in graphs:
            return graphs[paper]
        sid_node, adj = {}, {}
        path = os.path.join(a.graphs, paper, "graph.jsonl")
        if os.path.exists(path):
            for line in open(path, encoding="utf-8"):
                r = json.loads(line)
                if r["type"] == "node":
                    for s in r.get("sids") or []:
                        sid_node.setdefault(s, r["node"])
                else:
                    adj.setdefault(r["from"], []).append(r)
        graphs[paper] = (sid_node, adj)
        return graphs[paper]

    windows = load_windows(a.windows)
    total = llm = mech = both = llm_only = mech_only = 0
    by_what = collections.defaultdict(lambda: [0, 0, 0])  # total, llm, mech
    detail = []
    for r in rows:
        paper, prop, sid = r["paper"], r["prop"], r["sid"]
        if not prop.startswith("prop:"):
            prop = "prop:" + prop
        sid_node, adj = load(paper)
        node = sid_node.get(sid)
        if node is None:
            continue
        what = (r.get("what") or "other").strip() or "other"
        dec = windows.get((paper, prop, node))
        llm_hit = dec in POS
        mech_hit = any(e["to"] == node for e in adj.get(prop, []))
        total += 1
        llm += llm_hit
        mech += mech_hit
        both += llm_hit and mech_hit
        llm_only += llm_hit and not mech_hit
        mech_only += mech_hit and not llm_hit
        by_what[what][0] += 1
        by_what[what][1] += llm_hit
        by_what[what][2] += mech_hit
        detail.append({"paper": paper, "prop": prop, "sid": sid,
                       "what": what, "decision": dec,
                       "llm": llm_hit, "mech": mech_hit})
    summary = {"annotations": total, "llm_hit": llm, "mech_hit": mech,
               "both": both, "llm_only": llm_only, "mech_only": mech_only,
               "llm_recall": round(llm / total, 3) if total else None,
               "mech_recall": round(mech / total, 3) if total else None,
               "by_what": {k: {"total": v[0], "llm": v[1], "mech": v[2]}
                           for k, v in by_what.items()}}
    if a.out:
        json.dump({"summary": summary, "detail": detail},
                  open(a.out, "w", encoding="utf-8"), ensure_ascii=False,
                  indent=1)
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    main()
