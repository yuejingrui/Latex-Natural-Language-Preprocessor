#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Aggregate the ledger across papers: what the pipeline let through, by kind.

    python3 scripts/ledger_baseline.py /tmp/base22/* -o nlprep/out/ledger-baseline.md

Reads each run directory's ``issues.json`` (running ``verify_output.py`` first if it
is missing or ``--verify`` is given) and writes one table: kind, gate, papers
touched, total size, and the papers with the most of it.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import subprocess
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
VERIFY = os.path.join(HERE, "verify_output.py")


def counts_of(run: str, verify: bool) -> dict:
    issues = os.path.join(run, "issues.json")
    if verify or not os.path.exists(issues):
        subprocess.run([sys.executable, VERIFY, run], capture_output=True, text=True)
    try:
        doc = json.load(open(issues, encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return doc.get("counts") or {}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("runs", nargs="+", help="run directories or globs")
    ap.add_argument("-o", "--out", default="nlprep/out/ledger-baseline.md")
    ap.add_argument("--verify", action="store_true",
                    help="re-run verify_output instead of trusting issues.json")
    a = ap.parse_args(argv)

    runs = []
    for pat in a.runs:
        runs.extend(sorted(p for p in glob.glob(pat) if os.path.isdir(p)))
    runs = [r for r in runs if os.path.exists(os.path.join(r, "formulas.json"))]
    per_paper = {os.path.basename(r.rstrip("/")): counts_of(r, a.verify) for r in runs}

    kinds: dict = {}
    for paper, counts in per_paper.items():
        for kind, n in counts.items():
            slot = kinds.setdefault(kind, {"papers": set(), "total": 0, "worst": Counter()})
            slot["papers"].add(paper)
            slot["total"] += n
            slot["worst"][paper] += n
    order = sorted(kinds.items(), key=lambda kv: -kv[1]["total"])

    lines = ["# 账本基线（%d 篇）" % len(per_paper), "",
             "由 `scripts/ledger_baseline.py` 生成；每行是一个 kind，"
             "`papers` 是出现的篇数，`total` 是次数之和。", "",
             "| kind | gate | papers | total | 最多的篇 |", "|:--|:--|--:|--:|:--|"]
    reg = {}
    kinds_path = os.path.join(os.path.dirname(HERE), "data", "issue_kinds.json")
    try:
        reg = json.load(open(kinds_path, encoding="utf-8")).get("kinds") or {}
    except (OSError, ValueError):
        pass
    for kind, slot in order:
        gate = (reg.get(kind) or {}).get("gate", "?")
        worst = ", ".join("%s %d" % kv for kv in slot["worst"].most_common(3))
        lines.append("| `%s` | %s | %d | %d | %s |"
                     % (kind, gate, len(slot["papers"]), slot["total"], worst))

    hard = sum(s["total"] for k, s in kinds.items()
               if (reg.get(k) or {}).get("gate") == "hard")
    lines += ["", "## 汇总", "",
              "| 项 | 值 |", "|:--|--:|",
              "| 篇数 | %d |" % len(per_paper),
              "| kind 数 | %d |" % len(kinds),
              "| hard 合计 | %d |" % hard,
              "| 有 hard 的篇数 | %d |"
              % sum(1 for c in per_paper.values()
                    if any((reg.get(k) or {}).get("gate") == "hard" for k in c))]
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    open(a.out, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines[:14]))
    print("\nwritten:", a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
