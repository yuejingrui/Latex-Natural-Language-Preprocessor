#!/usr/bin/env python3
""" Source-scan fallback for lean_env.py; the formal pipeline defaults to the compiled environment.Extract Lean declarations with their type signatures, for one paper.

Output shape matches out/prose-roles/lean-statements.json:
    [{"name", "kind", "file", "line", "statement"}, ...]

The statement is everything between the declaration's name and its `:=` / `where`
/ `by`; bodies are read separately by lean_defs.py, which this reuses for the
source scanning.
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lean_defs  # noqa: E402

CUT = re.compile(r"\n?(\s*:=|\s*where\b|\s*by\b)", re.S)


def strip_ns(full):
    """Drop the module namespace (Papers.arxiv_XXXX_YYYY.)."""
    m = re.match(r"(?:Papers\.)?arxiv_\d+_\d+\.", full)
    return full[m.end():] if m else full


def statement_of(body):
    text = " ".join(body.split())
    m = re.search(r"\s(?::=|\bwhere\b|\bby\b)\s", text)
    if m:
        text = text[:m.start()]
    return text.strip()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--lean", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)

    found = {}
    for root, _, files in os.walk(a.lean):
        if "/.lake/" in root or root.endswith("/.lake"):
            continue
        for f in sorted(files):
            if f.endswith(".lean"):
                p = os.path.join(root, f)
                found.update(lean_defs.parse_file(
                    p, os.path.relpath(p, a.lean),
                    kinds=("theorem", "lemma", "def", "abbrev", "structure",
                           "class", "inductive", "instance")))

    out = []
    for full, d in sorted(found.items()):
        out.append({
            "name": strip_ns(full),
            "kind": d["kind"],
            "file": os.path.basename(d["file"]),
            "line": d["line"],
            "statement": statement_of(d["body"]),
        })
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print("声明 %d → %s" % (len(out), a.out))
    import collections
    print(collections.Counter(x["kind"] for x in out).most_common())
    for x in out[:3]:
        print("   %-28s %s" % (x["name"][:28], x["statement"][:80]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
