#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ask TeX what a command is, instead of guessing.

A name that survives ``normalize.py`` is now one of three things, and only the
third is a question for a model:

* TeX itself knows it -- a primitive, a kernel command, or a command a standard
  package defines.  ``\\meaning`` reports a primitive as itself, a math symbol as
  ``\\mathchar"<class><slot>`` (so the atom class falls out for free), a macro as
  its body, and an undefined name as ``undefined``.  Everything here is decided
  by the installed TeX, not by us.
* A ``.sty`` shipped in the TeX tree defines it but the standard preamble does
  not load that package (``\\widecheck`` lives in ``mathabx.sty``).  The tree
  scan below finds those.
* Nothing in the TeX tree knows it, and the paper does not define it either.
  That is a real question, and it goes to a person or a model.

The result is written to ``data/tex_names.json``; ``normalize.py`` reads it.

    python3 tex_oracle.py --build data/tex_names.json --names names.txt
    python3 tex_oracle.py --explain rtimes hbox Qoppa
    python3 tex_oracle.py --self-test
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import latex2nl as L  # noqa: E402

DATA = os.path.join(os.path.dirname(HERE), "data")
OUT_PATH = os.path.join(DATA, "tex_names.json")

#: math classes as TeX numbers them, in ``\\mathchar"<c>..``
MATH_CLASS = {"0": "letter", "1": "bigop", "2": "binop", "3": "relation",
              "4": "open", "5": "close", "6": "separator", "7": "const"}

#: packages the probe tries to load.  Each is loaded only if the file exists --
#: a missing one must not stop the run (``pstricks.sty`` is absent on this
#: machine, and an unguarded ``\usepackage`` ends it with ``Emergency stop``,
#: after which no ``\typeout`` is reached at all).
PACKAGES = """
amsmath amssymb amsthm amsfonts mathrsfs latexsym stmaryrd bm textcomp xcolor
graphicx hyperref url array longtable booktabs mathtools microtype multirow
upgreek wasysym bbm cases subfig algorithmic etoolbox ifthen xspace environ
verbatim tikz pgfplots xy pstricks soul ulem enumitem calc amscd diagrams
category mathabx
""".split()

PREAMBLE = ("\\documentclass{article}\n\\makeatletter\n" + "".join(
    "\\IfFileExists{%s.sty}{\\usepackage{%s}}{}\n" % (p, p) for p in PACKAGES)
    + "\\makeatother\n\\begin{document}\n")


def _chunks(seq: List[str], size: int) -> Iterable[List[str]]:
    for i in range(0, len(seq), size):
        yield seq[i:i + size]


