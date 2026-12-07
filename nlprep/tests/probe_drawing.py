import os
#!/usr/bin/env python3
"""Probes for the drawing rule: a macro that only draws is not expanded."""
import sys

HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "nlprep", "scripts")
sys.path.insert(0, HERE)
import latex2nl as L  # noqa: E402
import normalize as N  # noqa: E402

RESULTS = []


def check(label, ok, detail=""):
    RESULTS.append((label, ok))
    print("  %-58s %s%s" % (label, "green" if ok else "RED",
                            ("  " + detail) if not ok else ""))


def run(tex):
    L.use_canonical_names()
    norm = N.Normalizer().normalize(tex)
    conv = L.LatexToNL()
    conv.canonical = True
    return norm, conv.convert(norm)


HS = r"""\newcommand\hollowslash{\setbox0=\hbox{/}\def\holwd{3pt}%
  \stackengine{-.3pt}{/}{\rlap{\kern-1pt\rule{\holwd}{.4pt}}}{O}{r}{F}{F}{S}%
  \kern\dimexpr\holwd-\wd0-.2pt\relax}
The map $X\hollowslash Z_G$ is the quotient. End."""

TF = r"""\newcommand\twoforests{\bsegment
  \htext (-47 15){\large $\big($}
  \htext (48 15){\large $\big)$}
  \htext (0 3){$,$}
  \move (-19 0)
  \bsegment \move (0 0) \lvec (-7 15)
  \esegment
  \esegment}
Before the display.
$$\twoforests$$
After the display we continue."""

PLAIN = r"""\newcommand\R{\mathbb{R}}The field $\R$ is ordered. End."""

# ---- 1. a drawing macro is kept whole ------------------------------------
norm, doc = run(HS)
forms = [f["expanded"] for f in doc["formulas"]]
check("1. the drawing macro is not expanded",
      "\\hollowslash" in norm and "\\stackengine" not in norm,
      repr(norm)[:120])
check("2. the formula keeps it as one symbol",
      forms == [r"X\hollowslash Z_G"], str(forms))
check("3. no construction is made out of its arguments",
      all("{" not in f for f in forms), str(forms))

# ---- 2. a drawing macro inside a display --------------------------------
norm, doc = run(TF)
forms = [f["expanded"] for f in doc["formulas"]]
check("4. no \\htext fragment becomes a formula",
      not any("\\htext" in f for f in forms), str(forms)[:140])
check("5. the display yields one formula",
      len(forms) == 1, str(forms))
_sents = doc["sentences"]
check("6. the display is its own formula_only sentence between two prose halves",
      len(_sents) == 3
      and _sents[1].get("content_kind") == "formula_only"
      and _sents[0]["text"] and _sents[2]["text"],
      str([(s["text"][:30], s.get("content_kind")) for s in _sents])[:160])

# ---- 3. an ordinary macro still expands ---------------------------------
norm, doc = run(PLAIN)
check("7. a normal macro is still expanded",
      "\\mathbb{R}" in norm and "\\R" not in norm, repr(norm)[:100])
check("8. its formula reads the field",
      [f["expanded"] for f in doc["formulas"]] == [r"\mathbb{R}"],
      str([f["expanded"] for f in doc["formulas"]]))

bad = [x for x in RESULTS if not x[1]]
print("\n%d green, %d red" % (len(RESULTS) - len(bad), len(bad)))
sys.exit(1 if bad else 0)
