#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""survey_formats.py -- measure how much format variety a corpus holds

Answers one question with numbers: as you add papers, does the vocabulary keep
growing, or does it stop?  Names grow without bound (every author renames
``theorem``); functions do not.

Reads ``articles/manifest.tsv`` (or a directory), inlines ``\\input`` files,
and writes four tables to ``--out``:

    inventory.tsv    per paper: environments, commands, custom macros, ...
    growth.tsv       the same numbers accumulated paper by paper
    off_lexicon.tsv  math commands the lexicon lacks, with the paper that
                     introduced each one
    growth.md        inventory.tsv + growth.tsv as readable markdown

Usage
-----
    python3 survey_formats.py                       # articles/ -> articles/format_survey
    python3 survey_formats.py --corpus DIR --out DIR
    python3 survey_formats.py --self-test

Only the Python standard library is used.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter, OrderedDict
from typing import Dict, List, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import latex2nl as L          # noqa: E402
import normalize as N         # noqa: E402

DATA = os.path.join(os.path.dirname(HERE), "data")
LEXICON_PATH = os.path.join(DATA, "latex_lexicon.json")
ENV_PATH = os.path.join(DATA, "env_classes.json")

BEGIN_RE = re.compile(r"\\begin\s*\{([A-Za-z@]+\*?)\}")
CMD_RE = re.compile(r"\\([A-Za-z@]+)")
DEF_RES = [
    re.compile(r"\\(?:re)?newcommand\*?\s*\{?\s*\\([A-Za-z@]+)"),
    re.compile(r"\\providecommand\*?\s*\{?\s*\\([A-Za-z@]+)"),
    re.compile(r"\\DeclareMathOperator\*?\s*\{\s*\\([A-Za-z@]+)"),
    re.compile(r"\\(?:g|e|x)?def\s*\\([A-Za-z@]+)"),
    re.compile(r"\\let\s*\\([A-Za-z@]+)"),
    re.compile(r"\\newenvironment\s*\{([A-Za-z@*]+)\}"),
    re.compile(r"\\newtheorem\*?\s*\{\s*([A-Za-z@*]+)\s*\}"),
]
MATH_BODY_RE = re.compile(
    r"\\begin\{(equation|align|gather|multline|flalign|eqnarray|displaymath|"
    r"alignat|split|aligned|gathered|alignedat|multlined|subequations|cases|"
    r"array|matrix|pmatrix|bmatrix|vmatrix|Vmatrix|smallmatrix)\*?\}"
    r".*?\\end\{\1\*?\}", re.S)
LIST_OPT_RE = re.compile(
    r"\\begin\s*\{(enumerate\*?|itemize\*?|description)\}\s*(\[[^\]]*\])?")


# --------------------------------------------------------------------------
# extraction
# --------------------------------------------------------------------------


#: a macro whose body is exactly \begin{X} or \end{X}: a spelling of the
#: environment, not a new one.  A paper that writes 155 displays as \beq..\eeq
#: otherwise contributes none of them, because the regex looks for the literal
#: environment name.
ALIAS_DEF_RES = (
    re.compile(r"\\(?:re)?newcommand\*?\s*\{\\([A-Za-z@]+)\}\s*"
               r"\{\s*(\\begin\{[A-Za-z*]+\})\s*\}"),
    re.compile(r"\\def\\([A-Za-z@]+)\s*\{\s*(\\begin\{[A-Za-z*]+\})"
               r"\s*\}"),
    re.compile(r"\\(?:re)?newcommand\*?\s*\{\\([A-Za-z@]+)\}\s*"
               r"\{\s*(\\end\{[A-Za-z*]+\})\s*\}"),
    re.compile(r"\\def\\([A-Za-z@]+)\s*\{\s*(\\end\{[A-Za-z*]+\})"
               r"\s*\}"),
)


def alias_environments(text: str) -> Dict[str, str]:
    r"""macro name -> the \begin{X}/\end{X} it stands for."""
    out: Dict[str, str] = {}
    for rx in ALIAS_DEF_RES:
        for m in rx.finditer(text):
            out.setdefault(m.group(1), m.group(2))
    return out


