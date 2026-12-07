#!/usr/bin/env python3
"""Find papers that are not fixed points and show where pass 2 differs."""
import difflib
import os
import sys

GTED = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(GTED, "nlprep", "scripts"))
import normalize as N  # noqa: E402

CORPUS = os.path.join(GTED, "newarticle")
import argparse  # noqa: E402

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("step", nargs="?", type=int, default=14,
                help="take every STEP-th paper")
ap.add_argument("limit", nargs="?", type=int, default=4,
                help="show at most LIMIT diffs")
a = ap.parse_args()
STEP, LIMIT = a.step, a.limit

with open(os.path.join(CORPUS, "manifest.tsv"), encoding="utf-8") as fh:
    next(fh)
    rows = [(p[0], p[5]) for p in (l.rstrip("\n").split("\t") for l in fh)
            if len(p) >= 6][::STEP]

bad = []
for pid, root in rows:
    tex = os.path.join(CORPUS, pid, root)
    src = N.read_source(tex)
    if not src.strip():
        bad.append((pid, "<empty source>", "<not read>"))
        continue
    styles = N.local_styles(tex, src)
    # paper=pid: the per-paper answers (296 names in 55 papers) only apply
    # when the normaliser knows which paper it is looking at.
    n = N.Normalizer(paper=pid)
    a = n.normalize(src, styles)
    # compare one _run pass on the same name table, which is what "idempotent"
    # means here; normalize() already loops internally, so normalizing the
    # output again can never differ and measured nothing.
    b = N.Normalizer(n.names)._run(a, styles)
    if a != b or n.stats.get("not_converged"):
        bad.append((pid, a, b))
print("not fixed: %d of %d" % (len(bad), len(rows)))
for pid, a, b in bad[:LIMIT]:
    print("\n===== %s =====" % pid)
    n = 0
    for line in difflib.unified_diff(a.splitlines(), b.splitlines(), "pass1",
                                     "pass2", lineterm="", n=1):
        print(line[:300])
        n += 1
        if n > 24:
            print("...")
            break
