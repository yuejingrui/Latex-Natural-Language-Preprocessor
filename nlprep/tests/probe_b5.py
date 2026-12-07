#!/usr/bin/env python3
"""Probes for batch 5: an answer has to be verifiable before it is applied."""
import json
import os
import shutil
import subprocess
import sys
import tempfile

GTED = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROLES = os.path.join(GTED, "nlprep", "scripts", "roles.py")
RESULTS = []


def check(label, ok, detail=""):
    RESULTS.append((label, ok))
    print("  %-58s %s%s" % (label, "green" if ok else "RED",
                            ("  " + detail) if not ok else ""))


def run(args):
    return subprocess.run([sys.executable, ROLES] + args, capture_output=True,
                          text=True, cwd=GTED)


tmp = tempfile.mkdtemp()
paper_dir = os.path.join(tmp, "P1")
os.makedirs(paper_dir)
fp = os.path.join(paper_dir, "formulas.json")
sp = os.path.join(paper_dir, "sentences.jsonl")
json.dump({"formulas": [{"id": "MATH1", "expanded": "x>0", "role": "term"}]},
          open(fp, "w"))
open(sp, "w").write(json.dumps(
    {"sid": "s1", "text": "Let MATH1 be a set.", "unit": "u1",
     "speech_act": "definition", "formulas": ["MATH1"]}) + "\n")

no_paper = os.path.join(tmp, "nopaper.json")
json.dump({"items": [{"fid": "MATH1", "answer": "constraint",
                      "formula": "x>0"}]}, open(no_paper, "w"))
lib = os.path.join(tmp, "lib.json")
json.dump({"items": [{"paper": "P1", "fid": "MATH1", "answer": "constraint",
                      "formula": "x>0", "by": "assistant"}]}, open(lib, "w"))

# ---- 1. an answer with no paper is skipped and reported ------------------
r = run([fp, sp, "--merge-answers", no_paper, "--judgements", lib])
check("1. paperless answer: not applied, counted as skipped",
      "applied       : 0 (skipped 1" in r.stdout,
      r.stdout.strip()[:160])

# ---- 2. a carried-over entry with no formula is checked against the library
roles_json = os.path.join(paper_dir, "roles.json")
json.dump({"roles": {"MATH1": {"final": "constraint", "source": "manual"}}},
          open(roles_json, "w"))
r = run([fp, sp, "--judgements", lib])
check("2a. it is kept when the library has the same text",
      "dropped" not in r.stdout, r.stdout.strip()[:160])
roles = json.load(open(roles_json))["roles"]
check("2b. and the text is filled in", roles["MATH1"].get("formula") == "x>0",
      str(roles.get("MATH1")))

# ---- 3. an entry the library cannot confirm is dropped -------------------
json.dump({"roles": {"MATH1": {"final": "proposition", "source": "manual"}}},
          open(roles_json, "w"))
empty_lib = os.path.join(tmp, "empty_lib.json")
json.dump({"items": []}, open(empty_lib, "w"))
r = run([fp, sp, "--judgements", empty_lib])
check("3. an unverifiable carry-over is dropped",
      "dropped 1 entries" in r.stdout, r.stdout.strip()[:160])
roles = json.load(open(roles_json))["roles"]
check("3b. so the question comes back", "MATH1" not in roles, str(roles))

# ---- 4. an empty paper id is an error -----------------------------------
r = run([fp, sp, "--paper-id", ""])
check("4. an empty paper id is refused", r.returncode != 0
      and "paper id is empty" in (r.stdout + r.stderr),
      "rc=%d" % r.returncode)

# ---- 5. an explicit --judgements that is missing is an error ------------
r = run([fp, sp, "--judgements", os.path.join(tmp, "nope.json")])
check("5. a missing --judgements is refused", r.returncode != 0
      and "does not exist" in (r.stdout + r.stderr), "rc=%d" % r.returncode)

# ---- 6. a duplicate answer for one fid applies once ---------------------
dup = os.path.join(tmp, "dup.json")
json.dump({"items": [
    {"paper": "P1", "fid": "MATH1", "answer": "constraint", "formula": "x>0"},
    {"paper": "P1", "fid": "MATH1", "answer": "proposition", "formula": "x>0"}]},
    open(dup, "w"))
json.dump({"roles": {}}, open(roles_json, "w"))
r = run([fp, sp, "--merge-answers", dup, "--judgements", empty_lib])
roles = json.load(open(roles_json))["roles"]
check("6. a duplicate applies once (first wins)",
      roles.get("MATH1", {}).get("final") == "constraint",
      str(roles.get("MATH1")))

shutil.rmtree(tmp, ignore_errors=True)
bad = [x for x in RESULTS if not x[1]]
print("\n%d green, %d red" % (len(RESULTS) - len(bad), len(bad)))
sys.exit(1 if bad else 0)
