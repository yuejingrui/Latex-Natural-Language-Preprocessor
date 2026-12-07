#!/usr/bin/env python3
"""Probes for GAPS.md step 4: the deletion amounts are on the record."""
import json
import os
import shutil
import subprocess
import sys

GTED = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RESULTS = []


def check(label, ok, detail=""):
    RESULTS.append((label, ok))
    print("  %-58s %s%s" % (label, "green" if ok else "RED",
                            ("  " + detail) if not ok else ""))


def run_paper(tex, outdir):
    return subprocess.run(["sh", "nlprep/nlprep.sh", "paper", tex, outdir,
                           "--no-ask"], cwd=GTED, capture_output=True,
                          text=True, timeout=1800)


tmp = "/tmp/probe_dgroup"
shutil.rmtree(tmp, ignore_errors=True)
os.makedirs(tmp)

# ---- a paper with a footnote and a table --------------------------------
paper = os.path.join(tmp, "p.tex")
open(paper, "w").write(
    "\\documentclass{article}\n\\begin{document}\n"
    "A sentence with a note\\footnote{a remark that leaves the text}. End.\n"
    "\\begin{table}\\begin{tabular}{ll} a & b \\\\ c & d \\end{tabular}"
    "\\caption{gone}\\end{table}\n"
    "After the table we continue. Done.\n"
    "\\end{document}\n")
out = os.path.join(tmp, "run")
r = run_paper(paper, out)
led = os.path.join(out, "issues_normalize.json")
doc = json.load(open(led, encoding="utf-8")) if os.path.exists(led) else {}
counts = doc.get("counts") or {}
stats = json.load(open(os.path.join(out, "normalize-stats.json"),
                          encoding="utf-8")).get("stats") or {}
check("1. the footnote is preserved, not deleted",
      stats.get("content_preserved:footnote") == 1, str(stats))
blocks = (json.load(open(os.path.join(out, "content_blocks.json"),
                         encoding="utf-8"))
          if os.path.exists(os.path.join(out, "content_blocks.json")) else [])
by_kind = {b.get("kind"): b for b in blocks}
check("2. its raw text is kept verbatim",
      "a remark that leaves the text" in (by_kind.get("footnote", {}).get("raw") or ""),
      str([(b.get("kind"), (b.get("raw") or "")[:30]) for b in blocks]))
check("3. the float is preserved as pending",
      stats.get("content_preserved:table") == 1
      and (by_kind.get("float", {}).get("status") == "pending"),
      str([(b.get("kind"), b.get("status")) for b in blocks]))

forms = json.load(open(os.path.join(out, "formulas.json"), encoding="utf-8"))
forms = forms["formulas"] if isinstance(forms, dict) else forms
check("4. a content reference anchors each block",
      sorted(f.get("ref_kind") for f in forms if f.get("ref_kind") == "content")
      == ["content", "content"], str([(f["id"], f.get("ref_kind")) for f in forms]))

mdoc = json.load(open(os.path.join(out, "issues.json"), encoding="utf-8")) \
    if os.path.exists(os.path.join(out, "issues.json")) else {}
check("5. nothing is recorded as a deletion",
      "drop:footnote" not in (mdoc.get("counts") or {})
      and "drop:float" not in (mdoc.get("counts") or {}),
      str(mdoc.get("counts")))
check("6. the run reports the kept content as pending",
      r.returncode in (1, 3), "rc=%d" % r.returncode)

# ---- a paper without deletions writes nothing ---------------------------
clean = os.path.join(tmp, "c.tex")
open(clean, "w").write("\\documentclass{article}\n\\begin{document}\n"
                       "A plain sentence without deletions. Done.\n"
                       "\\end{document}\n")
out2 = os.path.join(tmp, "run2")
run_paper(clean, out2)
led2 = os.path.join(out2, "issues_normalize.json")
doc2 = json.load(open(led2, encoding="utf-8")) if os.path.exists(led2) else {}
check("7. nothing is recorded when nothing is dropped",
      not (doc2.get("counts") or {}), str(doc2.get("counts")))

shutil.rmtree(tmp, ignore_errors=True)
bad = [x for x in RESULTS if not x[1]]
print("\n%d green, %d red" % (len(RESULTS) - len(bad), len(bad)))
sys.exit(1 if bad else 0)
