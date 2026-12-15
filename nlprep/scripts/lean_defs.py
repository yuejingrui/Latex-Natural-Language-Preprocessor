#!/usr/bin/env python3
""" Source-scan fallback for lean_env.py; still used by the explicit --lean-backend source path and tests.Read definition bodies out of the Lean sources.

`lean-statements.json` records each declaration's type, which for a definition is
only its signature: `HasQuadSolution ... : Prop`.  That does not say what the
predicate means, so a judge asked to compare it against "the system has a solution"
can only answer that it was not told.  The bodies are in the sources; this reads
them, tracking the namespace stack so a name matches what Lean reports.

A definition runs from its keyword to the next top-level declaration.  Doing it by
brace balance alone fails on definitions whose body is a tactic block or a
`where` clause, and those are exactly the interesting ones.

    python3 lean_defs.py --lean DIR --out lean-defs.json
"""
import argparse
import json
import os
import re
import sys

KEYWORDS = ("def", "abbrev", "structure", "class", "inductive")
MODIFIERS = ("private", "protected", "noncomputable", "partial", "unsafe",
             "scoped", "local", "nonrec")
STOP = ("theorem", "lemma", "def", "abbrev", "structure", "class", "inductive",
        "instance", "example", "namespace", "end", "section", "variable",
        "universe", "open", "attribute", "notation", "macro", "syntax",
        "@", "set_option", "import", "noncomputable", "private", "protected",
        "omit", "include")


def strip_comments(text):
    """Blank out comments but keep line structure so offsets still line up."""
    out = []
    i, n = 0, len(text)
    depth = 0
    while i < n:
        two = text[i:i + 2]
        if depth == 0 and two == "/-":
            depth = 1
            out.append("  ")
            i += 2
            continue
        if depth and two == "-/":
            depth = 0
            out.append("  ")
            i += 2
            continue
        if depth:
            out.append("\n" if text[i] == "\n" else " ")
            i += 1
            continue
        if two == "--":
            while i < n and text[i] != "\n":
                out.append(" ")
                i += 1
            continue
        out.append(text[i])
        i += 1
    return "".join(out)


def decl_start(line):
    """Does this line begin a top-level declaration?"""
    if not line or line[0].isspace():
        return False
    word = line.split()[0] if line.split() else ""
    return word in STOP or word.startswith("@")


def parse_file(path, rel, kinds=None):
    raw = open(path, encoding="utf-8", errors="replace").read()
    text = strip_comments(raw)
    lines = text.split("\n")
    raw_lines = raw.split("\n")
    ns = []
    out = {}
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if stripped.startswith("namespace "):
            ns.append(stripped.split()[1])
        elif stripped == "end" or stripped.startswith("end "):
            if ns:
                ns.pop()
        elif stripped.startswith("section ") and not stripped.startswith("section-"):
            pass
        else:
            words = stripped.split()
            k = 0
            while k < len(words) and words[k] in MODIFIERS:
                k += 1
            kind = words[k] if k < len(words) else ""
            if kind in (kinds or KEYWORDS) and not line[:1].isspace():
                name = ""
                if k + 1 < len(words):
                    name = words[k + 1].split(":")[0].split("(")[0].strip()
                j = i + 1
                while j < len(lines) and not decl_start(lines[j]):
                    # 文档注释属于下一个声明，不能算进定义体
                    if raw_lines[j].lstrip().startswith(("/--", "/-")):
                        break
                    j += 1
                body = "\n".join(raw_lines[i:j]).rstrip()
                full = ".".join(ns + [name]) if ns else name
                if name:
                    out[full] = {"kind": kind, "file": rel, "line": i + 1,
                                 "body": body}
                i = j
                continue
        i += 1
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--lean", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)

    found = {}
    for root, _, files in os.walk(a.lean):
        if "/.lake/" in root or root.endswith("/.lake"):
            continue
        for f in sorted(files):
            if not f.endswith(".lean"):
                continue
            p = os.path.join(root, f)
            rel = os.path.relpath(p, a.lean)
            got = parse_file(p, rel)
            found.update(got)
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(found, fh, ensure_ascii=False, indent=1)
    kinds = {}
    for v in found.values():
        kinds[v["kind"]] = kinds.get(v["kind"], 0) + 1
    print("定义 %d 条 → %s" % (len(found), a.out))
    print("按种类: %s" % sorted(kinds.items()))
    for name in list(found)[:3]:
        body = found[name]["body"].replace("\n", " ")
        print("   %-24s %s" % (name, body[:90]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
