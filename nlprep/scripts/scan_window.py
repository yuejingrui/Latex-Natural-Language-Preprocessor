#!/usr/bin/env python3
"""Scan the context window once and decide, per candidate, whether A needs it.

    python3 scan_window.py --windows context_windows.jsonl --answer --out window_answers.jsonl

This is the 6.8.5 "once" alternative: one prompt per proposition carries A and the
whole (already ranked and truncated) window, and the model marks each candidate as
premise, notation, reference, unrelated or abstain, with quotes for premise/notation.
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

BATCH = 8
SYS_BRIEF = ("You read a mathematical statement A and a list of candidate contexts.  "
             "For each candidate pick exactly one label:\n"
             "premise = A uses an assumption or convention stated in the candidate; "
             "without it the meaning of A changes.  notation = A uses a notation or "
             "definition introduced in the candidate.  reference = the candidate is "
             "only mentioned, compared or pointed to.  unrelated = no relation.  "
             "abstain = cannot decide.\n"
             "Answer JSON only, one entry per candidate, no quotes and no prose: "
             "{\"answers\":[{\"index\":<number>,\"decision\":\"<option>\"}]}")
SYS = ("You read a mathematical statement A and a list of candidate contexts.  For "
       "each candidate say whether A needs it:\n"
       "premise = A uses an assumption or convention stated in the candidate; "
       "without it the meaning of A changes.  notation = A uses a notation or "
       "definition introduced in the candidate.  reference = the candidate is only "
       "mentioned, compared or pointed to.  unrelated = no relation.  abstain = "
       "cannot decide.\n"
       "For premise or notation you MUST quote: quote_a is the exact phrase in A "
       "that uses it, quote_b is the exact phrase in the candidate that provides it. "
       "Both verbatim.  When unsure answer abstain.\n"
       "Answer JSON only: {\"answers\":[{\"index\":<number>,\"decision\":\"<option>\","
       "\"quote_a\":\"...|null\",\"quote_b\":\"...|null\",\"reason\":\"one short "
       "sentence\"}]}")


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


def norm(text):
    return re.sub(r"\s+", " ", (text or "")).strip().lower()


def prompt_for(w, brief=False):
    lines = [SYS_BRIEF if brief else SYS, "", "A:", w.get("a_text") or "",
             "", "candidates:"]
    for i, it in enumerate(w["items"]):
        lines.append("%d. [%s] %s" % (i, it.get("kind"), it.get("text")))
    return "\n".join(lines)


def parse(text, w, brief=False):
    got = P._json_from(text) or {}
    out = []
    n = len(w["items"])
    a_text = norm(w.get("a_text"))
    for a in got.get("answers") or []:
        try:
            idx = int(a.get("index"))
        except (TypeError, ValueError):
            continue
        if not (0 <= idx < n):
            continue
        dec = str(a.get("decision") or "").strip()
        if dec not in ("premise", "notation", "reference", "unrelated", "abstain"):
            continue
        qa = (a.get("quote_a") or "").strip()
        qb = (a.get("quote_b") or "").strip()
        if dec in ("premise", "notation") and not brief:
            if not (qa and qb and norm(qa) in a_text
                    and norm(qb) in norm(w["items"][idx]["text"])):
                continue
        it = w["items"][idx]
        out.append({"node": it["node"], "sid": it.get("sid"),
                    "kind": it["kind"], "decision": dec,
                    "quote_a": qa or None, "quote_b": qb or None,
                    "reason": a.get("reason") or ""})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--windows", required=True)
    ap.add_argument("--formulas-root", default=os.path.expanduser("~/nlprep-data/symruns"))
    ap.add_argument("--answer", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--backend", default=None)
    ap.add_argument("--model", default=None)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--brief", action="store_true",
                    help="enum-only output: index+decision, no quotes")
    ap.add_argument("--chunk", type=int, default=0,
                    help="ask in blocks of this size instead of the whole window")
    ap.add_argument("--out", default="window_answers.jsonl")
    a = ap.parse_args(argv)
    wins = [json.loads(l) for l in open(a.windows, encoding="utf-8") if l.strip()]
    _fmap = {}
    for w in wins:
        pid = w["paper"]
        if pid not in _fmap:
            _fmap[pid] = load_formulas(pid, a.formulas_root)
        fm = _fmap[pid]
        if fm:
            w["a_text"] = expand(w.get("a_text") or "", fm)
            for it in w["items"]:
                it["text"] = expand(it.get("text") or "", fm)
    done = set()
    if not a.chunk and os.path.exists(a.out):
        for line in open(a.out, encoding="utf-8"):
            if line.strip():
                r = json.loads(line)
                done.add((r["paper"], r["prop"]))
    if done:
        print("resume: %d windows already answered, %d open" % (len(done), len(wins)),
              flush=True)
    wins = [w for w in wins if (w["paper"], w["prop"]) not in done]
    if a.limit:
        wins = wins[:a.limit]
    print("%d windows to ask" % len(wins), flush=True)
    if not a.answer and not a.dry_run:
        return 0
    cfg = P.backend_config(a.backend)
    if a.model:
        cfg["model"] = a.model
    print("backend %s model %s" % (cfg["backend"], cfg["model"]), flush=True)

    if a.dry_run:
        print(prompt_for(wins[0], a.brief)[:1600])
        return 0

    answers = {}
    if os.path.exists(a.out):
        for line in open(a.out, encoding="utf-8"):
            if line.strip():
                r = json.loads(line)
                answers.setdefault((r["paper"], r["prop"]), []).append(r)
    lock = threading.Lock()

    def ask(w):
        try:
            text = P.call_model(cfg, prompt_for(w, a.brief), timeout=240,
                    system=SYS_BRIEF if a.brief else SYS)
        except Exception as exc:                       # noqa: BLE001
            return w, "error %r" % (exc,)
        return w, parse(text, w, a.brief)

    def save():
        tmp = a.out + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            for key, rows in sorted(answers.items()):
                for r in rows:
                    fh.write(json.dumps({"paper": key[0], "prop": key[1], **r},
                                        ensure_ascii=False) + "\n")
        os.replace(tmp, a.out)

    tasks = []
    for w in wins:
        if a.chunk and len(w["items"]) > a.chunk:
            for i in range(0, len(w["items"]), a.chunk):
                sub = dict(w)
                sub["items"] = w["items"][i:i + a.chunk]
                tasks.append(sub)
        else:
            tasks.append(w)
    print("%d calls (%d windows, chunk=%d)" % (len(tasks), len(wins), a.chunk),
          flush=True)
    done_n = 0
    with cf.ThreadPoolExecutor(max_workers=a.workers) as pool:
        futs = [pool.submit(ask, t) for t in tasks]
        for fut in cf.as_completed(futs):
            w, out = fut.result()
            if isinstance(out, str):
                print("  window failed:", out, flush=True)
                continue
            key = (w["paper"], w["prop"])
            with lock:
                if a.chunk:
                    answers.setdefault(key, []).extend(out)
                else:
                    answers[key] = out
                done_n += 1
                if done_n % 20 == 0 or done_n == len(tasks):
                    save()
                    print("  %d/%d calls" % (done_n, len(tasks)), flush=True)
    with lock:
        save()
    from collections import Counter
    allrows = [r for rows in answers.values() for r in rows]
    print("answers", len(allrows), "->", a.out)
    print("decisions", dict(Counter(r["decision"] for r in allrows)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