def expand_env_aliases(text: str, aliases: Dict[str, str]) -> str:
    for name, body in aliases.items():
        # a callable replacement: "\end{equation}" in a replacement string is
        # read as the escape \e and raises
        text = re.sub(r"\\" + re.escape(name) + r"(?![A-Za-z@])",
                      lambda _m, b=body: b, text)
    return text


def math_bodies(text: str, aliases: Optional[Dict[str, str]] = None) -> str:
    """Everything that was typeset in math mode, concatenated."""
    if aliases:
        text = expand_env_aliases(text, aliases)
    out: List[str] = []
    text = MATH_BODY_RE.sub(lambda m: out.append(m.group(0)) or " ", text)
    parts = re.split(r"(?<!\\)\$\$", text)          # odd chunks: display
    text = "".join(p if i % 2 == 0 else (out.append(p) or " ")
                   for i, p in enumerate(parts))
    parts = re.split(r"(?<!\\)\$", text)            # odd chunks: inline
    text = "".join(p if i % 2 == 0 else (out.append(p) or " ")
                   for i, p in enumerate(parts))
    out.extend(m.group(1) for m in
               re.finditer(r"(?<!\\)\\\[(.*?)(?<!\\)\\\]", text, re.S))
    out.extend(m.group(1) for m in re.finditer(r"\\\((.*?)\\\)", text, re.S))
    return "\n".join(out)


NOT_A_COMMAND = {"begin", "end"}


def survey(text: str, name_map: Dict[str, Tuple[str, str]],
           definitions_from: Optional[str] = None,
           aliases: Optional[Dict[str, str]] = None) -> dict:
    envs = Counter(m.group(1) for m in BEGIN_RE.finditer(text))
    cmds = Counter(m.group(1) for m in CMD_RE.finditer(text)
                   if m.group(1) not in NOT_A_COMMAND)
    custom = set()
    # definitions are read from the untouched text: blanking their spans (so a
    # \begin inside a body is not counted) must not hide the paper's own macros
    src = definitions_from if definitions_from is not None else text
    for rx in DEF_RES:
        custom.update(m.group(1) for m in rx.finditer(src))

    math_cmds = Counter(m.group(1) for m in
                        CMD_RE.finditer(math_bodies(text, aliases))
                        if m.group(1) not in NOT_A_COMMAND)

    display = set()
    if re.search(r"(?<!\\)\\\[", text):
        display.add("\\[...\\]")
    if "$$" in text:
        display.add("$$...$$")
    display |= {e for e in envs
                if name_map.get(e, ("",))[0] in ("display", "inner_display")}

    lists = Counter()
    for m in LIST_OPT_RE.finditer(text):
        lists[m.group(1) + " " + (m.group(2) or "")] += 1

    classes = {name_map.get(e, ("other", ""))[0] for e in envs}
    return dict(envs=envs, cmds=cmds, custom=custom, math_cmds=math_cmds,
                display=display, lists=lists, classes=classes)


# --------------------------------------------------------------------------
# corpus
# --------------------------------------------------------------------------


def all_text(base: str) -> str:
    """Every ``.tex`` / ``.sty`` under one paper's directory, comments stripped."""
    parts = []
    for dp, dn, fns in os.walk(base):
        dn[:] = [d for d in dn if not d.startswith(".")]
        for f in fns:
            if f.endswith((".tex", ".sty")):
                try:
                    with open(os.path.join(dp, f), encoding="utf-8",
                              errors="replace") as fh:
                        parts.append(L.strip_comments(fh.read()))
                except OSError:
                    pass
    return "\n".join(parts)


SKIPPED: List[str] = []


def read_manifest(corpus: str) -> List[Tuple[str, str]]:
    path = os.path.join(corpus, "manifest.tsv")
    rows: List[Tuple[str, str]] = []
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as fh:
            next(fh, None)
            for line in fh:
                parts = line.rstrip("\n").split("\t")
                if len(parts) >= 6:
                    rows.append((parts[0], parts[5]))
                elif line.strip():
                    SKIPPED.append("manifest row too short: %s"
                                   % line.strip()[:40])
        return rows
    for name in sorted(os.listdir(corpus)):       # fall back: *.tex in each dir
        d = os.path.join(corpus, name)
        if not os.path.isdir(d):
            continue
        tex = [f for f in sorted(os.listdir(d)) if f.endswith(".tex")]
        if len(tex) == 1:
            rows.append((name, tex[0]))
        elif tex:
            SKIPPED.append("%s: %d .tex files, cannot pick one"
                           % (name, len(tex)))
        else:
            SKIPPED.append("%s: no .tex file" % name)
    return rows


