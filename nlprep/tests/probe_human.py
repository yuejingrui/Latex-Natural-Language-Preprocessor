#!/usr/bin/env python3
"""Probes for GAPS.md step 3: the three name sources, and the human table."""
import json
import os
import shutil
import subprocess
import sys

GTED = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HUMAN = os.path.join(GTED, "nlprep", "scripts", "human.py")
RUNNER = os.path.join(GTED, "nlprep", "scripts", "run_paper.sh")
RESULTS = []


def check(label, ok, detail=""):
    RESULTS.append((label, ok))
    print("  %-58s %s%s" % (label, "green" if ok else "RED",
                            ("  " + detail) if not ok else ""))


def run(args, cwd=GTED, timeout=1800):
    return subprocess.run(args, capture_output=True, text=True, cwd=cwd,
                          timeout=timeout)


# ---- 1. the human table's own rules -------------------------------------
r = run([sys.executable, HUMAN, "--self-test"])
check("1. the human table dedupes, counts and classifies",
      r.returncode == 0, r.stdout[-200:] + r.stderr[-120:])

# ---- 2. R1: a prose-only name reaches the name question -----------------
tmp = "/tmp/probe_human"
# the probe borrowed the shared table; put it back
path = os.path.join(GTED, "nlprep/data/name_answers.json")
doc = json.load(open(path, encoding="utf-8"))
if "p" in (doc.get("papers") or {}):
    del doc["papers"]["p"]
    json.dump(doc, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(path, "a", encoding="utf-8").write("\n")

shutil.rmtree(tmp, ignore_errors=True)
os.makedirs(tmp)
paper = os.path.join(tmp, "p.tex")
open(paper, "w").write(
    "\\documentclass{article}\n\\begin{document}\n"
    "\\zzznoname First, we have $x$.\n"
    "\\end{document}\n")
out = os.path.join(tmp, "run")
r = run(["sh", RUNNER, paper, out, "--no-ask"])
# the package splitter preserves an unknown prose command as a content
# block instead of raising a name question (11-23 decision); the probe now
# checks that contract: the block keeps the raw command, an anchor points at
# it, and the run reports the content as pending
blocks_path = os.path.join(out, "content_blocks.json")
blocks = (json.load(open(blocks_path, encoding="utf-8"))
          if os.path.exists(blocks_path) else [])
unknown = [b for b in blocks
           if "zzznoname" in (b.get("raw") or "")]
check("2. an unknown prose command is preserved, not dropped",
      bool(unknown) and unknown[0].get("kind") == "prose_macro",
      str([(b.get("kind"), (b.get("raw") or "")[:30]) for b in blocks]))

forms_path = os.path.join(out, "formulas.json")
forms = (json.load(open(forms_path, encoding="utf-8"))
         if os.path.exists(forms_path) else {"formulas": []})
forms = forms["formulas"] if isinstance(forms, dict) else forms
anchored = [f for f in forms if f.get("ref_kind") == "content"]
check("3. the preserved block is anchored by a content reference",
      bool(unknown) and bool(anchored)
      and unknown[0].get("anchor_ref") in [f["id"] for f in anchored],
      str([(f["id"], f.get("ref_kind")) for f in forms]))

# ---- 4. a clean run is not blocked by an empty human table --------------
clean = os.path.join(tmp, "c.tex")
open(clean, "w").write("\\documentclass{article}\n\\begin{document}\n"
                       "A single sentence, complete.\n\\end{document}\n")
out2 = os.path.join(tmp, "run2")
r = run(["sh", RUNNER, clean, out2])
check("4. an empty human table does not fail the run", r.returncode == 0,
      "rc=%d\n%s" % (r.returncode, r.stdout[-200:]))
check("5. and the file is removed",
      not os.path.exists(os.path.join(out2, "human_todo.json")))

# ---- 5. a role the model refuses twice goes to the human table ----------
roles = os.path.join(tmp, "role_todo.json")
json.dump({"items": [{"fid": "MATH9", "answer": None, "asked": 2}]},
          open(roles, "w"))
table = os.path.join(tmp, "human_todo.json")
r = run([sys.executable, HUMAN, "--from-roles", roles, table])
doc = json.load(open(table, encoding="utf-8")) if os.path.exists(table) else {}
check("6. a twice-refused role lands in the human table",
      any(i["reason"] == "model_refused" for i in doc.get("items") or []),
      str(doc.get("counts")))

shutil.rmtree(tmp, ignore_errors=True)
bad = [x for x in RESULTS if not x[1]]
print("\n%d green, %d red" % (len(RESULTS) - len(bad), len(bad)))
sys.exit(1 if bad else 0)
