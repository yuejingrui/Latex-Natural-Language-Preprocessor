#!/usr/bin/env python3
"""Probes for GAPS.md step 6: the small items (M12, M5, D3, D5, R2)."""
import os
import shutil
import subprocess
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


# ---- M12: \\% is a comment, \\\% is a percent ----------------------------
tex = "\\begin{document}\nNote that 5\\% of them fail. 50\\% done.\n\\end{document}\n"
norm, doc = run(tex)
check("1. an escaped percent survives",
      "5%" in norm or "5\\%" in norm, repr(norm)[:80])

tex2 = "\\begin{document}\nKeep this. % drop this comment\nAfter.\n\\end{document}\n"
norm2, _ = run(tex2)
check("2. a real comment is dropped",
      "drop this comment" not in norm2 and "Keep this" in norm2, repr(norm2)[:80])

# ---- M5: a label with braces -------------------------------------------
tex3 = "\\begin{document}\nBy \\ref{a{b}} we know it.\n\\end{document}\n"
norm3, doc3 = run(tex3)
refs = [f for f in doc3["formulas"] if f["kind"] == "ref"]
check("3. a label with braces stays whole",
      refs and refs[0]["ref_target"] == "a{b}", str([r["ref_target"] for r in refs]))
check("4. and nothing of it leaks into the sentence",
      "}" not in doc3["sentences"][0]["text"], doc3["sentences"][0]["text"][:90])

# ---- D3: a proof title keeps its words ---------------------------------
tex4 = "\\begin{document}\n\\proof{Of Lemma 2} The argument is short.\n\\end{document}\n"
norm4, doc4 = run(tex4)
texts4 = " ".join(s["text"] for s in doc4["sentences"])
check("5. the proof title is kept as words", "Of Lemma 2" in texts4, texts4[:100])

# ---- D5: a missing \\input is a source error ---------------------------
tmp = "/tmp/probe_small"
shutil.rmtree(tmp, ignore_errors=True)
os.makedirs(tmp)
paper = os.path.join(tmp, "p.tex")
open(paper, "w").write("\\documentclass{article}\n\\begin{document}\n"
                       "\\input{chapters/missing}\n"
                       "The rest of the paper. Done.\n\\end{document}\n")
r = subprocess.run(["sh", "nlprep/nlprep.sh", "paper", paper,
                    os.path.join(tmp, "run"), "--no-ask"],
                   cwd=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), capture_output=True, text=True,
                   timeout=1800)
import json
led = os.path.join(tmp, "run", "issues_normalize.json")
doc5 = json.load(open(led, encoding="utf-8")) if os.path.exists(led) else {}
print("ledger kinds:", doc5.get("counts"))
check("6. the missing input is recorded",
      "human:source_error" in (doc5.get("counts") or {}), str(doc5.get("counts")))

# ---- R2: one stats file name -------------------------------------------
src = open(os.path.join(HERE, "run_corpus.py"), encoding="utf-8").read()
check("7. the corpus runner writes normalize-stats.json",
      "normalize-stats.json" in src and "normalize_stats.json" not in src,
      "still the old name")
shutil.rmtree(tmp, ignore_errors=True)

bad = [x for x in RESULTS if not x[1]]
print("\n%d green, %d red" % (len(RESULTS) - len(bad), len(bad)))
sys.exit(1 if bad else 0)
