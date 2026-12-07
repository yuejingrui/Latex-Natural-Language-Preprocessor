#!/usr/bin/env python3
"""Probes for the five defects the S1-S9 diff reader found."""
import json
import os
import subprocess
import sys

GTED = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(GTED, "nlprep", "scripts"))
RESULTS = []


def check(label, ok, detail=""):
    RESULTS.append((label, ok))
    print("  %-58s %s%s" % (label, "green" if ok else "RED",
                            ("  " + detail) if not ok else ""))


import normalize as N  # noqa: E402
import latex2nl as L  # noqa: E402

# ---- 1. \in[0,1) must not eat the dollars that follow --------------------
body = ("Let $x\\in[0,1)$ and\n"
        "$$ y = 2 $$\n"
        "$$ z = 3 \\left( a \\right] $$\n"
        "Stop.")
out = N.Normalizer().normalize(body)
check("1. both displays are converted", out.count("\\begin{display}") == 2,
      "displays=%d raw=%d" % (out.count("\\begin{display}"), out.count("$$")))
check("1b. no raw $$ is left", "$$" not in out, out[:120])

# ---- 2. a glued placeholder still counts as referenced -------------------

doc = L.LatexToNL().convert(r"the $k$th power of the map.")
if doc is None:
        doc = L.LatexToNL().convert(r"the $k$th power of the map.")
notes = " ".join(doc.get("notes") or [])
check("2. MATH1th is not reported as unmarked",
      "referenced by no sentence" not in notes, notes[:160])

# ---- 3. a declared operator is still recognised --------------------------
doc = L.LatexToNL().convert(r"""\documentclass{article}
\DeclareMathOperator{\Ric}{Ric}
\begin{document}
We have $F=\textup{Ric}(S)\ge 0$ here.
\end{document}""")
slots = [s for f in doc["formulas"] for s in (f.get("text_slots") or [])]
check("3. the declared name is not an open question",
      not any(s.get("kind") == "unclassified" and s.get("raw") == "Ric"
              for s in slots),
      str(slots)[:160])

# ---- 4. Im / Re from the lexicon are functions ---------------------------
doc = L.LatexToNL().convert(r"We have $x=\text{Im}(z)$ and $y=\text{Re}(w)$ here.")
slots = [s for f in doc["formulas"] for s in (f.get("text_slots") or [])]
check("4. Im and Re are not unclassified",
      not any(s.get("raw") in ("Im", "Re") and s.get("kind") == "unclassified"
              for s in slots), str(slots)[:160])

# ---- 5. a reference in a dropped sentence is marked, not left bare -------
doc = L.LatexToNL().convert("See \\ref{a}.\n\n(\\ref{b})")
unmarked = [r["id"] for r in doc["formulas"]
            if r.get("kind") == "ref" and not r.get("orphan")]
notes = " ".join(doc.get("notes") or [])
check("5. reference records carry an anchor",
      "referenced by no sentence" not in notes, notes[:160] + str(unmarked))

bad = [x for x in RESULTS if not x[1]]
print("\n%d green, %d red" % (len(RESULTS) - len(bad), len(bad)))
sys.exit(1 if bad else 0)
