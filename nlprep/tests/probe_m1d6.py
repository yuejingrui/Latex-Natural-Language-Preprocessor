import os
#!/usr/bin/env python3
"""Probes for GAPS.md step 2: the cut display (M1) and \\iffalse (D6)."""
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


# ---- M1: a display inside a sentence ------------------------------------
tex = ("In the following, we consider the map\n"
       "\\[ f\\colon X\\to Y \\]\n"
       "defined by $f(x)=x^2$.")
norm, doc = run(tex)
texts = [s["text"] for s in doc["sentences"]]
ids = [f["id"] for f in doc["formulas"]]
orphans = [f["id"] for f in doc["formulas"] if f.get("orphan")]
check("1. the display stays inside its sentence", len(texts) == 1, str(texts))
check("2. no formula is orphaned", not orphans, str(orphans))
check("3. both formulas are used",
      set(ids) <= set((doc["sentences"][0].get("formulas") or [])), str(ids))

# ---- M1 does not join real paragraphs -----------------------------------
tex2 = ("First paragraph ends here.\n\n"
        "\\[ g\\colon A\\to B \\]\n\n"
        "Second paragraph starts here.")
norm2, doc2 = run(tex2)
_s2 = doc2["sentences"]
check("4. a paragraph that starts with a display keeps its break",
      len(_s2) == 3 and _s2[1].get("content_kind") == "formula_only",
      str([(s["text"][:30], s.get("content_kind")) for s in _s2]))

# ---- D6: \iffalse -------------------------------------------------------
tex3 = "Kept text.\n\\iffalse Draft that was commented out. \\fi\nMore text."
norm3, doc3 = run(tex3)
texts3 = [s["text"] for s in doc3["sentences"]]
check("5. the commented-out draft is gone",
      not any("Draft" in t for t in texts3), str(texts3))
check("6. both kept sentences survive", len(texts3) == 2, str(texts3))

# ---- D6: \iftrue keeps its branch --------------------------------------
tex4 = "Before.\n\\iftrue Kept branch. \\fi\nAfter."
norm4, doc4 = run(tex4)
texts4 = [s["text"] for s in doc4["sentences"]]
check("7. \\iftrue keeps the branch",
      any("Kept branch" in t for t in texts4), str(texts4))

bad = [x for x in RESULTS if not x[1]]
print("\n%d green, %d red" % (len(RESULTS) - len(bad), len(bad)))
sys.exit(1 if bad else 0)
