#!/usr/bin/env python3
""" Source-scan fallback for lean_env.py; it is not the default dependency extractor.Declaration-to-declaration references, for any paper's Lean sources.

The old version printed the dependency list of 2106's main theorems and had the
paper's number baked in.  This one writes the edges as data so a later stage can
use them: the same names lean_statements.py records, with the declaration bodies
searched for references to one another.

It is a text scan, not the elaborator's view: a name in a comment or a string is
already stripped by lean_defs, but namespaces, aliases and `open` are not
resolved, so an edge here is a candidate reference, not a proof of use.

    python3 lean_deps.py --lean DIR --out lean-deps.json
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lean_defs  # noqa: E402


def edges(lean_dir):
    found = {}
    for root, _, files in os.walk(lean_dir):
        if "/.lake/" in root or root.endswith("/.lake"):
            continue
        for f in sorted(files):
            if f.endswith(".lean"):
                p = os.path.join(root, f)
                found.update(lean_defs.parse_file(p, os.path.relpath(p, lean_dir),
                                                  kinds=("theorem", "lemma", "def",
                                                         "abbrev", "structure",
                                                         "class", "inductive",
                                                         "instance")))
    short = {}
    for full in found:
        short.setdefault(full.rsplit(".", 1)[-1], []).append(full)
    out = []
    for full, d in found.items():
        body = d["body"]
        for name, fulls in short.items():
            if name == full.rsplit(".", 1)[-1]:
                continue
            if len(name) < 4:
                continue
            if re.search(r"\b%s\b" % re.escape(name), body):
                for target in fulls:
                    out.append({"from": full, "to": target, "name": name,
                                "file": os.path.basename(d["file"]),
                                "line": d["line"]})
    return out, found


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--lean", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    out, found = edges(a.lean)
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump({"nodes": len(found), "edges": out}, fh,
                  ensure_ascii=False, indent=1)
    print("声明 %d，引用边 %d → %s" % (len(found), len(out), a.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
