#!/usr/bin/env python3
"""Probes for batch 2: --reanchor must not delete answers it cannot check."""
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


def run(args, cwd=GTED):
    return subprocess.run([sys.executable, ROLES] + args, capture_output=True,
                          text=True, cwd=cwd)


# a tiny library and a tiny run, so the two cases are separable
tmp = tempfile.mkdtemp()
lib = os.path.join(tmp, "lib.json")
run_dir = os.path.join(tmp, "run")
os.makedirs(os.path.join(run_dir, "P1"))
os.makedirs(os.path.join(run_dir, "P2"))

sent_p1 = "Let MATH1 be a set."
json.dump({"formulas": [{"id": "MATH1", "expanded": "x>0", "role": "term"}]},
          open(os.path.join(run_dir, "P1", "formulas.json"), "w"))
open(os.path.join(run_dir, "P1", "sentences.jsonl"), "w").write(
    json.dumps({"sid": "s1", "text": sent_p1, "unit": "u1"}) + "\n")
json.dump({"formulas": [{"id": "MATH1", "expanded": "y>0", "role": "term"}]},
          open(os.path.join(run_dir, "P2", "formulas.json"), "w"))
open(os.path.join(run_dir, "P2", "sentences.jsonl"), "w").write(
    json.dumps({"sid": "s1", "text": "Let MATH1 be a set.", "unit": "u1"})
    + "\n")

items = [
    {"paper": "P1", "fid": "MATH1", "sentence": "Let <<MATH1>> be a set.",
     "formula": "x>0", "answer": "constraint", "by": "assistant"},
    # this paper is in the run
    {"paper": "P9", "fid": "MATH1", "sentence": "Let <<MATH1>> be a set.",
     "formula": "z>0", "answer": "constraint", "by": "assistant"},
    # this paper is NOT in the run: there is nothing to check it against
    {"paper": "P1", "fid": "MATH1", "sentence": "Let <<MATH7>> be a set.",
     "formula": "x>0", "answer": "proposition", "by": "person"},
]
json.dump({"_about": "t", "items": items}, open(lib, "w"))

# ---- A. missing paper: refuse, keep the file, report the unverified ------
before = open(lib).read()
report = os.path.join(tmp, "r.json")
r = run(["--reanchor", "--run", run_dir, "--judgements", lib,
         "--report", report])
check("A. a paper outside the run makes it refuse (rc 2)", r.returncode == 2,
      "rc=%d out=%r" % (r.returncode, (r.stdout + r.stderr)[:120]))
check("A. the library is untouched", open(lib).read() == before)
check("A. the report is written and names the unverified answer",
      os.path.exists(report)
      and any(u["item"]["paper"] == "P9"
              for u in json.load(open(report))["unverified"]),
      "report exists=%s" % os.path.exists(report))

# ---- B. with the flag it writes, and the answer is kept -------------------
r = run(["--reanchor", "--run", run_dir, "--judgements", lib,
         "--allow-missing-papers", "--report", report])
doc = json.load(open(lib))
check("B. --allow-missing-papers writes and keeps the answer",
      r.returncode == 0 and any(i["paper"] == "P9" for i in doc["items"]),
      "rc=%d items=%d" % (r.returncode, len(doc["items"])))
check("B. meta is recomputed", doc["meta"].get("items") == len(doc["items"])
      and doc["meta"].get("papers", {}).get("P9") == 1, str(doc["meta"])[:120])
check("B. the unverified papers are recorded in meta",
      doc["meta"].get("unverified_papers") == ["P9"],
      str(doc["meta"].get("unverified_papers")))

# ---- C. a marker that names another id is repaired ------------------------
json.dump({"_about": "t", "items": [
    {"paper": "P1", "fid": "MATH1", "sentence": "Let <<MATH7>> be a set.",
     "formula": "x>0", "answer": "constraint", "by": "assistant"},
]}, open(lib, "w"))
run(["--reanchor", "--run", run_dir, "--judgements", lib])
doc = json.load(open(lib))
check("C. the sentence marker is rewritten to the fid",
      doc["items"][0]["sentence"] == "Let <<MATH1>> be a set.",
      doc["items"][0]["sentence"])

# ---- D. check-answers: absent tables are not a pass ----------------------
# the library has to hold an answer for a paper that has no table here
json.dump({"_about": "t", "items": [
    {"paper": "P1", "fid": "MATH1", "sentence": "Let <<MATH1>> be a set.",
     "formula": "x>0", "answer": "constraint", "by": "assistant"},
    {"paper": "P9", "fid": "MATH1", "sentence": "Let <<MATH1>> be a set.",
     "formula": "z>0", "answer": "constraint", "by": "assistant"},
]}, open(lib, "w"))
r = run(["--check-answers", os.path.join(run_dir, "P1", "formulas.json"),
         "--judgements", lib])
check("D. check-answers returns 2 when an answer had no table",
      r.returncode == 2, "rc=%d out=%r" % (r.returncode,
                                           (r.stdout + r.stderr)[:100]))
r = run(["--check-answers", os.path.join(run_dir, "P1", "formulas.json"),
         "--judgements", lib, "--allow-missing"])
check("D. --allow-missing makes that 0", r.returncode == 0, "rc=%d"
      % r.returncode)

# ---- E. check-answers catches a marker that names another id -------------
json.dump({"_about": "t", "items": [
    {"paper": "P1", "fid": "MATH1", "sentence": "Let <<MATH7>> be a set.",
     "formula": "x>0", "answer": "constraint", "by": "assistant"},
]}, open(lib, "w"))
r = run(["--check-answers", os.path.join(run_dir, "P1", "formulas.json"),
         "--judgements", lib])
check("E. a marker naming another id is reported (rc 1)",
      r.returncode == 1 and "marks" in (r.stdout + r.stderr),
      "rc=%d out=%r" % (r.returncode, (r.stdout + r.stderr)[:120]))

shutil.rmtree(tmp, ignore_errors=True)
bad = [x for x in RESULTS if not x[1]]
print("\n%d green, %d red" % (len(RESULTS) - len(bad), len(bad)))
sys.exit(1 if bad else 0)
