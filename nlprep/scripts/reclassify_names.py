#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Re-decide the names whose body shows they carry no content.

``tex_oracle.classify_meaning`` gives every macro ``allow``, so a spacing or
layout macro is kept as if it were a symbol: ``\\frenchspacing`` (body
``\\sfcode `.1006...``) ended up as the first sentence of a paper, and 1,484 uses
of such names reached the prose of 201 papers (GAPS.md M2).  The rule below reads
the body the TeX probe already stored, so the table can be fixed without running
TeX again; ``tex_oracle`` applies the same function on future builds.

    python3 reclassify_names.py --dry-run     # what would change
    python3 reclassify_names.py --apply       # rewrite data/tex_names.json

Rules, in order:
  * a body that shows a glyph or a name (``\\mathbb``, ``\\operatorname``,
    ``\\char``, ``\\symbol``, or a back-reference to itself) keeps ``allow``;
  * a body that takes one group and keeps it keeps ``unwrap``;
  * a body that only sets spacing, penalties, fonts or flags carries nothing:
    ``ignore``.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TABLE = os.path.join(os.path.dirname(HERE), "data", "tex_names.json")

#: control words that only set spacing, penalties or a font: no content
LAYOUT_HEADS = {
    "sfcode", "catcode", "penalty", "vskip", "hskip", "kern", "vspace", "hspace",
    "par", "noindent", "indent", "fontsize", "fontseries", "fontshape",
    "fontfamily", "selectfont", "nobreak", "smallbreak", "medbreak", "bigbreak",
    "leavevmode", "protect", "relax", "ignorespaces", "unskip", "toks@", "def",
    "gdef", "edef", "xdef", "let", "aftergroup", "afterassignment", "errhelp",
    "message", "typeout", "everypar", "everymath", "everydisplay", "vfil",
    "hfil", "vfill", "hfill", "quad", "qquad", "endgroup", "begingroup",
    "global", "long", "outer", "expandafter", "noexpand",
}

#: a body that shows something: these must stay visible
CONTENT_HEADS = {
    "mathbb", "mathrm", "mathcal", "mathfrak", "mathsf", "mathtt", "mathit",
    "mathbf", "operatorname", "text", "char", "symbol", "hbox", "vbox",
    "mathop", "mathbin", "mathrel", "mathord", "mathchoice", "above",
}

#: one group that *is* the content: drop the name, keep the group.  Only the
#: commands where the content is the single group: a box that also takes sizes
#: (\resizebox, \raisebox, \parbox) is left alone rather than guessed at.
UNWRAP_HEADS = {"rlap", "llap", "clap", "smash"}

#: commands whose arguments are not text: dropping the name would leave their
#: brackets and dimensions in the sentence
NOT_IGNORED = {"includegraphics", "resizebox", "rotatebox", "scalebox",
               "parbox", "raisebox", "makebox", "framebox", "minipage",
               "rput", "uput", "multirput", "psset", "pspicture", "psarcn",
               "pscircle", "psellipse", "tikz", "xy", "path", "caption",
               "DeclareFontShape", "NewEnviron"}

HEAD_RE = re.compile(r"\\([A-Za-z@]+)")


def _heads(body: str) -> set:
    return {h for h in HEAD_RE.findall(body)}


def classify_body(name: str, body: str):
    """(action, class, why) for a macro body; None when the rule says nothing."""
    b = " ".join(body.split())
    if not b:
        return None
    heads = _heads(b)
    # ``\protect \X`` is the command itself: decide by what \X is
    bare = re.sub(r"^\\protect\s+", "", b).strip()
    if re.fullmatch(r"\\[A-Za-z@]+", bare):
        target = bare[1:]
        if target in UNWRAP_HEADS:
            return ("unwrap", None, "one group that is the content")
        if target in LAYOUT_HEADS:
            return ("ignore", None, "layout command behind \\protect")
    if heads & CONTENT_HEADS:
        return None                     # it shows something: leave as it is
    visible = re.sub(r"\\[A-Za-z@]+", " ", b)
    visible = re.sub(r"\{[^{}]*\}", " ", visible)
    if re.search(r"[A-Za-z]", visible):
        return None                     # words outside braces: not pure layout
    if heads & UNWRAP_HEADS and "#1" in b:
        return ("unwrap", None, "one group that is the content")
    if name in NOT_IGNORED:
        return None
    if (heads - {"protect"}) & LAYOUT_HEADS and "#1" not in b:
        return ("ignore", None, "spacing/penalty/font only")
    return None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--table", default=TABLE)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)

    if a.self_test:
        return self_test()

    doc = json.load(open(a.table, encoding="utf-8"))
    names = doc.get("names") or {}
    changes = []
    for name, rec in names.items():
        if not rec or rec.get("kind") != "macro":
            continue
        got = classify_body(name, rec.get("body") or "")
        if not got:
            continue
        action, cls, why = got
        if rec.get("action") == action:
            continue
        changes.append((name, rec.get("action"), action, why))
    print("macro names in the table:", sum(1 for r in names.values()
                                           if r and r.get("kind") == "macro"))
    print("would change:", len(changes))
    for name, was, now, why in changes[:20]:
        print("  %-18s %-7s -> %-7s %s" % (name, was, now, why))
    if not a.apply:
        print("(dry run; pass --apply to rewrite %s)" % a.table)
        return 0
    for name, _was, now, _why in changes:
        names[name]["action"] = now
        names[name].pop("class", None)
        names[name]["source"] = "reclassified"
    tmp = a.table + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    os.replace(tmp, a.table)
    print("written %s (%d entries changed)" % (a.table, len(changes)))
    return 0


def self_test() -> int:
    failures = []

    def check(label, ok, detail=""):
        print("  %s %s %s" % ("ok  " if ok else "FAIL", label,
                              "" if ok else detail))
        if not ok:
            failures.append(label)

    check("spacing body is ignored",
          classify_body("frenchspacing", "\\sfcode `.1006\\sfcode `\\?1005") ==
          ("ignore", None, "spacing/penalty/font only"))
    check("a glyph body stays",
          classify_body("th", "\\PU-cmd \\th \\PU\\th") is None)
    check("\\protect\\rlap unwraps",
          (classify_body("rlap", "\\protect \\rlap") or ("",))[0] == "unwrap")
    check("\\protect\\smallbreak is ignored",
          (classify_body("smallbreak", "\\protect \\smallbreak") or ("",))[0]
          == "ignore")
    check("a glyph alias stays",
          classify_body("th", "\\PU-cmd \\th \\PU\\th") is None)
    check("a macro with an argument stays",
          classify_body("foo", "\\leavevmode #1") is None)
    check("a body with words stays",
          classify_body("foo", "\\ensuremath{x}") is None)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
