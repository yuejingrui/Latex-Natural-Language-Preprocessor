#!/usr/bin/env python3
"""Collect the paper's definitions, assumptions and conventions, with a scope.

A theorem cannot be judged against its formalisation without knowing what the
words in it mean, and in a paper the meaning is spread across earlier sentences:
a definition three pages up, a convention stated once in the introduction, a
notation introduced by "by abuse of notation".  The judge saw none of that, so it
answered that it had not been told -- honestly, and about a third of the time.

This finds those sentences mechanically and records where each one applies.  It
does not try to decide which symbol means what: papers reuse symbols and switch
between a manifold and its coordinates without saying so, and a regex cannot
settle that.  It only makes sure the material is in front of the judge.

    python3 bindings.py --run DIR --out bindings.jsonl
"""
import argparse
import gzip
import json
import os
import re
import sys

DOC_SCOPE = re.compile(
    r"\b(throughout|in (this|the rest of the) (paper|article|note)|"
    r"from now on|hereafter|for the remainder of)\b", re.I)
SECTION_SCOPE = re.compile(
    r"\b(in this (section|subsection|chapter)|for this section)\b", re.I)

CONVENTION = re.compile(
    r"\b(we (identify|regard|view|treat)\b|identif(y|ies) .* with|"
    r"abuse of notation|same notation|shall not distinguish|"
    r"not distinguish between|in local coordinates|"
    r"we will use the notation|we use the (same )?notation|"
    r"by a slight abuse)\b", re.I)

ASSUMPTION = re.compile(
    r"\b(we (assume|suppose|require)|assume that|suppose that|"
    r"let .{0,60} be such that|it is assumed|under the assumption)\b", re.I)

DEFINITION = re.compile(
    r"\b(we (define|denote|set|write|call)|denote[sd]? by|"
    r"let .{0,40}\b(be|denote)\b|is (called|said to be)|"
    r"we say that|writing|put )\b", re.I)

KINDS = (("convention", CONVENTION), ("assumption", ASSUMPTION),
         ("definition", DEFINITION))


def expand_formulas(text):
    return re.findall(r"\bMATH\d+\b", text or "")


def classify(text):
    """The strongest label the sentence earns, or None.

    Order matters: a sentence that says "by abuse of notation we identify" is a
    convention even though it also reads like a definition, because what it does
    is change how an existing symbol is read.
    """
    for kind, pat in KINDS:
        if pat.search(text or ""):
            return kind
    return None


def scope_of(text, env):
    if DOC_SCOPE.search(text or ""):
        return "document"
    if SECTION_SCOPE.search(text or ""):
        return "section"
    if env in ("theorem", "lemma", "proposition", "corollary", "definition"):
        return "environment"
    return "section"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--run", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)

    path = os.path.join(a.run, "sentences.jsonl.gz")
    rows = [json.loads(l) for l in gzip.open(path, "rt", encoding="utf-8")
            if l.strip()]
    out = []
    for i, r in enumerate(rows):
        text = r.get("text") or ""
        kind = classify(text)
        if not kind:
            continue
        out.append({
            "binding_id": "b%s" % r["sid"],
            "source_id": r["sid"],
            "index": i,
            "section": r.get("section") or "",
            "unit": r.get("unit") or "",
            "env": r.get("env") or "",
            "kind": kind,
            "scope": scope_of(text, r.get("env") or ""),
            "math": expand_formulas(text),
            "text": text,
        })
    with open(a.out, "w", encoding="utf-8") as fh:
        for r in out:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")

    import collections
    print("句子 %d，绑定 %d → %s" % (len(rows), len(out), a.out))
    print("按种类:", collections.Counter(r["kind"] for r in out).most_common())
    print("按作用域:", collections.Counter(r["scope"] for r in out).most_common())
    for r in out[:6]:
        print("   %-6s %-11s %-9s %s" % (r["source_id"], r["kind"], r["scope"],
                                         r["text"][:70]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
