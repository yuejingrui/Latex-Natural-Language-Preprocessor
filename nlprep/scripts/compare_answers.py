#!/usr/bin/env python3
"""Compare the per-edge judge with the once-per-window scanner (TREE-PLAN 6.8.5).

    python3 compare_answers.py --edges edge_answers.jsonl --windows window_answers.jsonl

Both files name a decision for a (paper, proposition, candidate node).  The
comparison is on the pairs both files decided: how often the decisions agree, how
many premise/notation each finds, and the 3x3 coarse confusion table.
"""
from __future__ import annotations

import argparse
import collections
import json

PRIORITY = {"premise": 0, "notation": 1, "reference": 2, "unrelated": 3,
            "abstain": 4}
POSITIVE = {"premise", "notation"}


def coarse(dec):
    return "positive" if dec in POSITIVE else (
        "abstain" if dec == "abstain" else "negative")


def load_edges(path):
    out = {}
    if not path:
        return out
    for line in open(path, encoding="utf-8"):
        if not line.strip():
            continue
        r = json.loads(line)
        key = (r["paper"], r["from"], r["to"])
        dec = r["decision"]
        cur = out.get(key)
        if cur is None or PRIORITY.get(dec, 9) < PRIORITY.get(cur, 9):
            out[key] = dec
    return out


def load_windows(path):
    out = {}
    if not path:
        return out
    for line in open(path, encoding="utf-8"):
        if not line.strip():
            continue
        r = json.loads(line)
        if not r.get("node"):
            continue
        key = (r["paper"], r["prop"], r["node"])
        dec = r["decision"]
        cur = out.get(key)
        if cur is None or PRIORITY.get(dec, 9) < PRIORITY.get(cur, 9):
            out[key] = dec
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--edges", required=True)
    ap.add_argument("--windows", required=True)
    a = ap.parse_args(argv)
    e, w = load_edges(a.edges), load_windows(a.windows)
    print("edge answers by pair", len(e), "window answers by pair", len(w))
    print("edge decisions", dict(collections.Counter(e.values())))
    print("window decisions", dict(collections.Counter(w.values())))
    common = sorted(set(e) & set(w))
    print("common pairs", len(common))
    if not common:
        return 0
    agree = sum(1 for k in common if e[k] == w[k])
    print("same decision %d/%d (%.1f%%)"
          % (agree, len(common), 100.0 * agree / len(common)))
    both_pos = sum(1 for k in common if e[k] in POSITIVE and w[k] in POSITIVE)
    e_pos = sum(1 for k in common if e[k] in POSITIVE)
    w_pos = sum(1 for k in common if w[k] in POSITIVE)
    print("premise/notation on common pairs: edges %d, windows %d, both %d"
          % (e_pos, w_pos, both_pos))
    table = collections.Counter((coarse(e[k]), coarse(w[k])) for k in common)
    print("coarse confusion (edge, window):")
    for row in ("positive", "negative", "abstain"):
        print("  %-8s %s" % (row, {c: table[(row, c)]
                                   for c in ("positive", "negative", "abstain")}))
    for k in ("edge-only pending",):
        pass
    return 0


if __name__ == "__main__":
    main()
