#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build RULES.md from the code, and fail if the two drift apart.

The handling rules live in three places: the name lists in ``normalize.py``, the
environment classes in ``data/env_classes.json``, and a dozen regular
expressions inside ``_drop_bare``.  A hand-written summary of them goes stale the
first time a list changes, so the summary is generated here and ``--check``
compares it with the committed file.

    python3 rules_table.py                     # print the generated section
    python3 rules_table.py --write             # rewrite the marked section
    python3 rules_table.py --check             # exit 1 if RULES.md drifted
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GTED = os.path.dirname(os.path.dirname(HERE))
DATA = os.path.join(GTED, "nlprep", "data")
DOC = os.path.join(GTED, "nlprep", "RULES.md")

BEGIN = "<!-- BEGIN GENERATED -->"
END = "<!-- END GENERATED -->"

#: the regular-expression rules, each with the literal that must still be in
#: normalize.py for the row to be true
REGEX_RULES = [
    (r"\@… (not \@startsection)", r"\\@(?!startsection)[A-Za-z@]*"),
    (r"\SavedStyle* (mathstyle placeholder)", r"\\SavedStyle[A-Za-z]*"),
    (r"\m@th glued to a letter (\m@thV)", r"\\m@th[A-Za-z]*"),
    (r"\ifnum\mathgroup=\X (font test)", "_resolve_mathgroup_tests"),
    (r"\the<counter> (head)",
     r"\\the(?:equation|eqnarray|section|subsection|"),
    (r"\the<counter> (tail)",
     r"remark|example)(?![A-Za-z@])"),
    (r"declared register names", r"for name in self.dimension_names"),
    (r"\big/\Big/\bigg/\Bigg (+l/m/r)", r"\\[bB]igg?[lrm]?"),
    (r"\ae", r"\\ae(?![A-Za-z@])"),
    (r"\oe", r"\\oe(?![A-Za-z@])"),
    (r"\aa", r"\\aa(?![A-Za-z@])"),
    (r"\dots / \ldots / \cdots", r"\\[lc]?dots(?![A-Za-z@])"),
    (r"\vdots", r"\\vdots(?![A-Za-z@])"),
    (r"\ddots", r"\\ddots(?![A-Za-z@])"),
    (r"\nicefrac -> \frac", r"\\nicefrac(?![A-Za-z@])"),
    (r"\mfrac -> \frac", r"\\mfrac(?![A-Za-z@])"),
    (r"\colonequals / \coloneqq", r"\\coloneq(?:q|uals)?(?![A-Za-z@])"),
    (r"\eqqcolon", r"\\eqqcolon(?![A-Za-z@])"),
    (r"\SREF -> section sign", r"\\SREF(?![A-Za-z@])"),
    (r"brace group with a unit is a length",
     r"\{\s*[-+]?\d*\.?\d+\s*(?:pt|em|ex"),
]


def _names(seq) -> str:
    return ", ".join("`\\%s`" % n if not n.startswith("\\") else "`%s`" % n
                     for n in seq)


def collect() -> dict:
    sys.path.insert(0, HERE)
    import normalize as N

    env = json.load(open(N.ENV_PATH, encoding="utf-8"))
    answers = json.load(open(N.ANSWERS_PATH, encoding="utf-8"))
    acts = {}
    for name, rec in (answers.get("names") or {}).items():
        acts.setdefault(rec.get("action") or "?", []).append(name)
    paper_acts = {}
    for pid, recs in (answers.get("papers") or {}).items():
        for name, rec in recs.items():
            paper_acts.setdefault(rec.get("action") or "?", []).append(
                "%s:%s" % (pid, name))
    return {
        "bare_one": list(N.Normalizer.BARE_ONE),
        "bare_drop": list(N.Normalizer.BARE_DROP),
        "unwrap_one": list(N.Normalizer.UNWRAP_ONE),
        "plumbing": list(N.Normalizer.PLUMBING),
        "def_cmds": list(N.Normalizer.DEF_CMDS),
        "title_cmds": list(N.Normalizer.TITLE_CMDS),
        "classes": {k: list(v) for k, v in env["classes"].items()},
        "kinds": {k: list(v) for k, v in env["statement_kinds"].items()},
        "answers": {k: sorted(v) for k, v in acts.items()},
        "paper_answers": {k: sorted(v) for k, v in paper_acts.items()},
    }


