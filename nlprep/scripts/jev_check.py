#!/usr/bin/env python3
"""Judge candidate contexts with Jev (TypeSafe System One), a typed decision model.

    python3 jev_check.py --windows context_windows.jsonl --answer --out jev_answers.jsonl

Each window becomes one request: the state carries the statement and its candidates,
and every candidate is a Choice question with the five decisions.  Jev returns a
typed answer per candidate instead of free text, so there is no JSON to repair.

Needs TYPESAFE_API_KEY in the environment; the endpoint defaults to
https://api.typesafe.ai/v1/systemone and can be overridden with JEV_API_BASE.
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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pending_names as P  # noqa: E402

DECISIONS = ("premise", "notation", "reference", "unrelated", "abstain")
CRITERIA = {
    "premise": "the statement uses an assumption or convention stated in the "
               "candidate; without it the meaning changes",
    "notation": "the statement uses a notation or definition introduced in the "
                "candidate",
    "reference": "the candidate is only mentioned, compared or pointed to",
    "unrelated": "no relation",
    "abstain": "cannot decide",
}
DEFAULT_BASE = "https://jevmodel.org/v1/systemone"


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


def expand(text, fmap):
    if not fmap:
        return text
    return re.sub(r"MATH\d+",
                  lambda m: (fmap.get(m.group(0)) or {}).get("expanded")
                  or m.group(0), text or "")


def build_request(window, model):
    items = window["items"]
    state = {
        "statement": window.get("a_text") or "",
        "candidates": [{"id": "c%d" % i, "text": it.get("text") or ""}
                       for i, it in enumerate(items)],
    }
    questions = {}
    for i, _ in enumerate(items):
        questions["c%d" % i] = {
            "type": "choice",
            "instructions": "Does the statement need the assumption, notation or "
                            "reference supplied by candidate c%d? Judge candidate "
                            "c%d only." % (i, i),
            "criteria": CRITERIA,
        }
    return {"model": model, "state": state, "questions": questions}


def parse_answer(answer):
    """Read the chosen option out of a typed Jev answer, tolerantly."""
    if isinstance(answer, str):
        return answer if answer in DECISIONS else None
    if not isinstance(answer, dict):
        return None
    for key in ("choice", "value", "option", "label", "selected", "answer"):
        v = answer.get(key)
        if isinstance(v, str) and v in DECISIONS:
            return v
    probs = answer.get("probabilities") or answer.get("distribution") or {}
    if isinstance(probs, dict):
        best = max(((v, k) for k, v in probs.items()
                    if k in DECISIONS and isinstance(v, (int, float))),
                   default=None)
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


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--windows", required=True)
    ap.add_argument("--answer", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--model", default="jev-latest",
                    help="jev-latest resolves to jev-1.14.0; the pinned "
                         "jev-1.14.0 id needs a paid plan")
    ap.add_argument("--base", default=os.environ.get("JEV_API_BASE", DEFAULT_BASE))
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--formulas-root", default=os.path.expanduser("~/nlprep-data/symruns"))
    ap.add_argument("--out", default="jev_answers.jsonl")
    a = ap.parse_args(argv)
    wins = [json.loads(l) for l in open(a.windows, encoding="utf-8") if l.strip()]
    fmap_cache = {}
    for w in wins:
        pid = w.get("paper") or ""
        if pid not in fmap_cache:
            fmap_cache[pid] = load_formulas(pid, a.formulas_root)
        fm = fmap_cache[pid]
        if fm:
            w["a_text"] = expand(w.get("a_text") or "", fm)
            for it in w.get("items") or []:
                it["text"] = expand(it.get("text") or "", fm)
    if a.limit:
        wins = wins[:a.limit]
    print("%d windows" % len(wins), flush=True)
    if a.dry_run:
        print(json.dumps(build_request(wins[0], a.model), ensure_ascii=False,
                         indent=1)[:1800])
        return 0
    key = P._setting("JEVMODEL_API_KEY") or P._setting("TYPESAFE_API_KEY")
    if not a.answer or not key:
        print("need --answer and TYPESAFE_API_KEY", flush=True)
        return 0
    lock = threading.Lock()
    out = open(a.out, "w", encoding="utf-8")

    def run(w):
        rows = []
        items = w["items"]
        for start in range(0, len(items), 8):
            chunk = items[start:start + 8]
            sub = {"paper": w["paper"], "prop": w["prop"],
                   "a_text": w.get("a_text") or "", "items": chunk}
            try:
                resp = post(a.base, key, build_request(sub, a.model))
            except Exception as exc:                   # noqa: BLE001
                return w, "error %r" % (exc,)
            answers = resp.get("answers") or {}
            for i, it in enumerate(chunk):
                dec = parse_answer(answers.get("c%d" % i))
                if dec:
                    rows.append({"paper": w["paper"], "prop": w["prop"],
                                 "node": it.get("node"), "sid": it.get("sid"),
                                 "kind": it.get("kind"), "decision": dec})
        return w, rows

    done = 0
    with cf.ThreadPoolExecutor(max_workers=a.workers) as pool:
        for fut in cf.as_completed([pool.submit(run, w) for w in wins]):
            w, rows = fut.result()
            if isinstance(rows, str):
                print("  %s failed: %s" % (w.get("prop"), rows), flush=True)
                continue
            with lock:
                for r in rows:
                    out.write(json.dumps(r, ensure_ascii=False) + "\n")
                done += 1
                if done % 5 == 0 or done == len(wins):
                    out.flush()
                    print("  %d/%d windows, %d answers"
                          % (done, len(wins), done), flush=True)
    out.close()
    print("done ->", a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
