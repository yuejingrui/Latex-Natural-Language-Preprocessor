#!/usr/bin/env python3
"""Print a paper's sentences with their sids, for blind annotation.

    python3 show_sentences.py --paper 0708.2512
    python3 show_sentences.py --paper 0708.2512 --grep "We put MATH675"
    python3 show_sentences.py --run /path/to/run --grep "noetherian"

Reads the compressed split under ~/nlprep-data/symruns by default (sentences.jsonl.gz), or an
uncompressed run with --run.  Annotators use it to copy the sid of the sentence that
provides a needed assumption, convention, notation or definition.
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import sys

DEFAULT_ROOT = os.path.expanduser("~/nlprep-data/symruns")


def load_sentences(path):
    rows = []
    if path.endswith(".gz"):
        fh = gzip.open(path, "rt", encoding="utf-8")
    else:
        fh = open(path, encoding="utf-8")
    with fh:
        for line in fh:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--paper", default=None)
    src.add_argument("--run", default=None)
    ap.add_argument("--root", default=DEFAULT_ROOT)
    ap.add_argument("--grep", default=None, help="case-insensitive substring")
    ap.add_argument("--section", default=None, help="only this section")
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args(argv)
    if a.run:
        base = a.run
    else:
        base = os.path.join(a.root, a.paper)
    path = os.path.join(base, "sentences.jsonl")
    if not os.path.exists(path):
        path += ".gz"
    if not os.path.exists(path):
        print("no sentences at %s" % path, file=sys.stderr)
        return 2
    rows = load_sentences(path)
    needle = (a.grep or "").lower()
    shown = 0
    section = None
    for r in rows:
        text = r.get("text") or ""
        if a.section and a.section.lower() not in (r.get("section") or "").lower():
            continue
        if needle and needle not in text.lower():
            continue
        sec = r.get("section") or ""
        if sec != section:
            section = sec
            print("\n## %s" % (sec or "(no section)"))
        print("%-6s %-12s %-18s %s" % (r.get("sid"), r.get("env") or "",
                                       r.get("unit") or "", text))
        shown += 1
        if a.limit and shown >= a.limit:
            break
    print("\n-- %d sentence(s) shown" % shown)
    return 0


if __name__ == "__main__":
    sys.exit(main())