def render(d: dict) -> str:
    out = []
    out.append("## 二、命令：各表里都有什么（本节目动生成，不要手改）\n")
    out.append("| 表 | 条数 | 内容 |")
    out.append("|:--|--:|:--|")
    rows = [
        ("`BARE_ONE`（丢名 + 最多 3 组参数）", d["bare_one"]),
        ("`BARE_DROP`（只丢名）", d["bare_drop"]),
        ("`UNWRAP_ONE`（留参数）", d["unwrap_one"]),
        ("`PLUMBING`（`@` 内部名）", d["plumbing"]),
        ("`DEF_CMDS`（读定义后丢）", d["def_cmds"]),
        ("`TITLE_CMDS`（连参数丢）", d["title_cmds"]),
    ]
    for label, names in rows:
        out.append("| %s | %d | %s |" % (label, len(names), _names(names)))
    out.append("")
    out.append("正则类（`_drop_bare` 里，不占表；`--check` 会确认每条正则还在代码里）：\n")
    out.append("| 规则 | 处理 |")
    out.append("|:--|:--|")
    for label, _literal in REGEX_RULES:
        out.append("| `%s` | 见表头动作 |" % label)
    out.append("")
    out.append("## 三、环境：十类（本节目动生成）\n")
    out.append("| 类 | 成员 |")
    out.append("|:--|:--|")
    for cls, names in d["classes"].items():
        out.append("| `%s` | %s |" % (cls, _names(names)))
    out.append("")
    out.append("命题的 kind（`statement_kinds`，共 %d 种）：%s\n"
               % (len(d["kinds"]),
                  "、".join("%s(%d)" % (k, len(v))
                            for k, v in d["kinds"].items())))
    out.append("## 四、答案库（本节目动生成）\n")
    out.append("| 范围 | 动作 | 条数 | 例子 |")
    out.append("|:--|:--|--:|:--|")
    for action, names in sorted(d["answers"].items()):
        out.append("| 全局 | `%s` | %d | %s |"
                   % (action, len(names), ", ".join(names[:8])))
    for action, names in sorted(d["paper_answers"].items()):
        out.append("| 按篇 | `%s` | %d | %s |"
                   % (action, len(names), ", ".join(names[:6])))
    return "\n".join(out)


def splice(text: str, section: str) -> str:
    if BEGIN not in text or END not in text:
        raise SystemExit("RULES.md is missing the generated markers")
    head, rest = text.split(BEGIN, 1)
    _old, tail = rest.split(END, 1)
    if not section.endswith("\n"):
        section += "\n"
    return head + BEGIN + "\n" + section + END + tail


def check(section: str) -> int:
    if not os.path.exists(DOC):
        print("RULES.md is missing")
        return 1
    text = open(DOC, encoding="utf-8").read()
    if BEGIN not in text or END not in text:
        print("RULES.md 缺少生成标记（<!-- BEGIN/END GENERATED -->）")
        return 1
    if text.count(BEGIN) > 1:
        print("RULES.md 里有 %d 组生成标记；--write 只会重写第一组"
              % text.count(BEGIN))
        return 1
    current = text.split(BEGIN, 1)[1].split(END, 1)[0]
    if current.strip() != ("\n" + section).strip():
        print("RULES.md 与代码不一致：运行 --write 重新生成")
        return 1
    # every documented regular expression must still be in the code
    src = open(os.path.join(HERE, "normalize.py"), encoding="utf-8").read()
    missing = [label for label, literal in REGEX_RULES if literal not in src]
    if missing:
        print("这些规则的正则已不在 normalize.py 里：", missing)
        return 1
    tables = section.count("\n|:--")          # one separator row per table
    print("RULES.md 与代码一致（%d 张表，%d 条正则）"
          % (tables, len(REGEX_RULES)))
    return 0



