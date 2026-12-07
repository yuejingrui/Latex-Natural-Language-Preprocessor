import os
#!/usr/bin/env python3
"""Probes for GAPS.md step 5: the dead branch (J3), the switches (J1), a stray \\fi (J2)."""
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


# ---- J3: a canonical cases grid is piecewise ----------------------------
tex = ("We have\n"
       "\\[ f(x)=\\begin{cases} 1 & x>0 \\\\ 0 & x\\le 0 \\end{cases} \\]\n"
       "for every x.")
norm, doc = run(tex)
roles = [f["role"] for f in doc["formulas"]]
check("1. a cases grid is piecewise", "piecewise" in roles, str(roles))

# ---- J1: \\newif + \\Xtrue decides the branch ---------------------------
tex2 = ("\\newif\\ifdraft\n\\begin{document}\n"
        "\\ifdraft Draft only. \\else Public text. \\fi\n"
        "\\end{document}\n")
norm2, doc2 = run(tex2)
texts2 = [s["text"] for s in doc2["sentences"]]
check("2. \\ifdraft is false: the public branch is kept",
      any("Public text" in t for t in texts2)
      and not any("Draft only" in t for t in texts2), str(texts2))

tex3 = ("\\newif\\ifshow\n\\showtrue\n\\begin{document}\n"
        "\\ifshow Shown text. \\else Hidden text. \\fi\n"
        "\\end{document}\n")
norm3, doc3 = run(tex3)
texts3 = [s["text"] for s in doc3["sentences"]]
check("3. \\showtrue keeps the first branch",
      any("Shown text" in t for t in texts3)
      and not any("Hidden text" in t for t in texts3), str(texts3))

# ---- J2: a stray \\fi before the first opener does not stop the scan ----
tex4 = ("\\begin{document}\n"
        "Stray \\fi then \\iftrue kept branch. \\fi\n"
        "\\end{document}\n")
norm4, doc4 = run(tex4)
texts4 = " ".join(s["text"] for s in doc4["sentences"])
check("4. a stray \\fi is skipped, not fatal", "kept branch" in texts4, texts4[:120])
check("5. and the \\fi markers are gone", "\\fi" not in texts4, texts4[:120])

bad = [x for x in RESULTS if not x[1]]
print("\n%d green, %d red" % (len(RESULTS) - len(bad), len(bad)))
sys.exit(1 if bad else 0)
