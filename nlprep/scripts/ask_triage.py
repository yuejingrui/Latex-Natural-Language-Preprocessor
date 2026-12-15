#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ask a model which writings in one paper will trip the pipeline.

The split/clean rules are right on most inputs and silently wrong on a few
writings.  A rule scan finds the writings we already know; this asks the model
what else is in *this* paper that will break a rule, so the local stage can be
told about it in advance.  The result is advice, not a decision: nothing here
changes the output, it only writes ``data/paper_watch.json``.

    python3 ask_triage.py --papers 0708.2512,1512.07573 --dry-run
    python3 ask_triage.py --papers-file /tmp/papers.txt

The trial this was written for: 20 papers, one call each, then check whether the
model reports the writings the rule scan already found (recall) and whether the
examples it gives actually occur in the source (precision).
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
CORPUS = os.path.join(os.path.dirname(os.path.dirname(HERE)), "newarticle")
sys.path.insert(0, HERE)

SYS_PROMPT = """You predict which LaTeX writings will break a fixed set of rules.

The pipeline turns mathematics papers into a sentence stream and a formula table.
Its known weak points are: old-style font switches ({rm X}, {bf X}), cases/array
containers, capitalised abbreviations (No. 5), enumerated items ((1)), starred
commands (tag*, hspace*), intertext, unpaired display dollars, and a placeholder
glued to a word.

You get the head of a paper and a count of those writings in the whole file.
Point out only what is STILL missing: writings in this paper that will make one of
those rules wrong, or make one of them misfire.  No examples means an empty list.

Reply with one JSON object and nothing else:

{"watch": [{"sign": "short name",
            "why": "which rule breaks and how",
            "example": "the source text, verbatim, at most 120 characters",
            "where": "section or environment, if visible in the sample"}]}
"""

SIGNS = {
    "old_font_group": r"\{\s*\\(?:rm|bf|it|sf|tt)\b",
    "grid_container": r"\\begin\{grid\}",
    "capital_abbrev": r"(?<![A-Za-z])(?:No|Nos|Vol|Vols|Ch|Ref|Refs)\.",
    "enum_item": r"\(\d+\)\s",
    "starred_cmd": r"\\(?:tag|hspace|vspace)\*",
    "intertext": r"\\intertext\b",
    "ref_glued": r"[A-Za-z]{2,}MATH\d+",
    "mathrm_name": r"\\mathrm\{[A-Za-z][A-Za-z0-9]{1,}\}",
}


def rule_scan(text: str) -> dict:
    out = {}
    for name, pattern in SIGNS.items():
        hits = re.findall(pattern, text)
        if hits:
            m = re.search(pattern, text)
            out[name] = {"count": len(hits),
                         "first": (m.group(0) if m else "")[:120]}
    return out


def build_prompt(sample: str, hits: dict) -> str:
    return ("Head of the paper:\n<<<\n%s\n>>>\n\n"
            "Rule scan over the whole file:\n%s\n\n"
            "Reply with the JSON object described, nothing else."
            % (sample[:12000], json.dumps(hits, ensure_ascii=False)))


def parse_watch(reply: str) -> list:
    """The watch list of a reply, tolerating a fenced block or stray text."""
    text = (reply or "").strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if m:
        text = m.group(1).strip()
    doc = None
    try:
        doc = json.loads(text)
    except ValueError:
        i, j = text.find("{"), text.rfind("}")
        if i >= 0 and j > i:
            try:
                doc = json.loads(text[i:j + 1])
            except ValueError:
                doc = None
    if isinstance(doc, dict):
        watch = doc.get("watch")
    else:
        watch = doc
    out = []
    for item in watch or []:
        if not isinstance(item, dict):
            continue
        sign = str(item.get("sign") or "").strip()
        example = str(item.get("example") or "").strip()
        if sign and example:
            out.append({"sign": sign, "why": str(item.get("why") or "")[:300],
                        "example": example[:200],
                        "where": str(item.get("where") or "")[:80]})
    return out


def sample_of(path: str, lines: int = 200) -> str:
    with open(path, encoding="utf-8", errors="replace") as fh:
        head = []
        for _ in range(lines):
            line = fh.readline()
            if not line:
                break
            head.append(line)
    return "".join(head)