def main(argv: List[str] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    ap.add_argument("--corpus", default=os.path.join(
        os.path.dirname(os.path.dirname(HERE)), "articles"))
    ap.add_argument("--out", help="output directory (default <corpus>/format_survey)")
    ap.add_argument("--all-files", action="store_true",
                    help="read every .tex/.sty under each paper, no manifest")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()

    corpus = os.path.abspath(args.corpus)
    outdir = os.path.abspath(args.out or os.path.join(corpus, "format_survey"))
    rows = read_manifest(corpus)
    if args.all_files:
        # a survey counts \begin{...} and \command, so it does not need the
        # document structure: read every .tex/.sty under each paper's directory
        rows = [(d, None) for d in sorted(os.listdir(corpus))
                if os.path.isdir(os.path.join(corpus, d))
                and d not in ("format_survey", "prep") and not d.startswith(".")]
    if not rows:
        print("no papers found under " + corpus, file=sys.stderr)
        return 1

    lex = N.build_lexicon()
    if not lex:
        print("warning: data/latex_lexicon.json is missing or empty, so every "
              "math command counts as off-lexicon")
    name_map = N.build_name_map(json.load(open(ENV_PATH, encoding="utf-8")))

    inv: List[OrderedDict] = []
    seen_env, seen_cmd, seen_class = set(), set(), set()
    seen_math, seen_disp, seen_list = set(), set(), set()
    first_seen: Dict[str, int] = {}

    skipped = []
    for i, (pid, root) in enumerate(rows, 1):
        if root is None:
            text = all_text(os.path.join(corpus, pid))
        else:
            tex = os.path.join(corpus, pid, root)
            text = L.strip_comments(N.read_source(tex))
            for sty in N.local_styles(tex, text):  # macros may live in a .sty
                try:
                    with open(sty, encoding="utf-8", errors="replace") as fh:
                        text += "\n" + L.strip_comments(fh.read())
                except OSError:
                    continue
        if not text.strip():
            skipped.append(pid)
            continue
        # a \begin inside a \newcommand body is not an environment of the
        # paper; the normaliser already knows where definitions live
        raw_text = text
        for a, b in reversed(L.definition_spans(text)):
            text = text[:a] + " " * (b - a) + text[b:]
        s = survey(text, name_map, definitions_from=raw_text,
                   aliases=alias_environments(raw_text))
        seen_env |= set(s["envs"])
        seen_cmd |= set(s["cmds"])
        seen_class |= s["classes"]
        seen_math |= set(s["math_cmds"])
        seen_disp |= s["display"]
        seen_list |= set(s["lists"])
        for c in s["math_cmds"]:
            if c not in lex and c not in s["custom"] and c not in first_seen:
                first_seen[c] = i

        inv.append(OrderedDict(
            idx=i, id=pid,
            envs=len(s["envs"]), env_occ=sum(s["envs"].values()),
            classes=len(s["classes"]),
            cmds=len(s["cmds"]), cmd_occ=sum(s["cmds"].values()),
            custom=len(s["custom"]),
            math=len(s["math_cmds"]),
            in_lex=len(set(s["math_cmds"]) & lex),
            off_lex=len(set(s["math_cmds"]) - lex - s["custom"]),
            display=len(s["display"]), lists=len(s["lists"]),
            cum_env=len(seen_env), cum_class=len(seen_class),
            cum_cmd=len(seen_cmd), cum_math=len(seen_math),
            cum_off=len(first_seen), cum_display=len(seen_disp),
            cum_list=len(seen_list),
        ))

    os.makedirs(outdir, exist_ok=True)

    def write_tsv(name: str, cols: List[str]) -> None:
        with open(os.path.join(outdir, name), "w", encoding="utf-8") as fh:
            fh.write("\t".join(cols) + "\n")
            for r in inv:
                fh.write("\t".join(str(r[c]) for c in cols) + "\n")

    write_tsv("inventory.tsv", ["idx", "id", "envs", "env_occ", "classes",
                                "cmds", "cmd_occ", "custom", "math",
                                "in_lex", "off_lex", "display", "lists"])
    write_tsv("growth.tsv", ["idx", "id", "cum_env", "cum_class", "cum_cmd",
                             "cum_math", "cum_off", "cum_display", "cum_list"])

    with open(os.path.join(outdir, "off_lexicon.tsv"), "w",
              encoding="utf-8") as fh:
        fh.write("command\tfirst_seen_paper\n")
        for c, i in sorted(first_seen.items(), key=lambda kv: (kv[1], kv[0])):
            fh.write("%s\t%d\n" % (c, i))

    with open(os.path.join(outdir, "growth.md"), "w", encoding="utf-8") as fh:
        fh.write("# 格式调研：%d 篇的字表增长\n\n" % len(inv))
        fh.write("由 `survey_formats.py` 生成。命令按数学模式内出现计。\n\n")
        fh.write("统计口径：按**源码里的写法**计，定义别名只有在本脚本识别为"
                 "「宏体恰好是 \\begin{X}/\\end{X}」时才展开；其余宏不展开，"
                 "所以把公式写成 `\\beq…\\eeq` 的论文，公式次数可能偏低。"
                 "\n\n")
        fh.write("## 每篇\n\n| # | arXiv | 环境种 | 环境次 | 功能类 | 命令种 | "
                 "命令次 | 自定义宏 | 数学命令 | 在词表 | 词表外 | 公式写法 | 列表写法 |\n")
        fh.write("|--:|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|\n")
        for r in inv:
            fh.write("| {idx} | {id} | {envs} | {env_occ} | {classes} | {cmds} | "
                     "{cmd_occ} | {custom} | {math} | {in_lex} | {off_lex} | "
                     "{display} | {lists} |\n".format(**r))
        fh.write("\n## 累计\n\n| # | 环境名 | 功能类 | 命令名 | 数学命令 | "
                 "词表外 | 公式写法 | 列表写法 |\n|--:|--:|--:|--:|--:|--:|--:|--:|\n")
        for r in inv:
            fh.write("| {idx} | {cum_env} | {cum_class} | {cum_cmd} | {cum_math} | "
                     "{cum_off} | {cum_display} | {cum_list} |\n".format(**r))
        fh.write("\n## 词表外的数学命令\n\n")
        fh.write("| 命令 | 首次出现 |\n|:--|--:|\n")
        for c, i in sorted(first_seen.items(), key=lambda kv: (kv[1], kv[0])):
            fh.write("| `\\%s` | %d |\n" % (c, i))

    print("wrote %s/{inventory,growth}.tsv, off_lexicon.tsv, growth.md"
          % outdir)
    if skipped:
        print("skipped %d unreadable papers: %s"
              % (len(skipped), ", ".join(skipped[:5])))
    if SKIPPED:
        print("skipped %d inputs: %s"
              % (len(SKIPPED), ", ".join(SKIPPED[:5])))
    print("papers=%d  envs=%d  classes=%d  cmds=%d  math=%d  off-lexicon=%d"
          % (len(inv), len(seen_env), len(seen_class), len(seen_cmd),
             len(seen_math), len(first_seen)))
    return 0


# --------------------------------------------------------------------------
# self-test
# --------------------------------------------------------------------------


def self_test() -> int:
    name_map = N.build_name_map(json.load(open(ENV_PATH, encoding="utf-8")))
    text = r"""\begin{theorem}\label{t}
Let $a\le b$ and $\alpha\in\mathbb R$.
\end{theorem}
\begin{enumerate}[(i)]\item one\item two\end{enumerate}
$$ x = y $$
"""
    s = survey(text, name_map)
    checks = [
        ("envs", s["envs"]["theorem"] == 1 and s["envs"]["enumerate"] == 1),
        ("class", s["classes"] == {"statement", "list"}),
        ("math cmds", "leq" not in s["math_cmds"] and "alpha" in s["math_cmds"]),
        ("display spellings", s["display"] == {"$$...$$"}),
        ("list spelling", "enumerate [(i)]" in s["lists"]),
    ]
    bad = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print("  %-18s %s" % (n, "ok" if ok else "FAIL"))
    print("\n%d checks passed" % (len(checks) - len(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
