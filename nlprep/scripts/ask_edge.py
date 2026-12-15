#!/usr/bin/env python3
"""Judge candidate edges with a model (TREE-PLAN 6.8.5).

    python3 ask_edge.py --papers LIST --answer --out edge_answers.jsonl

Reads the graph (from --graph-root/<paper>/graph.jsonl) and the sentences
(--sents-root/<paper>/sentences.jsonl.gz), keeps only the high-precision kinds
(default ref, convention, context, setting), and asks one closed question per
edge.  Low-precision kinds (term, anaphora) are deferred until their recall
contribution is measured; --kinds overrides the list and order.  A premise or notation
answer must carry quote_a (in A) and quote_b (in B); both are checked as
substrings before the answer is written.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import gzip
import json
import os
import re
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import pending_names as P  # noqa: E402

# High-precision kinds are judged now; low-precision ones (term, anaphora,
# symbol, ...) are deferred until their recall contribution is measured.  The
# order here is the asking order; --kinds overrides it.
JUDGE_KINDS = ("ref", "convention", "context", "setting")
BATCH = 8
SYS = ("You judge whether one sentence of a mathematics paper needs another to "
       "be understood.  For each item you get A (a statement) and B (a candidate "
       "context) and how the pipeline found the link.  Decide one option:\n"
       "premise = A uses an assumption or convention stated in B; without B the "
       "meaning of A changes.  notation = A uses a notation or definition "
       "introduced in B.  reference = B is only mentioned, compared or pointed to. "
       "unrelated = no relation.  abstain = cannot decide.\n"
       "For premise or notation you MUST quote: quote_a is the exact phrase in A "
       "that uses B, quote_b is the exact phrase in B that provides it.  Both must "
       "be copied verbatim from the given text.  When unsure, answer abstain: "
       "calling an unrelated pair a premise is worse than missing one.\n"
       "Answer JSON only: {\"answers\":[{\"id\":\"<id>\",\"decision\":\"<option>\","
       "\"quote_a\":\"...|null\",\"quote_b\":\"...|null\",\"reason\":\"one short "
       "sentence\"}]}")


def norm(text):
    return re.sub(r"\s+", " ", (text or "")).strip().lower()


def cut(text, n=320):
    text = " ".join((text or "").split())
    return text[:n] + ("…" if len(text) > n else "")


def load_formulas(paper, root):
    for ext in ("", ".gz"):
        path = os.path.join(root, paper, "formulas.json" + ext)
        if os.path.exists(path):
            opener = gzip.open if path.endswith(".gz") else open
            with opener(path, "rt", encoding="utf-8") as fh:
                data = json.load(fh)
            return {f.get("id"): f for f in data if isinstance(f, dict)}
    return {}


def expand(text, fmap):
    if not fmap:
        return text
    def rep(m):
        f = fmap.get(m.group(0))
        exp = (f or {}).get("expanded")
        return exp if exp else m.group(0)
    return re.sub(r"MATH\d+", rep, text)


def load_sents(paper, sents_root):
    for ext in ("", ".gz"):
        path = os.path.join(sents_root, paper, "sentences.jsonl" + ext)
        if os.path.exists(path):
            rows = []
            opener = gzip.open if path.endswith(".gz") else open
            with opener(path, "rt", encoding="utf-8") as fh:
                for line in fh:
                    if line.strip():
                        rows.append(json.loads(line))
            return {r["sid"]: r.get("text") or "" for r in rows}
    return {}


def node_text(node, nodes, sents):
    return " ".join(sents.get(s, "") for s in nodes[node].get("sids") or [])


def edges_for(paper, graph_root, sents_root, judge_kinds):
    path = os.path.join(graph_root, paper, "graph.jsonl")
    if not os.path.exists(path):
        return None, None, None
    nodes, sid_node, adj = {}, {}, {}
    for line in open(path, encoding="utf-8"):
        r = json.loads(line)
        if r["type"] == "node":
            nodes[r["node"]] = r
            for s in r.get("sids") or []:
                sid_node.setdefault(s, r["node"])
        else:
            adj.setdefault(r["from"], []).append(r)
    sents = load_sents(paper, sents_root)
    fmap = load_formulas(paper, sents_root)
    if fmap:
        sents = {sid: expand(t, fmap) for sid, t in sents.items()}
    items = []
    for frm, outs in adj.items():
        if nodes[frm].get("origin") != "prop":
            continue
        cand = [e for e in outs if e["kind"] in judge_kinds]
        for e in cand:
            to = e["to"]
            if to not in nodes:
                continue
            ident = "%s::%s::%s" % (frm, to, e["kind"])
            items.append({
                "id": ident, "paper": paper, "from": frm, "to": to,
                "kind": e["kind"], "evidence": e.get("evidence") or {},
                "a_text": cut(node_text(frm, nodes, sents)),
                "b_text": cut(node_text(to, nodes, sents)),
            })
    return items, nodes, sents


def prompt_for(items):
    lines = [SYS, "", "items:"]
    for it in items:
        lines.append(json.dumps({
            "id": it["id"],
            "A": it["a_text"],
            "B": it["b_text"],
            "link_kind": it["kind"],
            "link_evidence": it["evidence"],
        }, ensure_ascii=False))
    return "\n".join(lines)


def parse(text, items):
    got = P._json_from(text) or {}
    out = {}
    want = {it["id"]: it for it in items}
    for a in got.get("answers") or []:
        ident = str(a.get("id") or "").strip()
        dec = str(a.get("decision") or "").strip()
        if ident not in want or dec not in ("premise", "notation", "reference",
                                            "unrelated", "abstain"):
            continue
        qa = (a.get("quote_a") or "").strip()
        qb = (a.get("quote_b") or "").strip()
        if dec in ("premise", "notation"):
            ok = (qa and qb and norm(qa) in norm(want[ident]["a_text"])
                  and norm(qb) in norm(want[ident]["b_text"]))
            if not ok:
                continue
        out[ident] = {"decision": dec, "quote_a": qa or None,
                      "quote_b": qb or None, "reason": a.get("reason") or ""}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--papers", default=None,
                    help="file with one paper id per line")
    ap.add_argument("--graph-root", default=os.path.expanduser("~/nlprep-data/graphall"))
    ap.add_argument("--sents-root", default=os.path.expanduser("~/nlprep-data/symruns"))
    ap.add_argument("--kinds", default=",".join(JUDGE_KINDS),
                    help="comma-separated edge kinds to judge, in asking order")
    ap.add_argument("--limit", type=int, default=0, help="total edges to ask")
    ap.add_argument("--answer", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--backend", default=None)
    ap.add_argument("--model", default=None)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--out", default="edge_answers.jsonl")
    a = ap.parse_args(argv)
    if not a.papers:
        print("--papers FILE is required")
        return 2
    papers = [l.strip() for l in open(a.papers, encoding="utf-8")
              if l.strip()]
    judge_kinds = tuple(k.strip() for k in a.kinds.split(",") if k.strip())
    items = []
    for paper in papers:
        got, nodes, sents = edges_for(paper, a.graph_root, a.sents_root,
                                      judge_kinds)
        if got is None:
            print("no graph for", paper)
            continue
        items.extend(got)
    print("%d edge candidates from %d papers" % (len(items), len(papers)),
          flush=True)
    if a.limit:
        items = items[:a.limit]
    existing = {}
    if os.path.exists(a.out):
        for line in open(a.out, encoding="utf-8"):
            if line.strip():
                r = json.loads(line)
                existing[(r["from"], r["to"], r["kind"])] = r
    if existing:
        items = [it for it in items
                 if (it["from"], it["to"], it["kind"]) not in existing]
        print("resume: %d already answered, %d still open"
              % (len(existing), len(items)), flush=True)
    if not items:
        return 0
    counts = {}
    for it in items:
        counts[it["kind"]] = counts.get(it["kind"], 0) + 1
    print("by kind:", dict(sorted(counts.items())))
    if not a.answer and not a.dry_run:
        return 0

    cfg = P.backend_config(a.backend)
    if a.model:
        cfg["model"] = a.model
    print("backend %s model %s" % (cfg["backend"], cfg["model"]), flush=True)

    def ask(block):
        try:
            text = P.call_model(cfg, prompt_for(block), timeout=120, system=SYS)
        except Exception as exc:                       # noqa: BLE001
            return block, "error %r" % (exc,)
        records = {}
        for ident, ans in parse(text, block).items():
            src = next(it for it in block if it["id"] == ident)
            records[ident] = {"paper": src["paper"], "from": src["from"],
                              "to": src["to"], "kind": src["kind"], **ans}
        return block, records

    if a.dry_run:
        print(prompt_for(items[:BATCH])[:1600])
        return 0

    tasks = [items[i:i + BATCH] for i in range(0, len(items), BATCH)]
    answers = {"%s::%s::%s" % (r["from"], r["to"], r["kind"]): r
               for r in existing.values()}
    lock = threading.Lock()

    def save():
        tmp = a.out + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            for ident, ans in sorted(answers.items()):
                fh.write(json.dumps(ans, ensure_ascii=False) + "\n")
        os.replace(tmp, a.out)

    done = 0
    with cf.ThreadPoolExecutor(max_workers=a.workers) as pool:
        futs = [pool.submit(ask, b) for b in tasks]
        for fut in cf.as_completed(futs):
            block, out = fut.result()
            if isinstance(out, str):
                print("  batch failed:", out, flush=True)
                continue
            with lock:
                answers.update(out)
                done += 1
                if done % 10 == 0 or done == len(tasks):
                    save()
                    print("  %d/%d batches, %d answers"
                          % (done, len(tasks), len(answers)), flush=True)
    with lock:
        save()
    from collections import Counter
    print("answers", len(answers), "->", a.out)
    print("decisions", dict(Counter(v["decision"] for v in answers.values())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
