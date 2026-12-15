#!/usr/bin/env python3
"""Classify sentences with TypeSafe Jev 1.14 (typed Choice), not a chat model.

    python3 jev_classify.py --papers LIST --answer --out classes.jsonl

One request per batch of sentences.  The state carries the batch, every sentence
gets two Choice questions (what it is, and its scope), and Jev answers each by id.
The output has the same shape as llm_direct's classify output, so the existing
assemble reads it unchanged.

Needs TYPESAFE_API_KEY; the endpoint is https://api.typesafe.ai/v1/systemone and
can be overridden with JEV_API_BASE.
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
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import llm_direct as L  # noqa: E402
import pending_names as P  # noqa: E402

MODEL = "jev-latest"  # resolves to jev-1.14.0 on the free tier
DEFAULT_BASE = "https://jevmodel.org/v1/systemone"
BATCH = 4
WHAT_CRITERIA = {
    "definition": "introduces a concept (X is called Y, X is said to be)",
    "notation": "introduces an object, symbol or abbreviation",
    "assumption": "a standing hypothesis or condition, not an object introduction",
    "convention": "a choice or convention the paper adopts",
    "claim": "a theorem/lemma/proposition/corollary statement",
    "prose": "anything else",
}
SCOPE_CRITERIA = {
    "paper": "holds for the whole paper",
    "section": "holds for its whole section",
    "from-here": "holds from this sentence onward",
    "local": "only sets up the immediately following statement",
    "none": "not a standing assumption or convention",
}


def build_request(batch, paper):
    state = {
        "paper": paper,
        "sentences": [{"id": "%s::%s" % (paper, s["sid"]),
                       "text": s["text"],
                       "section": s.get("section") or "",
                       "before_first_prop": s.get("before_first_prop")}
                      for s in batch],
    }
    # question names must be short identifiers (letters, digits, _), so index
    # them q0_what / q0_scope and refer to the sentence inside instructions
    questions = {}
    for i, s in enumerate(batch):
        ident = "%s::%s" % (paper, s["sid"])
        questions["q%d_what" % i] = {
            "type": "choice",
            "instructions": "What is sentence %s? Judge that sentence only."
                            % ident,
            "criteria": WHAT_CRITERIA,
        }
        questions["q%d_scope" % i] = {
            "type": "choice",
            "instructions": "If sentence %s is an assumption or convention, "
                            "what is its scope? Otherwise answer none." % ident,
            "criteria": SCOPE_CRITERIA,
        }
    return {"model": MODEL, "state": state, "questions": questions}


def parse_answer(answer):
    if isinstance(answer, str):
        return answer
    if not isinstance(answer, dict):
        return None
    for key in ("choice", "value", "option", "label", "selected", "answer"):
        v = answer.get(key)
        if isinstance(v, str):
            return v
    probs = answer.get("probabilities") or answer.get("distribution") or {}
    if isinstance(probs, dict):
        best = max(((v, k) for k, v in probs.items()
                    if isinstance(v, (int, float))), default=None)
        if best is not None:
            return best[1]
    return None


def post(base, key, payload, timeout=240):
    req = urllib.request.Request(
        base, data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": "Bearer %s" % key,
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def load_sents(paper, root):
    return L.load_sents(paper, root)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--papers", required=True)
    ap.add_argument("--answer", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--sents-root", default=os.path.expanduser("~/nlprep-data/symruns"))
    ap.add_argument("--formulas-root", default=os.path.expanduser("~/nlprep-data/symruns"))
    ap.add_argument("--selection-root", default=os.path.expanduser("~/nlprep-data/symruns"))
    ap.add_argument("--base", default=os.environ.get("JEV_API_BASE", DEFAULT_BASE))
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", default="classes.jsonl")
    a = ap.parse_args(argv)
    papers = [l.strip() for l in open(a.papers, encoding="utf-8") if l.strip()]

    tasks = []
    for paper in papers:
        sents = load_sents(paper, a.sents_root)
        fmap = L.load_formulas(paper, a.formulas_root)
        props = L.load_jsonl(os.path.join(a.selection_root, paper,
                                          "selection.jsonl"), [])
        sid_pos = {s["sid"]: i for i, s in enumerate(sents)}

        def top(sec):
            return (sec or "").split(" > ")[0].strip()

        first_prop = {}
        for p in props:
            sids = [x.get("sid") for x in (p.get("sentences") or [])
                    if x.get("sid") in sid_pos]
            if not sids:
                continue
            st = top(p.get("section"))
            first_prop[st] = min(first_prop.get(st, 10 ** 9),
                                 min(sid_pos[x] for x in sids))
        items = []
        for i, s in enumerate(sents):
            st = top(s.get("section"))
            fp = first_prop.get(st)
            items.append({"sid": s["sid"],
                          "section": s.get("section") or "",
                          "before_first_prop":
                              (fp is not None and i < fp),
                          "text": L.cut(L.expand(s.get("text") or "", fmap))})
        for j in range(0, len(items), BATCH):
            tasks.append((paper, items[j:j + BATCH]))
    total = sum(len(t[1]) for t in tasks)
    print("%d sentences in %d requests" % (total, len(tasks)), flush=True)
    if a.limit:
        tasks = tasks[:a.limit]
    if a.dry_run:
        print(json.dumps(build_request(tasks[0][1], tasks[0][0]), ensure_ascii=False,
                         indent=1)[:2000])
        return 0
    if not a.answer:
        return 0
    key = P._setting("JEVMODEL_API_KEY") or P._setting("TYPESAFE_API_KEY")
    if not key:
        print("TYPESAFE_API_KEY is not set; put it in the environment.", flush=True)
        return 0

    lock = threading.Lock()
    out = open(a.out, "w", encoding="utf-8")
    added = 0

    def run(task):
        paper, batch = task
        try:
            resp = post(a.base, key, build_request(batch, paper))
        except Exception as exc:                       # noqa: BLE001
            return "error %r" % (exc,)
        answers = resp.get("answers") or {}
        rows = []
        for i, s in enumerate(batch):
            what = parse_answer(answers.get("q%d_what" % i))
            scope = parse_answer(answers.get("q%d_scope" % i))
            if what in WHAT_CRITERIA and scope in SCOPE_CRITERIA:
                rows.append({"paper": paper, "sid": s["sid"],
                             "section": s.get("section") or "",
                             "what": what, "scope": scope,
                             "confidence": "high"})
        return rows

    with cf.ThreadPoolExecutor(max_workers=a.workers) as pool:
        for fut in cf.as_completed([pool.submit(run, t) for t in tasks]):
            rows = fut.result()
            if isinstance(rows, str):
                print("  request failed:", rows, flush=True)
                continue
            with lock:
                for r in rows:
                    out.write(json.dumps(r, ensure_ascii=False) + "\n")
                    added += 1
                out.flush()
    out.close()
    print("classified %d sentences -> %s" % (added, a.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
