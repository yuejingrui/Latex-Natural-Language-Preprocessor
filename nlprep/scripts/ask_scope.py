#!/usr/bin/env python3
"""Ask the model for the scope of each candidate standing-assumption sentence.

    python3 ask_scope.py --papers LIST --answer --out scope_answers.jsonl

A broad regex detects candidate setup sentences (high recall), then the model
decides each one's scope: paper / section / from-here / local / not-setting.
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

CAND = re.compile(
    r"\b(?:let|assume|suppose|fix|throughout|in this paper|in this section|"
    r"from now on|we will use|we always assume|unless otherwise stated|"
    r"now assume|we fix|we also view)\b", re.I)
MATH_ONLY = re.compile(r"MATH\d+")
SCOPES = ("paper", "section", "from-here", "local", "not-setting")
BATCH = 12
SYS = ("You read one sentence of a mathematics paper. It may fix a standing "
       "assumption or convention for a region. Say its scope:\n"
       "paper = holds for the whole paper (\"Throughout\", \"Throughout this "
       "paper\", \"In this paper, we always assume\").\n"
       "section = holds for its whole section (\"In this section\", "
       "\"Throughout this section\").\n"
       "from-here = holds from this sentence onward (\"From now on\", "
       "\"we will assume\", \"Now assume ... throughout this section\").\n"
       "local = a genuine assumption that holds only for the immediately "
       "following statement (\"For the next lemma, assume/fix ...\").\n"
       "not-setting = not a standing assumption: a definition, a claim, prose, "
       "or a bare \"Let X be ...\" that only introduces a symbol or notation "
       "(those go to the symbol table, not here).\n"
       "Answer JSON only: {\"answers\":[{\"id\":\"<id>\",\"scope\":\"<option>\"}]}")


def load_sents(paper, root):
    for ext in ("", ".gz"):
        path = os.path.join(root, paper, "sentences.jsonl" + ext)
        if not os.path.exists(path):
            continue
        rows = []
        opener = gzip.open if path.endswith(".gz") else open
        with opener(path, "rt", encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    rows.append(json.loads(line))
        return rows
    return []


def load_formulas(paper, root):
    for ext in ("", ".gz"):
        path = os.path.join(root, paper, "formulas.json" + ext)
        if not os.path.exists(path):
            continue
        opener = gzip.open if path.endswith(".gz") else open
        with opener(path, "rt", encoding="utf-8") as fh:
            data = json.load(fh)
        return {f.get("id"): f for f in data if isinstance(f, dict)}
    return {}


def cut(text, n=240):
    text = " ".join((text or "").split())
    return text[:n] + ("…" if len(text) > n else "")


def prompt_for(items):
    lines = [SYS, "", "items:"]
    for it in items:
        lines.append(json.dumps({"id": it["id"], "text": it["text"]},
                                ensure_ascii=False))
    return "\n".join(lines)


def parse(text, items):
    got = P._json_from(text) or {}
    out = {}
    want = {it["id"] for it in items}
    for a in got.get("answers") or []:
        ident = str(a.get("id") or "").strip()
        scope = str(a.get("scope") or "").strip()
        if ident in want and scope in SCOPES:
            out[ident] = scope
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--papers", required=True, help="file, one paper id per line")
    ap.add_argument("--sents-root", default=os.path.expanduser("~/nlprep-data/symruns"))
    ap.add_argument("--formulas-root", default=os.path.expanduser("~/nlprep-data/symruns"))
    ap.add_argument("--answer", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--backend", default=None)
    ap.add_argument("--model", default=None)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--out", default="scope_answers.jsonl")
    a = ap.parse_args(argv)
    papers = [l.strip() for l in open(a.papers, encoding="utf-8") if l.strip()]
    items = []
    for paper in papers:
        sents = load_sents(paper, a.sents_root)
        fmap = load_formulas(paper, a.formulas_root)
        for s in sents:
            text = s.get("text") or ""
            if not CAND.search(text):
                continue
            if fmap:
                text = MATH_ONLY.sub(
                    lambda m: (fmap.get(m.group(0)) or {}).get("expanded")
                    or m.group(0), text)
            items.append({"id": "%s::%s" % (paper, s["sid"]),
                          "paper": paper, "sid": s["sid"],
                          "text": cut(text)})
    print("%d candidate setting sentences from %d papers" % (len(items),
                                                             len(papers)),
          flush=True)
    if a.limit:
        items = items[:a.limit]
    if not items:
        return 0
    if not a.answer and not a.dry_run:
        return 0
    cfg = P.backend_config(a.backend)
    if a.model:
        cfg["model"] = a.model
    print("backend %s model %s" % (cfg["backend"], cfg["model"]), flush=True)

    def ask(block):
        try:
            text = P.call_model(cfg, prompt_for(block), timeout=240, system=SYS)
        except Exception as exc:                       # noqa: BLE001
            return block, "error %r" % (exc,)
        return block, parse(text, block)

    if a.dry_run:
        print(prompt_for(items[:BATCH])[:1600])
        return 0

    tasks = [items[i:i + BATCH] for i in range(0, len(items), BATCH)]
    answers = {}
    lock = threading.Lock()

    def save():
        tmp = a.out + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            for ident, scope in sorted(answers.items()):
                src = next(it for it in items if it["id"] == ident)
                fh.write(json.dumps({"paper": src["paper"], "sid": src["sid"],
                                     "scope": scope}, ensure_ascii=False) + "\n")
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
    print("scope", dict(Counter(answers.values())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