def root_tex(paper: str) -> str:
    """The paper's main .tex: the manifest's root_tex, else the largest."""
    manifest = os.path.join(CORPUS, "manifest.tsv")
    if os.path.exists(manifest):
        with open(manifest, encoding="utf-8") as fh:
            next(fh)
            for line in fh:
                parts = line.rstrip("\n").split("\t")
                if parts and parts[0] == paper and len(parts) >= 6:
                    path = os.path.join(CORPUS, paper, parts[5])
                    if os.path.exists(path):
                        return path
    files = sorted(glob.glob(os.path.join(CORPUS, paper, "*.tex")),
                   key=os.path.getsize, reverse=True)
    if not files:
        raise SystemExit("no .tex for %s" % paper)
    return files[0]


def self_test() -> int:
    failures = []

    def check(label, ok, detail=""):
        print("  %s %s" % ("ok  " if ok else "FAIL", label))
        if not ok:
            failures.append("%s %s" % (label, detail))

    print("[1] parsing")
    reply = ('here you go\n{"watch": [{"sign": "old font", "why": "x", '
             '"example": "{\\\\rm WEH}"}]}')
    got = parse_watch(reply)
    check("a fenced or noisy reply is read", len(got) == 1 and
          got[0]["sign"] == "old font", str(got))
    check("an item without an example is dropped",
          parse_watch('{"watch": [{"sign": "s", "why": "w"}]}') == [])
    check("an empty list stays empty", parse_watch('{"watch": []}') == [])

    print("[2] the rule scan finds the known writings")
    text = (r"{\rm WEH} and \begin{grid}{cases}x\end{grid} and No. 5 and (1) "
            r"and \tag*{X} and \intertext{note} and \mathrm{ABC} and WEHMATH3")
    hits = rule_scan(text)
    for name in ("old_font_group", "grid_container", "capital_abbrev",
                 "enum_item", "starred_cmd", "intertext", "ref_glued",
                 "mathrm_name"):
        check("scan sees %s" % name, name in hits, str(sorted(hits)))

    print("\n%d checks passed%s" % (7 + len(failures) - len(failures),
                                    "" if not failures else
                                    ", %d FAILED" % len(failures)))
    return 1 if failures else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--papers", default="",
                    help="comma-separated arXiv ids (default: the 20 of the sample)")
    ap.add_argument("--papers-file", default="",
                    help="one id per line; overrides --papers")
    ap.add_argument("--out", default=os.path.join(DATA, "paper_watch.json"))
    ap.add_argument("--backend", default=os.environ.get("NL_PREP_BACKEND",
                                                        "api-openai"))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()

    if args.papers_file:
        papers = [l.strip() for l in open(args.papers_file, encoding="utf-8")
                  if l.strip()]
    elif args.papers:
        papers = [p.strip() for p in args.papers.split(",") if p.strip()]
    else:
        papers = sorted(os.path.basename(os.path.dirname(p))
                        for p in glob.glob("/tmp/run20e/*/normalized.tex"))

    import pending_names as P
    cfg = P.backend_config(args.backend)
    print("backend %s (%s) model %s, %d paper(s)"
          % (cfg["backend"], cfg["protocol"], cfg["model"], len(papers)))

    record = {}
    if os.path.exists(args.out):
        try:
            record = json.load(open(args.out, encoding="utf-8"))
        except ValueError:
            record = {}

    started = time.strftime("%Y-%m-%dT%H:%M:%S")
    for paper in papers:
        path = root_tex(paper)
        text = open(path, encoding="utf-8", errors="replace").read()
        hits = rule_scan(text)
        prompt = build_prompt(sample_of(path), hits)
        if args.dry_run:
            print("== %s\n%s\n" % (paper, prompt[:600]))
            continue
        try:
            reply = P.call_model(cfg, prompt, timeout=240, system=SYS_PROMPT)
        except Exception as exc:
            print("%-14s failed: %s" % (paper, exc))
            continue
        watch = parse_watch(reply)
        found = sum(1 for w in watch if w["example"] in text)
        known = sum(1 for w in watch
                    if any(w["example"] in (h.get("first") or "")
                           or (h.get("first") or "") in w["example"]
                           for h in hits.values()))
        record[paper] = {"model": cfg["model"], "asked_at": started,
                         "rule_hits": hits, "watch": watch,
                         "examples_found": found,
                         "examples_repeat_a_rule_hit": known}
        print("%-14s rules=%-2d watch=%-2d example-in-source=%-2d repeat=%-2d"
              % (paper, len(hits), len(watch), found, known))

    if not args.dry_run and record:
        tmp = args.out + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(record, fh, ensure_ascii=False, indent=1)
        os.replace(tmp, args.out)
        print("written %s" % args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
