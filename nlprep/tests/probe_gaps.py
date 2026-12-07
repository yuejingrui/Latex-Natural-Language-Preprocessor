#!/usr/bin/env python3
"""Probes for the ledger and the output checks (GAPS.md step 1)."""
import json
import os
import shutil
import subprocess
import sys

GTED = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPT = os.path.join(GTED, "nlprep", "scripts", "verify_output.py")
RESULTS = []


def check(label, ok, detail=""):
    RESULTS.append((label, ok))
    print("  %-58s %s%s" % (label, "green" if ok else "RED",
                            ("  " + detail) if not ok else ""))


def run(args, cwd=GTED):
    return subprocess.run(args, capture_output=True, text=True, cwd=cwd)


# ---- 1. the registry refuses an unregistered kind ------------------------
r = run([sys.executable, SCRIPT, "--self-test"])
check("1. the ledger refuses an unregistered kind",
      r.returncode == 0 and "unregistered kind is refused" in r.stdout,
      r.stdout[-160:] + r.stderr[-120:])

# ---- 2. every kind in the table has a route and a gate ------------------
kinds = json.load(open(os.path.join(GTED, "nlprep/data/issue_kinds.json"),
                       encoding="utf-8"))["kinds"]
bad = [k for k, v in kinds.items()
       if v.get("route") not in ("code", "human", "check", "ledger", "downstream")
       and not str(v.get("route", "")).startswith("todo:")]
check("2. every registered kind has a destination", not bad, str(bad))
check("3. every registered kind declares a gate",
      all(v.get("gate") in ("hard", "soft", "none") for v in kinds.values()),
      str([k for k, v in kinds.items() if v.get("gate") not in
           ("hard", "soft", "none")]))

# ---- 3. M1 is fixed: the display stays in its sentence -------------------
tmp = "/tmp/probe_gaps"
shutil.rmtree(tmp, ignore_errors=True)
os.makedirs(tmp)
paper = os.path.join(tmp, "m1.tex")
open(paper, "w").write("In the following, we consider the map\n"
                       "\\[ f\\colon X\\to Y \\]\n"
                       "defined by $f(x)=x^2$.\n")
out = os.path.join(tmp, "run")
r = run(["sh", "nlprep/nlprep.sh", "paper", paper, out, "--no-ask"])
check("4. the display stays inside its sentence now", r.returncode == 0,
      "rc=%d\n%s" % (r.returncode, r.stdout[-200:]))
sentences = [json.loads(l) for l in
             open(os.path.join(out, "sentences.jsonl"), encoding="utf-8")]
_doc = json.load(open(os.path.join(out, "formulas.json"), encoding="utf-8"))
_forms = _doc["formulas"] if isinstance(_doc, dict) else _doc
check("5. one sentence, no orphan", len(sentences) == 1
      and not any(f.get("orphan") for f in _forms),
      str([s["text"] for s in sentences])[:140])

# ---- 4. a cut sentence trips C1 and fails the gate ----------------------
fake = os.path.join(tmp, "fake")
os.makedirs(fake)
with open(os.path.join(fake, "sentences.jsonl"), "w", encoding="utf-8") as fh:
    for i, text in enumerate(["We have MATH1", "defined by MATH2."], 1):
        fh.write(json.dumps({"sid": "s%d" % i, "text": text, "tokens": text.split(),
                             "formulas": ["MATH%d" % i], "section": "",
                             "title": None, "env": "prose", "unit": "prose#1",
                             "speech_act": "assertion", "words": 3, "flags": []}) + "\n")
json.dump({"formulas": [
    {"id": "MATH1", "kind": "display", "role": "term", "expanded": "x",
     "raw": "x", "orphan": True},
    {"id": "MATH2", "kind": "inline", "role": "term", "expanded": "y",
     "raw": "y", "orphan": None},
]}, open(os.path.join(fake, "formulas.json"), "w"))
r = run([sys.executable, SCRIPT, fake, "--strict"])
check("6. a cut sentence is a hard C1 hit (rc 1)", r.returncode == 1,
      r.stdout[-200:])
doc = json.load(open(os.path.join(fake, "issues.json"), encoding="utf-8"))
check("7. the ledger is written with counts",
      (doc.get("counts") or {}).get("check:C1", 0) >= 1, str(doc.get("counts")))

# ---- 5. pending questions exit 3 ---------------------------------------
clean = os.path.join(tmp, "clean.tex")
open(clean, "w").write("We have $f(x)=\\text{qqqq}(y)$. The result follows.\n")
out2 = os.path.join(tmp, "run2")
r = run(["sh", "nlprep/nlprep.sh", "paper", clean, out2, "--no-ask"])
check("8. pending questions exit 3 (not 1)", r.returncode == 3,
      "rc=%d\n%s" % (r.returncode, r.stdout[-200:]))
check("9. the summary prints the status",
      "status         : questions pending" in r.stdout, r.stdout[-160:])

shutil.rmtree(tmp, ignore_errors=True)
bad = [x for x in RESULTS if not x[1]]
print("\n%d green, %d red" % (len(RESULTS) - len(bad), len(bad)))
sys.exit(1 if bad else 0)
