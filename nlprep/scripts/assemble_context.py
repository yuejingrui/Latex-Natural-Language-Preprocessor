#!/usr/bin/env python3
"""Assemble the context window for each proposition (TREE-PLAN 6.8.4/6.8.5).

    python3 assemble_context.py --papers LIST --k 12 --out context_windows.jsonl

For every proposition A it collects the nodes A's candidate edges point to (each
node once, best edge kind wins), optionally overlays the model's edge decisions
(premise/notation raised, reference lowered, unrelated dropped), appends the
same-section sentences before A as a final fallback, then sorts by kind weight and
truncates to k items (or a character budget).  What is cut is recorded.
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import re
import sys

# smaller = earlier; model decisions map into the same scale.
WEIGHT = {"ref": 0, "convention": 1, "context": 2, "setting": 3,
          "premise": 4, "notation": 5, "term": 6, "anaphora": 7,
          "symbol-near": 8, "symbol": 9, "reference": 10, "position": 11}
FALLBACK_KIND = "position"


def norm(text):
    return re.sub(r"\s+", " ", (text or "")).strip()


def load_sents(paper, sents_root):
    """by_sid and the document order of sids."""
    for ext in ("", ".gz"):
        path = os.path.join(sents_root, paper, "sentences.jsonl" + ext)
        if not os.path.exists(path):
            continue
        by_sid, order = {}, []
        opener = gzip.open if path.endswith(".gz") else open
        with opener(path, "rt", encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                r = json.loads(line)
                by_sid[r["sid"]] = r
                order.append(r["sid"])
        return by_sid, order
    return {}, []


def load_answers(path):
    out = {}
    if not path or not os.path.exists(path):
        return out
    for line in open(path, encoding="utf-8"):
        if line.strip():
            r = json.loads(line)
            out[(r["from"], r["to"], r["kind"])] = r.get("decision")
    return out


def window_for(paper, graph_root, sents_root, answers, k, budget):
    path = os.path.join(graph_root, paper, "graph.jsonl")
    if not os.path.exists(path):
        return None
    nodes, sid_node, adj = {}, {}, {}
    for line in open(path, encoding="utf-8"):
        r = json.loads(line)
        if r["type"] == "node":
            nodes[r["node"]] = r
            for s in r.get("sids") or []:
                sid_node.setdefault(s, r["node"])
        else:
            adj.setdefault(r["from"], []).append(r)
    by_sid, order = load_sents(paper, sents_root)
    pos = {sid: i for i, sid in enumerate(order)}
    windows = []
    for frm, outs in adj.items():
        if nodes[frm].get("origin") != "prop":
            continue
        best = {}  # node -> (weight, kind, evidence, sid)
        for e in outs:
            to = e["to"]
            if to not in nodes:
                continue
            kind = e["kind"]
            dec = answers.get((frm, to, kind))
            if dec == "unrelated":
                continue
            eff_kind = dec if dec in ("premise", "notation", "reference") else kind
            w = WEIGHT.get(eff_kind, 99)
            sid = (e.get("evidence") or {}).get("sid")
            cur = best.get(to)
            if cur is None or w < cur[0]:
                best[to] = (w, eff_kind, e.get("evidence") or {}, sid)
        items = []
        for to, (w, kind, ev, sid) in best.items():
            if sid and sid in by_sid:
                items.append({"node": to, "kind": kind, "weight": w,
                              "sid": sid, "text": norm(by_sid[sid].get("text"))})
            else:
                text = " ".join(norm(by_sid[s].get("text"))
                                for s in nodes[to].get("sids") or []
                                if s in by_sid)
                items.append({"node": to, "kind": kind, "weight": w,
                              "sid": None, "text": text})
        # fallback: same-section sentences before A, not covered by a node
        covered = {it["node"] for it in items}
        own = set(nodes[frm].get("sids") or [])
        sec = nodes[frm].get("section") or ""
        min_pos = min((pos[s] for s in own if s in pos), default=len(order))
        for sid in order:
            if sid in own or pos.get(sid, 0) >= min_pos:
                continue
            rec = by_sid[sid]
            if (rec.get("section") or "") != sec:
                continue
            if sid_node.get(sid) in covered:
                continue
            items.append({"node": sid_node.get(sid), "kind": FALLBACK_KIND,
                          "weight": WEIGHT[FALLBACK_KIND], "sid": sid,
                          "text": norm(rec.get("text"))})
        items.sort(key=lambda it: (it["weight"], it["sid"] or "", it["node"]))
        total = 0
        kept, cut = [], []
        for it in items:
            if k and len(kept) >= k:
                cut.append(it)
                continue
            if budget and kept and total + len(it["text"]) > budget:
                cut.append(it)
                continue
            kept.append(it)
            total += len(it["text"])
        a_text = " ".join(norm(by_sid[s].get("text"))
                            for s in nodes[frm].get("sids") or [] if s in by_sid)
        windows.append({"paper": paper, "prop": frm, "section": sec,
                        "a_text": a_text,
                        "items": kept, "truncated": cut,
                        "budget": {"k": k, "chars": budget,
                                   "used_chars": total}})
    return windows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--papers", default=None, help="file, one paper id per line")
    ap.add_argument("--graph-root", default=os.path.expanduser("~/nlprep-data/graphall"))
    ap.add_argument("--sents-root", default=os.path.expanduser("~/nlprep-data/symruns"))
    ap.add_argument("--edge-answers", default=None,
                    help="ask_edge.py output; premise/notation/reference override")
    ap.add_argument("--k", type=int, default=12, help="max items per proposition")
    ap.add_argument("--budget", type=int, default=0, help="max chars, 0 = k only")
    ap.add_argument("--out", default="context_windows.jsonl")
    a = ap.parse_args(argv)
    if not a.papers:
        print("--papers FILE is required")
        return 2
    papers = [l.strip() for l in open(a.papers, encoding="utf-8") if l.strip()]
    answers = load_answers(a.edge_answers)
    n_props = n_items = 0
    with open(a.out, "w", encoding="utf-8") as fh:
        for paper in papers:
            wins = window_for(paper, a.graph_root, a.sents_root, answers,
                              a.k, a.budget)
            if wins is None:
                print("no graph for", paper)
                continue
            for w in wins:
                fh.write(json.dumps(w, ensure_ascii=False) + "\n")
                n_props += 1
                n_items += len(w["items"])
    print("windows", n_props, "items", n_items, "->", a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