def outside(run: str, limit: int) -> int:
    """Names that survive the rules, grouped by what they would need.

    The table defines "known".  Everything the corpus still shows is therefore
    either a missing row or a queue item, and this prints which -- the loop the
    table exists for.
    """
    import collections
    import glob

    sys.path.insert(0, HERE)
    import normalize as N

    known = set(N.Normalizer().name_to) | set(N.Normalizer.BARE_ONE) \
        | set(N.Normalizer.TITLE_CMDS) \
        | set(N.Normalizer.BARE_DROP) | set(N.Normalizer.UNWRAP_ONE) \
        | set(N.Normalizer.PLUMBING) | set(N.Normalizer.DEF_CMDS)
    answers = json.load(open(N.ANSWERS_PATH, encoding="utf-8"))
    known |= set(answers.get("names") or {})

    uses = collections.Counter()
    papers = collections.defaultdict(set)
    for path in glob.glob(os.path.join(run, "*", "normalize-stats.json")):
        pid = os.path.basename(os.path.dirname(path))
        doc = json.load(open(path, encoding="utf-8"))
        for name, n in (doc.get("outside_vocabulary") or {}).items():
            uses[name] += n
            papers[name].add(pid)

    rows = []
    for name, n in uses.most_common():
        if name in known:
            bucket = "in the table (should not happen)"
        elif "@" in name:
            bucket = "plumbing: add to PLUMBING"
        elif len(papers[name]) == 1:
            bucket = "private to one paper: queue"
        elif name[0].isupper():
            bucket = "looks like a macro: read its definition"
        else:
            bucket = "queue"
        rows.append((name, n, len(papers[name]), bucket))

    groups = collections.Counter(r[3] for r in rows)
    print("papers: %s" % run)
    print("names outside the table: %d | uses: %d" %
          (len(rows), sum(r[1] for r in rows)))
    for bucket, k in groups.most_common():
        print("   %-42s %4d names" % (bucket, k))
    print("\ntop %d:" % limit)
    for name, n, p, bucket in rows[:limit]:
        print("   %-18s %6d uses / %3d papers  %s" % (name, n, p, bucket))
    return 0



def machine(d: dict) -> dict:
    """The same tables as data, for anything downstream that wants to consume them."""
    return {
        "_about": ("how this pipeline handles LaTeX constructs: the name lists, "
                   "the environment classes, the statement kinds and the answer "
                   "files, dumped from the code by rules_table.py --json"),
        "actions": {
            "read_declaration": "the paper declares it; the name is a register "
                                "or an environment, not a word",
            "keep_content": "the shell only says how it is drawn; keep the body",
            "drop": "prints nothing; the name and its arguments go",
            "rewrite": "same meaning, different spelling",
            "environment": "a container, handled by its class",
            "queue": "neither TeX nor the paper defines it; ask a model or a person",
        },
        "name_lists": {
            "BARE_ONE": d["bare_one"],
            "BARE_DROP": d["bare_drop"],
            "UNWRAP_ONE": d["unwrap_one"],
            "PLUMBING": d["plumbing"],
            "DEF_CMDS": d["def_cmds"],
            "TITLE_CMDS": d["title_cmds"],
        },
        "regex_rules": [{"rule": label} for label, _lit in REGEX_RULES],
        "environment_classes": d["classes"],
        "statement_kinds": d["kinds"],
        "answers": {"global": d["answers"], "per_paper": d["paper_answers"]},
        "counts": {
            "name_lists": {k: len(v) for k, v in d.items()
                           if isinstance(v, list)},
            "classes": len(d["classes"]),
            "statement_kinds": len(d["kinds"]),
        },
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--outside", metavar="RUN",
                    help="report names a run still shows outside the table")
    ap.add_argument("--limit", type=int, default=25)
    ap.add_argument("--json", metavar="FILE",
                    help="write the tables as data")
    a = ap.parse_args()
    if a.json:
        doc = machine(collect())
        os.makedirs(os.path.dirname(os.path.abspath(a.json)),
                    exist_ok=True)
        json.dump(doc, open(a.json, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        print("written:", a.json)
        return 0
    if a.outside:
        return outside(a.outside, a.limit)
    section = render(collect())
    if a.check:
        return check(section)
    if a.write:
        text = open(DOC, encoding="utf-8").read()
        open(DOC, "w", encoding="utf-8").write(splice(text, section))
        print("written:", DOC)
        return 0
    print(section)
    return 0


if __name__ == "__main__":
    sys.exit(main())
