#!/usr/bin/env python3
"""Probes for batch 8: what the paper settles outranks a stale answer."""
import json
import os
import shutil
import subprocess
import sys
import tempfile

GTED = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LEX = os.path.join(GTED, "nlprep", "scripts", "lexicon.py")
RESULTS = []


def check(label, ok, detail=""):
    RESULTS.append((label, ok))
    print("  %-58s %s%s" % (label, "green" if ok else "RED",
                            ("  " + detail) if not ok else ""))


def analyse(formulas, previous=None, answers=None):
    """previous: the output file that already exists (out.json).
    answers: an --merge-answers list in the {"items": [...]} shape."""
    tmp = tempfile.mkdtemp()
    try:
        json.dump({"formulas": formulas},
                  open(os.path.join(tmp, "formulas.json"), "w"))
        out = os.path.join(tmp, "out.json")
        if previous is not None:
            json.dump(previous, open(out, "w"))
        args = [sys.executable, LEX, os.path.join(tmp, "formulas.json"),
                "-o", out, "--no-judgements"]
        if answers is not None:
            ap = os.path.join(tmp, "answers.json")
            json.dump({"items": answers}, open(ap, "w"))
            args += ["--merge-answers", ap]
        r = subprocess.run(args, capture_output=True, text=True, cwd=GTED)
        return json.load(open(out)), r
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---- 1. a declaration overrides an older answer, and says so -------------
prev = {"constructions": {"p (…": {"reading": "label", "source": "llm"}}}
out, r = analyse([{"id": "MATH1", "expanded": r"p: A\to B", "kind": "inline",
                   "role": "term"},
                  {"id": "MATH2", "expanded": "p(x)=0", "kind": "inline",
                   "role": "term"}], previous=prev)
entry = (out.get("constructions") or {}).get("p (…") or {}
check("1a. the declaration wins over the stale answer",
      entry.get("reading") == "apply", json.dumps(entry, ensure_ascii=False)[:150])
check("1b. the override is recorded",
      bool(out.get("overridden_by_paper")) and
      out["overridden_by_paper"][0]["was"] == "label",
      str(out.get("overridden_by_paper"))[:160])

# ---- 2. an answer for a construction this paper lacks is not "skipped" ---
out, r = analyse([{"id": "MATH1", "expanded": "a+b", "kind": "inline",
                   "role": "term"}],
                 answers=[{"key": "no such · thing", "answer": "multiply"}])
check("2. an unknown construction key is reported as such",
      "unknown construction 1" in r.stdout, r.stdout.strip()[-160:])

bad = [x for x in RESULTS if not x[1]]
print("\n%d green, %d red" % (len(RESULTS) - len(bad), len(bad)))
sys.exit(1 if bad else 0)
