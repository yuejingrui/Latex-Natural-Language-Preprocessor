#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""How the environment and command vocabulary grows with the number of papers.

Three layers, because the survey in 控制2 was about which layer is bounded:

  raw      what the source writes: \\begin{X}, and every \\name
  class    the functional class each environment maps to (env_classes.json)
  outside  what survives normalisation unknown (off-vocabulary names)

Usage:  python3 env_growth.py --run /tmp/curve --limit 600 --out reports/env_growth.png
"""
from __future__ import annotations

import argparse
import collections
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GTED = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

BEGIN_RE = re.compile(r"\\begin\s*\{([A-Za-z@*]+)\}")
NAME_RE = re.compile(r"\\([A-Za-z@]+)")


def load_classes():
    d = json.load(open(os.path.join(GTED, "nlprep", "data",
                                    "env_classes.json"), encoding="utf-8"))
    out = {}
    for kind, names in d["statement_kinds"].items():
        for n in names:
            out[n] = "statement:" + kind
    for cls, names in d["classes"].items():
        for n in names:
            out.setdefault(n, cls)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="/tmp/curve")
    ap.add_argument("--corpus", default=os.path.join(GTED, "newarticle"))
    ap.add_argument("--limit", type=int, default=600)
    ap.add_argument("--out", default=os.path.join(GTED, "nlprep", "reports",
                                                  "env_growth.png"))
    a = ap.parse_args()
    if not os.path.isdir(a.run):
        raise SystemExit("no run directory: %s (run run_corpus.py first)"
                         % a.run)
    import normalize as N

    rows = {}
    skipped = []
    with open(os.path.join(a.corpus, "manifest.tsv"), encoding="utf-8") as fh:
        next(fh, None)                     # the header is not a paper
        for line in fh:
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 6:
                rows[parts[0]] = parts[5]
            elif line.strip():
                skipped.append(line.strip()[:40])
    papers = sorted(rows)[: a.limit]
    classes = load_classes()

    seen_env, seen_cls, seen_cmd, seen_out = set(), set(), set(), set()
    seen_unknown = set()      # env names the static table cannot classify
    curve = []
    for i, pid in enumerate(papers, 1):
        try:
            src = N.read_source(os.path.join(a.corpus, pid, rows[pid]))
        except Exception as exc:                # noqa: BLE001
            skipped.append("%s: %s" % (pid, exc))
            continue
        if not src.strip():
            skipped.append(pid + ": source is empty")
            continue
        envs = set(BEGIN_RE.findall(src))
        cmds = set(NAME_RE.findall(src))
        seen_env |= envs
        seen_cmd |= cmds
        for e in envs:
            if e in classes:
                seen_cls.add(classes[e])
            else:
                seen_unknown.add(e)
        stats = os.path.join(a.run, pid, "normalize-stats.json")
        if os.path.exists(stats):
            doc = json.load(open(stats, encoding="utf-8"))
            seen_out |= set((doc.get("outside_vocabulary") or {}).keys())
        curve.append((i, len(seen_env), len(seen_cls), len(seen_cmd),
                      len(seen_out), len(seen_unknown)))

    if not curve:
        raise SystemExit("no papers read")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    xs = [c[0] for c in curve]
    print("papers read: %d (of %d selected)" % (len(curve), len(papers)))
    if skipped:
        print("skipped %d entries (not plotted): %s"
              % (len(skipped), ", ".join(skipped[:4])))
    fig, ax = plt.subplots(figsize=(9, 5.2), dpi=160)
    series = [
        ("all command names in the source", [c[3] for c in curve], "#7a7a7a"),
        ("environment names in the source", [c[1] for c in curve], "#1f77b4"),
        ("off-vocabulary names after normalise", [c[4] for c in curve],
         "#d62728"),
        ("functional classes of environments", [c[2] for c in curve],
         "#2ca02c"),
        ("environment names the static table cannot classify",
         [c[5] for c in curve], "#ff7f0e"),
    ]
    for label, ys, colour in series:
        ax.plot(xs, ys, label=label, color=colour, linewidth=1.6)
    ax.set_xlabel("papers processed (arXiv id order)")
    ax.set_ylabel("distinct names / classes, cumulative")
    ax.set_title("Vocabulary growth: the class layer saturates, the name "
                 "layers do not", fontsize=11)
    ax.set_yscale("log")
    ax.grid(alpha=.25)
    ax.legend(frameon=False, fontsize=8, loc="center right")
    ax.set_ylim(1, max(c[3] for c in curve) * 2)
    fig.tight_layout()
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    fig.savefig(a.out)

    marks = [m for m in (100, 200, 400, 600, 800) if m <= len(curve)]
    print("%6s %10s %10s %10s %10s %10s"
          % ("papers", "env names", "classes", "unclassified",
             "commands", "outside"))
    for m in marks:
        c = curve[min(m, len(curve)) - 1]
        print("%6d %10d %10d %10d %10d %10d"
              % (m, c[1], c[2], c[5], c[3], c[4]))
    # new names in the last block of 100 papers: is it flattening?
    for k in (100, 200):
        if len(curve) > k:
            print("new names per %d papers at the end: env %d, cmds %d, "
                  "outside %d"
                  % (k, curve[-1][1] - curve[-1 - k][1],
                     curve[-1][3] - curve[-1 - k][3],
                     curve[-1][4] - curve[-1 - k][4]))
    print("written:", a.out)


if __name__ == "__main__":
    main()
