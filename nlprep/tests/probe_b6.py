#!/usr/bin/env python3
"""Probes for batch 6: a separator's argument is not mathematics."""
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


def analyse(body, paper="P1"):
    """Run the real lexicon on one formula and read its output."""
    tmp = tempfile.mkdtemp()
    try:
        json.dump({"formulas": [{"id": "MATH1", "expanded": body,
                                 "kind": "inline", "role": "term"}]},
                  open(os.path.join(tmp, "formulas.json"), "w"))
        r = subprocess.run([sys.executable, LEX,
                            os.path.join(tmp, "formulas.json"),
                            "-o", os.path.join(tmp, "out.json"),
                            "--no-judgements"],
                           capture_output=True, text=True, cwd=GTED)
        out = json.load(open(os.path.join(tmp, "out.json")))
        return out
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---- 1. \tag{WPIC}: no symbols, no juxtapositions ----------------------
out = analyse(r"\tag{WPIC} Z_1(T;F):=1")
syms = set((out.get("symbols") or {}))
check("1a. \\tag{WPIC} does not add symbols",
      not ({"W", "P", "I", "C"} & syms), str(sorted(syms))[:160])
check("1b. and no juxtaposition of its letters",
      not any(k.startswith("W ") or k.startswith("P ") for k in
              (out.get("constructions") or {})),
      str(list(out.get("constructions") or {})[:6]))

# ---- 2. \hspace{0.5cm}: no phantom c·m --------------------------------
out = analyse(r"a\hspace{0.5cm}b")
check("2. \\hspace{0.5cm} adds no symbols",
      not ({"c", "m"} & set(out.get("symbols") or {})),
      str(sorted(set(out.get("symbols") or {}))))

# ---- 3. \colon declares a function signature like ":" -----------------
def analyse_two(decl, use):
    tmp = tempfile.mkdtemp()
    try:
        json.dump({"formulas": [
            {"id": "MATH1", "expanded": decl, "kind": "inline", "role": "term"},
            {"id": "MATH2", "expanded": use, "kind": "inline", "role": "term"}]},
            open(os.path.join(tmp, "formulas.json"), "w"))
        subprocess.run([sys.executable, LEX,
                        os.path.join(tmp, "formulas.json"),
                        "-o", os.path.join(tmp, "out.json"),
                        "--no-judgements"], capture_output=True, text=True,
                       cwd=GTED)
        return json.load(open(os.path.join(tmp, "out.json")))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


for decl in (r"f: A\to B", r"f\colon A\to B"):
    out = analyse_two(decl, "f(x)=0")
    con = out.get("constructions") or {}
    got = [(k, v.get("reading"), v.get("source")) for k, v in con.items()]
    check("3. %-18s declares f (reading from the arrow)" % decl,
          any("arrow" in str(s) for _k, _r, s in got), str(got)[:200])

# ---- 4. a text variant's argument is consumed, not parsed -------------
out = analyse(r"a\textup{and}b")
check("4. \\textup{and} does not become an operator or symbol",
      not ({"and"} & set(out.get("operators") or {}))
      and not ({"a", "n", "d"} <= set(out.get("symbols") or {})),
      json.dumps({"ops": list(out.get("operators") or {}),
                  "syms": sorted(set(out.get("symbols") or {}))})[:200])

bad = [x for x in RESULTS if not x[1]]
print("\n%d green, %d red" % (len(RESULTS) - len(bad), len(bad)))
sys.exit(1 if bad else 0)