def probe(names: List[str], timeout: int = 240, _depth: int = 0) -> Dict[str, str]:
    """``\\meaning`` for each name, from one TeX run per chunk.

    Returns name -> first line of the meaning (spaces collapsed).  Names the run
    could not report at all are absent from the result, not guessed -- but they
    are retried in smaller chunks first, because one bad package or one
    over-long line can end a run before the later names are printed.
    """
    out: Dict[str, str] = {}
    missing: List[str] = []
    for chunk in _chunks([n for n in names if n], 250):
        body = ["\\makeatletter\n"]
        for n in chunk:
            # ``^^J`` before and after: TeX wraps a log line at ~79 columns
            # wherever it happens to fall, and a delimiter cut in half makes the
            # name unreadable -- that is how ``\aligned`` and ``\alle`` were
            # silently lost.  Anchored, the delimiters always sit on their own
            # line and only the meaning itself may be wrapped.
            body.append("\\typeout{^^J@@NM@@%s@@>>>>^^J\\meaning\\%s^^J<<<<@@^^J}\n"
                        % (n, n))
        body.append("\\makeatother\n")
        src = PREAMBLE + "".join(body) + "\\end{document}\n"
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "probe.tex")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(src)
            try:
                subprocess.run(["pdflatex", "-interaction=nonstopmode",
                                "probe.tex"], cwd=td, capture_output=True,
                               text=True, timeout=timeout)
            except (OSError, subprocess.TimeoutExpired):
                missing.extend(chunk)
                continue
            log_path = os.path.join(td, "probe.log")
            if not os.path.exists(log_path):
                missing.extend(chunk)
                continue
            with open(log_path, encoding="utf-8", errors="replace") as fh:
                log = fh.read()
        for m in re.finditer(r"@@NM@@(.*?)@@>>>>(.*?)<<<<@@", log, re.S):
            # a 79-column wrap can land inside a name: "\hype\n r@link".
            # Joining with a space invented a control word that never existed.
            body = re.sub(r"(\\)[ \t]*\n[ \t]*", r"\1", m.group(2))
            body = re.sub(r"[ \t]*\n[ \t]*", " ", body)
            out[m.group(1)] = " ".join(body.split())
        for n in chunk:
            if n not in out:
                missing.append(n)
    if missing and _depth < 8:
        # One name can end a run (a primitive that starts reading a name, a
        # macro whose body upsets \typeout).  Splitting down to a single name
        # costs nothing -- names that are merely undefined are reported as
        # `undefined`, so `missing` only holds the casualties of such a run --
        # and it keeps a whole chunk from being written off.  The first build
        # stopped at depth 3 and silently lost 98 primitives (\cr, \begingroup,
        # \def ...) that resolve perfectly well on their own.
        half = max(1, len(missing) // 2)
        for part in (missing[:half], missing[half:]):
            if part:
                out.update(probe(part, timeout, _depth + 1))
    return out


def classify_meaning(meaning: str, name: str) -> Optional[Dict[str, str]]:
    """Turn one ``\\meaning`` string into ``{kind, class, action}``.

    ``action`` is what the normaliser should do with the name:

    ``allow``  a math atom whose class TeX states -- keep it, and record the class
    ``font``   a font switch (``\\mathbb``, ``\\mathtt``): it styles its argument
    ``unwrap`` takes one argument that is content, its own name is decoration
    ``ignore`` carries nothing: a space, a rule, a line break
    ``macro``  a macro with a body we could inline (handled by the caller)
    """
    m = meaning.strip()
    if not m or m.startswith("undefined"):
        return None
    if m == "\\" + name:                       # a primitive: \hbox, \cr, \raise
        action = "unwrap" if name in PRIMITIVE_ARG else "ignore"
        return {"kind": "primitive", "class": "", "action": action}
    mc = re.match(r'\\mathchar"([0-9A-Fa-f])', m)
    if mc:
        cls = MATH_CLASS.get(mc.group(1).upper(), "const")
        return {"kind": "mathchar", "class": cls, "action": "allow"}
    # TeX prints a parameterised body as "macro:#1#2->..." and may put
    # \long/\protected in front: "\protected\long macro:#1->".  Matching only
    # "macro:->" sent 137 such names to other/ignore.
    if re.match(r"(\\[A-Za-z]+\\s*)*(\\long\\s+)?macro:#\d", m):
        body = m.split("->", 1)[-1].strip()
        if FONT_BODY.match(body):
            return {"kind": "font", "class": "font", "action": "font"}
        cls = "text" if not _runs_in_math(body) else "const"
        return {"kind": "macro", "class": cls, "action": "allow", "body": body}
    if m.startswith("\\long macro:->") or m.startswith("macro:->"):
        body = m.split("->", 1)[1].strip()
        if FONT_BODY.match(body):
            return {"kind": "font", "class": "font", "action": "font"}
        if not body:
            return {"kind": "macro", "class": "", "action": "ignore"}
        # TeX knows it, so the name is not a question -- but its body is TeX
        # machinery (``\@ifnextchar``, ``\protect``, ``##1``) and inlining it
        # would hand private tokens to the cleanup passes.  Keep the name and
        # record what it is; a body is only inlined when an answer says so.
        cls = "text" if not _runs_in_math(body) else "const"
        return {"kind": "macro", "class": cls, "action": "allow", "body": body}
    if m.startswith("\\protected macro:->") or "macro:->" in m:
        body = m.split("->", 1)[-1].strip()
        return {"kind": "macro", "class": "text", "action": "allow",
                "body": body}
    return {"kind": "other", "class": "", "action": "ignore"}


#: a body that only selects a font or switches spacing, never runs text
MATHY = re.compile(r"\\math(?:char|accent|choice|op|bin|rel|ord|open|close|"
                   r"punct|inner|alphabet|group|radical|surd|ord)\b")


def _runs_in_math(body: str) -> bool:
    return bool(MATHY.search(body))


#: primitives that take a group we want to keep (``\hbox{..}``, ``\raise``)
PRIMITIVE_ARG = frozenset("""
hbox vbox vtop vcenter raise lower moveleft moveright unhbox unvbox unvtop
unhcopy unvcopy vrule hrule insert mark special pdfliteral
""".split())

#: a macro whose whole body is a font selection styles its argument
FONT_BODY = re.compile(r"^\\protect\s*\\(?:mathbf|mathrm|mathit|mathsf|mathtt|"
                       r"mathcal|mathbb|mathfrak|mathscr|mathnormal|boldsymbol|"
                       r"bm|EuScript|Bbb)\b\s*\{?\s*$|"
                       r"^\{?\\protect\s*\\(?:mathbf|mathrm|mathit|mathsf|"
                       r"mathtt|mathcal|mathbb|mathfrak|mathscr)\b")

TREE_DIRS_DEFAULT = ("/usr/share/texlive/texmf-dist/tex",)

TREE_DEF_FORMS = (
    ("mathsym", re.compile(r"\\DeclareMathSymbol\s*\{?\s*\\([A-Za-z@]+)\s*\}?"
                           r"\s*\{\s*\\(mathord|mathop|mathbin|mathrel|"
                           r"mathopen|mathclose|mathpunct|mathinner)\s*\}")),
    ("operator", re.compile(r"\\DeclareMathOperator\*?\s*\{?\s*\\([A-Za-z@]+)")),
    ("font", re.compile(r"\\Declare(?:MathAlphabet|SymbolFontAlphabet)"
                        r"\s*\{?\s*\\([A-Za-z@]+)")),
    ("paired", re.compile(r"\\DeclarePairedDelimiter\s*\{?\s*\\([A-Za-z@]+)")),
)

MATH_CLASS_CMD = {"mathord": "letter", "mathop": "bigop", "mathbin": "binop",
                  "mathrel": "relation", "mathopen": "open",
                  "mathclose": "close", "mathpunct": "separator",
                  "mathinner": "const"}


def scan_tree(dirs: Sequence[str] = TREE_DIRS_DEFAULT) -> Dict[str, Dict[str, str]]:
    """Definitions found in the installed ``.sty``/``.cls``/``.ltx``/``.def``.

    Only forms whose *class* can be read off mechanically are recorded; a
    package's internal ``\\def`` bodies are of no use to the normaliser.
    """
    found: Dict[str, Dict[str, str]] = {}
    for root in dirs:
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames.sort()
            for fn in sorted(filenames):
                if not fn.endswith((".sty", ".cls", ".ltx", ".def", ".fd")):
                    continue
                path = os.path.join(dirpath, fn)
                try:
                    if os.path.getsize(path) > 4_000_000:
                        continue
                    with open(path, encoding="utf-8", errors="replace") as fh:
                        text = fh.read()
                except OSError:
                    continue
                spans = L.definition_spans(text)
                for kind, pat in TREE_DEF_FORMS:
                    for m in pat.finditer(text):
                        if L.inside_definition(spans, m.start()):
                            continue
                        name = m.group(1)
                        if name in found:
                            continue
                        rec = {"kind": kind, "source": os.path.basename(path)}
                        if kind == "mathsym":
                            rec["class"] = MATH_CLASS_CMD.get(m.group(2), "const")
                            rec["action"] = "allow"
                        elif kind == "operator":
                            rec["class"] = "named_operator"
                            rec["action"] = "allow"
                        elif kind == "font":
                            rec["class"] = "font"
                            rec["action"] = "font"
                        else:
                            rec["class"] = "fence"
                            rec["action"] = "allow"
                        found[name] = rec
    return found


def build(names: List[str], tree: bool = True,
          keep_path: str = "") -> dict:
    """Probe with TeX, then look in the tree, for every name.

    ``keep_path`` is merged in: a rebuild must not forget a decision just
    because the name no longer shows up in the text (a name the table already
    removes cannot be collected from the output, so it would otherwise drop out
    of the list and out of the table with it).
    """
    old: Dict[str, dict] = {}
    old_unresolved: List[str] = []
    if keep_path:
        try:
            with open(keep_path, encoding="utf-8") as fh:
                doc_old = json.load(fh)
            old = doc_old.get("names") or {}
            # a name the table could not resolve last time is still a name the
            # table is missing: a rebuild that does not probe it must not drop it
            old_unresolved = list(doc_old.get("unresolved") or [])
            old_unresolved += list(doc_old.get("undefined") or [])
            old_unresolved += list(doc_old.get("no_answer") or [])
        except (OSError, ValueError):
            old = {}
    seen = probe(names)
    recs: Dict[str, dict] = {}
    for name in names:
        meaning = seen.get(name)
        if meaning is None:
            continue                                  # the run did not report it
        rec = classify_meaning(meaning, name)
        if rec is not None:
            rec["source"] = "meaning"
            recs[name] = rec
    missing = [n for n in names if n not in recs]
    if tree and missing:
        index = scan_tree()
        for name in missing:
            if name in index:
                rec = dict(index[name])
                rec["source"] = "tree:" + rec.pop("source", "?")
                recs[name] = rec
    for name, rec in old.items():
        recs.setdefault(name, rec)
    # two kinds of "not in the table": TeX answered and said undefined, or TeX
    # never answered at all (timeout, no log line, a dead preamble).  Only the
    # second means the run is incomplete.
    undefined = sorted(n for n in names if n in seen and n not in recs)
    no_answer = sorted(n for n in names if n not in seen)
    leftover = sorted({n for n in old_unresolved if n not in names})
    return {
        "_about": "What the installed TeX says each command is.  Generated by "
                  "tex_oracle.py; regenerate rather than edit by hand.",
        "probe_preamble": PREAMBLE.strip().splitlines()[1:],
        "names": {k: recs[k] for k in sorted(recs)},
        "undefined": sorted(set(undefined) | set(leftover)),
        "no_answer": no_answer,
        "unresolved": sorted(set(undefined) | set(no_answer) | set(leftover)),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", metavar="OUT")
    ap.add_argument("--names", metavar="FILE", help="one name per line")
    ap.add_argument("--explain", nargs="*", metavar="NAME")
    ap.add_argument("--no-tree", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)

    if a.self_test:
        return self_test()
    if a.explain:
        recs = build(a.explain, tree=not a.no_tree)
        for name, rec in recs["names"].items():
            print("\\%-14s %-10s %-14s %-8s %s" % (
                name, rec.get("kind"), rec.get("class"), rec.get("action"),
                rec.get("body", "")[:60]))
        for name in recs["unresolved"]:
            print("\\%-14s no definition in TeX or in the tree" % name)
        return 0
    if a.build:
        # Canary: one name that must resolve, with retries off and a short
        # timeout, so a missing or hung engine stops the run before it writes a
        # table in which every name is "unresolved".
        canary = probe(["relax"], timeout=30, _depth=8)
        if "relax" not in canary:
            print("no usable TeX engine: probing \\relax returned nothing")
            print("  install one, or point PATH at it; the table was not "
                  "written")
            return 2
        # the cache is also the input: a file that does not parse is a broken
        # table, not an empty one, and rewriting it would lose what it held
        if os.path.exists(a.build):
            try:
                with open(a.build, encoding="utf-8") as fh:
                    json.load(fh)
            except ValueError as exc:
                print("refusing: %s is not valid JSON (%s)" % (a.build, exc))
                print("  repair it, or move it aside, before rebuilding")
                return 2
        if not a.names:
            print("--build needs --names FILE")
            return 2
        with open(a.names, encoding="utf-8") as fh:
            names = sorted({l.strip().lstrip("\\") for l in fh if l.strip()})
        recs = build(names, tree=not a.no_tree, keep_path=a.build)
        tmp = a.build + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(recs, fh, ensure_ascii=False, indent=1)
        os.replace(tmp, a.build)
        known = len(recs["names"])
        print("names=%d known=%d undefined=%d no_answer=%d -> %s" % (
            len(names), known, len(recs["undefined"]), len(recs["no_answer"]),
            a.build))
        if recs["no_answer"]:
            print("  %d names were never answered by TeX; the table is "
                  "incomplete" % len(recs["no_answer"]))
            return 1
        return 0
    ap.print_help()
    return 2


def self_test() -> int:
    cases = [
        ("hbox", "\\hbox", {"kind": "primitive", "action": "unwrap"}),
        ("cr", "\\cr", {"kind": "primitive", "action": "ignore"}),
        ("rtimes", '\\mathchar"256F', {"kind": "mathchar", "class": "binop"}),
        ("gtrsim", '\\mathchar"3426', {"kind": "mathchar", "class": "relation"}),
        ("Bbbk", '\\mathchar"57C', {"kind": "mathchar", "class": "close"}),
        ("Qoppa", "undefined", None),
        ("S", "macro:->\\protect \\S",
         {"kind": "macro", "action": "allow", "class": "text"}),
        ("primfrac", "macro:->\\primfrac {over}",
         {"kind": "macro", "action": "allow"}),
    ]
    bad = 0
    for name, meaning, want in cases:
        got = classify_meaning(meaning, name)
        if want is None:
            ok = got is None
        else:
            ok = got is not None and all(got.get(k) == v for k, v in want.items())
        if not ok:
            bad += 1
            print("FAIL %-8s %r -> %r, wanted %r" % (name, meaning, got, want))
    # the tree scanner must see a symbol class, and must ignore a definition
    # that only exists inside another macro's body
    sample = ('\\DeclareMathSymbol{\\zzsym}{\\mathrel}{AMSb}{"6F}\n'
              '\\def\\wrapper{\\def\\zzinner{\\mathbin}}\n')
    with tempfile.TemporaryDirectory() as td:
        with open(os.path.join(td, "t.sty"), "w") as fh:
            fh.write(sample)
        index = scan_tree([td])
    if index.get("zzsym", {}).get("class") != "relation":
        bad += 1
        print("FAIL tree did not classify zzsym: %r" % (index.get("zzsym"),))
    if "zzinner" in index:
        bad += 1
        print("FAIL tree read a definition nested in another macro")
    if bad:
        print("%d checks FAILED" % bad)
        return 1
    print("%d checks passed" % (len(cases) + 2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
