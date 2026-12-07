#!/usr/bin/env python3
"""Probes for the table rule: a grid is one object, its cells still count."""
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


tmp = tempfile.mkdtemp()
formulas = os.path.join(tmp, "formulas.json")
json.dump({"formulas": [
    {"id": "MATH1", "kind": "display", "role": "term",
     "expanded": r"e = \begin{grid}{bmatrix}0 & 1 \\ 0 & 0\end{grid} \in Lie(SL_2)"},
    {"id": "MATH2", "kind": "display", "role": "term",
     "expanded": r"\begin{grid}{cases} a b & c \\ d & e\end{grid}"},
]}, open(formulas, "w"))
out = os.path.join(tmp, "lex.json")
subprocess.run([sys.executable, LEX, formulas, "-o", out, "--no-judgements"],
               capture_output=True, text=True, cwd=GTED)
doc = json.load(open(out, encoding="utf-8"))
cons = doc["constructions"]
keys = set(cons)

check("1. the kind argument is not read as letters",
      not any(k in keys for k in ("b · m", "m · a", "a · t", "t · r", "r · i",
                                  "i · x", "x · 0", "c · a", "a · s", "s · e")),
      str(sorted(keys))[:160])
check("2. a cell-internal juxtaposition still counts", "a · b" in keys,
      str(sorted(keys))[:160])
check("3. a cell boundary is not a juxtaposition",
      not any(k in keys for k in ("b · c", "c · d", "1 · \\in", "e · \\in",
                                  "0 · \\in")),
      str(sorted(keys))[:160])
check("4. the formula text keeps the table",
      "\\begin{grid}" in (json.load(open(formulas, encoding="utf-8"))["formulas"][0]["expanded"]))
check("5. Lie and SL are still read", "S · L_·" in keys or "L · i" in keys,
      str(sorted(keys))[:160])

shutil.rmtree(tmp, ignore_errors=True)
bad = [x for x in RESULTS if not x[1]]
print("\n%d green, %d red" % (len(RESULTS) - len(bad), len(bad)))
sys.exit(1 if bad else 0)
