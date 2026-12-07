#!/usr/bin/env python3
"""Probes for the lexicon tail: unknown symbols, \\not, side-condition counts."""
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


def analyse(formulas):
    tmp = tempfile.mkdtemp()
    try:
        json.dump({"formulas": formulas},
                  open(os.path.join(tmp, "formulas.json"), "w"))
        r = subprocess.run([sys.executable, LEX,
                            os.path.join(tmp, "formulas.json"),
                            "-o", os.path.join(tmp, "out.json"),
                            "--no-judgements"],
                           capture_output=True, text=True, cwd=GTED)
        return json.load(open(os.path.join(tmp, "out.json"))), r
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---- 一.11: an unknown control symbol is reported, not guessed ----------
out, r = analyse([{"id": "MATH1", "expanded": r"x\/y", "kind": "inline",
                   "role": "term"}])
syms = set(out.get("symbols") or {})
check("11a. x\\/y does not create a symbol named \\/",
      "\\/" not in syms, str(sorted(syms))[:120])
check("11b. and it is listed as an unknown command",
      "\\/" in (out.get("unknown_commands") or {}),
      str(list(out.get("unknown_commands") or {}))[:120])

# ---- 一.15: \not negates the following relation --------------------------
# relations are not written to the output, so this is checked on the parse
sys.path.insert(0, os.path.join(GTED, "nlprep", "scripts"))
import lexicon as LX  # noqa: E402

lex = LX.Lexicon.load(os.path.join(GTED, "nlprep", "data",
                                   "latex_lexicon.json"))
scan = LX.FormulaScan(lex, r"x \not\in H")
breaks = [it["text"] for it in scan.top if it["t"] == "break"]
check("15a. x \\not\\in H keeps the negation on the relation",
      "\\not\\in" in breaks, str(breaks))
scan2 = LX.FormulaScan(lex, r"x \in H")
breaks2 = [it["text"] for it in scan2.top if it["t"] == "break"]
check("15c. a plain \\in is untouched", "\\in" in breaks2, str(breaks2))

# ---- 一.15b: ! is a postfix, not spacing --------------------------------
data = json.load(open(os.path.join(GTED, "nlprep", "data",
                                   "latex_lexicon.json"), encoding="utf-8"))
check("15b. '!' is a postfix in the table",
      data["control_symbols"].get("!") == "postfix",
      str(data["control_symbols"].get("!")))

# ---- 一.13: side conditions are not formulas ----------------------------
out, r = analyse([{"id": "MATH1", "expanded": "a=0", "kind": "display",
                   "role": "term", "side_conditions": ["(1\\le h)"]}])
s = out.get("summary") or {}
check("13a. one formula, one side condition",
      s.get("formulas") == 1 and s.get("side_conditions") == 1, str(s)[:160])
out, r = analyse([{"id": "MATH1", "raw": "a=0", "kind": "display",
                   "role": "term"}])
check("13b. a record with no expanded form is reported",
      "no expanded form" in r.stdout, r.stdout.strip()[-120:])

bad = [x for x in RESULTS if not x[1]]
print("\n%d green, %d red" % (len(RESULTS) - len(bad), len(bad)))
sys.exit(1 if bad else 0)
