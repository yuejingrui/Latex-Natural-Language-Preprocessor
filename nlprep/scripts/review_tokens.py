#!/usr/bin/env python3
"""review_tokens.py - write a human-review sheet for the tokenisation.

Reads out/sentences.jsonl (+ out/formulas.json for the flags, and
out/sentences.tok.txt to cross-check) and writes out/review_tokens.md:
statistics, a checklist with empty columns for the reviewer, then every
sentence with its original text and its tokens.

    python3 review_tokens.py out/sentences.jsonl
"""

import argparse
import collections
import json
import os
import re
import sys

PLACEHOLDER = re.compile(r"^(MATH|REF)\d+$")
AFFIX = re.compile(r"^(MATH|REF)\d+-[A-Za-z]+$")
HYPHEN = re.compile(r"^[A-Za-z]+(?:-[A-Za-z]+)+$")
POSSESSIVE = re.compile(r"^'s$")
NUMBER = re.compile(r"^\d+(?:\.\d+)?$")
GLUED = re.compile(r"[^\w']")
TERMINAL = (".", ":", "?", "!")

try:                                    # stay in step with the tokeniser
    from latex2nl import ABBREVIATIONS as _ABBREV
except ImportError:                     # run from somewhere else
    _ABBREV = ("e.g.", "i.e.", "cf.", "et al.", "vs.", "resp.", "s.t.")
_ABBR_FORMS = ({a for a in _ABBREV if " " not in a}
               | {a.split()[-1] for a in _ABBREV if " " in a})
ABBR = re.compile("^(?:%s)$" % "|".join(
    re.escape(a) for a in sorted(_ABBR_FORMS, key=len, reverse=True)))


def classify(tok):
    if PLACEHOLDER.match(tok):
        return "placeholder"
    if AFFIX.match(tok):
        return "affix"
    if POSSESSIVE.match(tok):
        return "possessive"
    if ABBR.match(tok):
        return "abbreviation"
    if HYPHEN.match(tok):
        return "hyphenated"
    if NUMBER.match(tok):
        return "number"
    if len(tok) == 1 and not tok.isalnum():
        return "punct"
    if GLUED.search(tok):
        return "glued"
    return "word"


def load_formulas(path):
    """{formula id: record}"""
    if not os.path.exists(path):
        return {}
    return {f["id"]: f for f in json.load(open(path, encoding="utf-8"))}


def main(argv=None):
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out_dir = os.path.join(root, "out")
    ap = argparse.ArgumentParser()
    ap.add_argument("jsonl", nargs="?",
                    default=os.path.join(out_dir, "sentences.jsonl"),
                    help="out/<paper>/sentences.jsonl")
    ap.add_argument("-o", "--output", default=None,
                    help="default: review_tokens.md beside the jsonl")
    args = ap.parse_args(argv)

    if not os.path.exists(args.jsonl):
        papers = sorted(d for d in os.listdir(out_dir)
                        if os.path.isdir(os.path.join(out_dir, d)))
        ap.error("%s not found.\nEach paper writes its own folder; pass one of:\n"
                 % args.jsonl
                 + "\n".join("  out/%s/sentences.jsonl" % p for p in papers))

    base = os.path.dirname(args.jsonl) or "."
    out_path = args.output or os.path.join(base, "review_tokens.md")
    recs = []
    for n, line in enumerate(open(args.jsonl, encoding="utf-8"), 1):
        if not line.strip():
            continue
        try:
            recs.append(json.loads(line))
        except ValueError:
            ap.error("%s line %d is not JSON" % (args.jsonl, n))
    if not recs:
        ap.error("%s holds no sentences" % args.jsonl)
    tok_path = os.path.join(base, "sentences.tok.txt")
    tok_lines = (open(tok_path, encoding="utf-8").read().splitlines()
                 if os.path.exists(tok_path) else [])
    fpath = os.path.join(base, "formulas.json")
    fdata = load_formulas(fpath)
    if not fdata:
        print("note: %s missing or empty -- no formula flags in the sheet" % fpath)
    fflags = {fid: sorted({h.split(":")[0] for h in rec.get("flags") or []})
              for fid, rec in fdata.items() if rec.get("flags")}
    roles = None
    roles_path = os.path.join(base, "roles.json")
    if os.path.exists(roles_path):
        roles = json.load(open(roles_path, encoding="utf-8"))
    else:
        print("note: %s missing -- the role section is omitted" % roles_path)

    sid_order = {}
    for rec in recs:
        try:
            n = int(rec["sid"].lstrip("s"))
        except ValueError:
            n = 9999
        for fid in rec.get("formulas") or []:
            sid_order.setdefault(fid, n)

    kinds = collections.Counter()
    by_kind = collections.defaultdict(list)
    punct = collections.Counter()
    for rec in recs:
        for tok in rec["tokens"]:
            k = classify(tok)
            kinds[k] += 1
            if len(by_kind[k]) < 400:
                by_kind[k].append((rec["sid"], tok))
            if k == "punct":
                punct[tok] += 1

    total = sum(len(r["tokens"]) for r in recs)
    types = len({t for r in recs for t in r["tokens"]})
    roundtrip_bad = [r["sid"] for r in recs
                     if "".join(r["tokens"]) != re.sub(r"\s+", "", r["text"])]
    endings = collections.Counter(r["tokens"][-1] for r in recs if r["tokens"])
    no_final = [r["sid"] for r in recs
                if not r["tokens"] or r["tokens"][-1] not in TERMINAL]
    tok_mismatch = [r["sid"] for line, r in zip(tok_lines, recs)
                    if line.split() != r["tokens"]]
    longest = max(recs, key=lambda r: len(r["tokens"]))
    inner_dots = [r["sid"] for r in recs
                  if "." in r["tokens"][:-1]]

    sections = collections.OrderedDict()
    for rec in recs:
        sections.setdefault(rec.get("section") or "(front matter)", []).append(rec)

    def sentence_flags(rec):
        heads = set()
        for fid in rec.get("formulas") or []:
            heads.update(fflags.get(fid, []))
        return sorted(heads)

    out = []
    w = out.append

    w("# 分词检查表 — `%s`\n" % (os.path.basename(os.path.abspath(base))))
    w("由 `review_tokens.py` 从 `%s` 生成，请勿手改；"
      "改分词器后重新生成。\n" % args.jsonl)

    w("## 概览\n")
    w("| 项 | 值 |")
    w("|:--|:--|")
    # The splitter now keeps sentences that hold only a formula or only a
    # reference; they are valid units but they have no words to review, so the
    # sheet says how many there are instead of letting them look like prose.
    only = collections.Counter(r.get("content_kind") or "prose" for r in recs)
    w("| 句子 | %d |" % len(recs))
    if any(k != "prose" for k in only):
        w("| 其中非散文句 | 公式句 %d、引用句 %d（`content_kind`，无正文可复核） |"
          % (only.get("formula_only", 0), only.get("reference_only", 0)))
    w("| 词元 | %d |" % total)
    w("| 类型（distinct） | %d |" % types)
    w("| 平均每句词元 | %.1f |" % (total / max(1, len(recs))))
    w("| 最长句 | %s，%d 词元 |" % (longest["sid"], len(longest["tokens"])))
    w("| 往返检查（词元拼回 = 去空白原句） | %s |"
      % ("%d/%d 通过" % (len(recs), len(recs)) if not roundtrip_bad
         else "失败 %d 句：%s" % (len(roundtrip_bad), "、".join(roundtrip_bad[:8]))))
    if not os.path.exists(tok_path):
        tok_verdict = "**未检查**（没有 %s）" % os.path.basename(tok_path)
    elif tok_mismatch:
        tok_verdict = "否：%s" % tok_mismatch[:5]
    else:
        tok_verdict = "是（%d 行）" % min(len(tok_lines), len(recs))
    w("| `sentences.tok.txt` 与 jsonl 逐行一致 | %s |" % tok_verdict)
    w("| 句末标点 | %s |"
      % "、".join("%s %d 句" % (p, n) for p, n in endings.most_common()))
    if roles:
        s = roles.get("summary") or {}
        w("| 公式角色复核 | %d 条中已判 %d，改变 %d |"
          % (s.get("candidates", 0), s.get("answered", 0), s.get("changed", 0)))
    w("")

    w("### 词元分类\n")
    w("| 类别 | 个数 | 说明 |")
    w("|:--|--:|:--|")
    for key, label in (("word", "普通词"), ("punct", "单独标点"),
                       ("number", "数字"), ("placeholder", "公式占位符"),
                       ("affix", "占位符+后缀"), ("possessive", "所有格 `'s`"),
                       ("hyphenated", "连字符复合词"), ("abbreviation", "缩写"),
                       ("glued", "未归类粘连")):
        w("| `%s` | %d | %s |" % (key, kinds.get(key, 0), label))
    w("")
    w("单独标点分布：%s\n"
      % "、".join("`%s` %d" % (p, n) for p, n in punct.most_common()))

    w("## 复核清单\n")
    w("把结论写在最后一列；发现问题就在「结论」里写该词元或句号。\n")
    w("| # | 检查项 | 期望 | 实际 | 结论 |")
    w("|--:|:--|:--|:--|:--|")
    w("| 1 | 每句都有结尾标点 | %d 句 | %s |  |"
      % (len(recs), "；".join("%s %d" % (p, n)
                             for p, n in endings.most_common())))
    affix_whole = sum(1 for r in recs for t in r["tokens"]
                      if re.match(r"^(MATH|REF)\d+[A-Za-z]", t))
    w("| 2 | 占位符+后缀不被拆开 | %d 个整词 | %d 个整词 |  |"
      % (kinds.get("affix", 0), affix_whole))
    poss_ok = sum(1 for r in recs for i, t in enumerate(r["tokens"][:-1])
                  if t.endswith("'") and r["tokens"][i + 1] == "s")
    w("| 3 | 所有格分成 `词` + `'s` | %d 处 | %d 处 |  |"
      % (kinds.get("possessive", 0), poss_ok))
    w("| 4 | 连字符复合词整体保留 | — | %d |  |" % kinds.get("hyphenated", 0))
    w("| 5 | 没有标点粘在字母上 | 0 | %d |  |" % kinds.get("glued", 0))
    w("| 6 | 句中小数点只出现在公式里 | — | %d 句中句中出现 `.` |"
      % len(inner_dots))
    w("")
    if no_final:
        w("> 第 1 项有例外：%s 结尾不是句读符。\n"
          % "、".join("`%s`" % s for s in no_final))
    if inner_dots:
        w("> 第 6 项涉及：%s。多半是行间公式并句造成的，逐句确认即可。\n"
          % "、".join("`%s`" % s for s in inner_dots))
    colon = [r["sid"] for r in recs if r["tokens"] and r["tokens"][-1] == ":"]
    w("以 `:` 结尾、引出下文的句子 %d 句，属正常（%s）。\n"
      % (len(colon), "、".join("`%s`" % s for s in colon) or "无"))

    w("### 建议先看这几句\n")
    w("都是分词器做了判断的地方，看一遍就能确认规则对不对。\n")
    w("| 句子 | 看什么 |")
    w("|:--|:--|")
    picks = []
    for key, why in (("affix", "占位符+后缀"),
                     ("possessive", "所有格拆分"),
                     ("hyphenated", "连字符复合词")):
        for sid, tok in (by_kind.get(key) or [])[:4]:
            picks.append((sid, "`%s`" % tok))
    for rec in recs:
        if "piecewise" in sentence_flags(rec):
            picks.append((rec["sid"], "分段公式所在句"))
        if "mark_dropped" in sentence_flags(rec):
            picks.append((rec["sid"], "行间公式后的标点被丢弃（以后文大小写为准）"))
        if "sentence_end_unclear" in sentence_flags(rec):
            picks.append((rec["sid"], "行间公式后是否断句未定"))
    seen = set()
    for sid, why in picks:
        if sid in seen:
            continue
        seen.add(sid)
        w("| `%s` | %s |" % (sid, why))
    w("")

    w("## 需要注意的句子形态\n")
    w("- `Let MATH10 .` 这类：行间公式紧跟在 `Let` 后面，被并回同一句。"
      "原句本来就是这样断的，属预期。")
    w("- `Consequently , MATH166 .`：同上，公式自身就是那句话的宾语。")
    w("- `Norine 's`：所有格按 CCGbank 的习惯拆成两个词元。")
    w("")

    for key, title in (("affix", "带后缀的占位符"),
                       ("possessive", "所有格"),
                       ("hyphenated", "连字符复合词"),
                       ("abbreviation", "缩写"),
                       ("glued", "未归类粘连（应为空）")):
        items = by_kind.get(key) or []
        if not items:
            continue
        w("### %s\n" % title)
        w("| 词元 | 句中位置 | 结论 |")
        w("|:--|:--|:--|")
        for sid, tok in items:
            w("| `%s` | %s |  |" % (tok, sid))
        w("")

    if roles:
        s = roles.get("summary") or {}
        w("## 公式角色复核\n")
        w("来自 `out/roles.json`（`roles.py`）：%d 条公式、%d 句，已判 %d 条，"
          "改变 %d 条，待判 %d 条。判定依据见最后一列，都写在 "
          "`judgements_roles.json` 里。\n"
          % (s.get("candidates", 0), s.get("sentences", 0),
             s.get("answered", 0), s.get("changed", 0),
             s.get("candidates", 0) - s.get("answered", 0)))
        if s.get("groups_with_conflicting_answers"):
            w("> 同组出现互相矛盾的答案：%s\n"
              % s["groups_with_conflicting_answers"])
        rows = []
        for fid, rec in (roles.get("roles") or {}).items():
            now, final = rec.get("role_now"), rec.get("final")
            changed = bool(final) and final != now
            body = re.sub(r"\s+", " ", (fdata.get(fid) or {}).get("expanded") or "")
            sid = ("s%d" % sid_order[fid] if fid in sid_order else "（无）")
            rows.append((0 if changed else 1, sid_order.get(fid, 9999), fid,
                         sid, now,
                         final or ("?" if rec.get("unsure") else "—"),
                         rec.get("introducer") or "", body[:56],
                         rec.get("note") or "", changed))
        rows.sort()
        w("| 公式 | 句子 | 先验 | 判定 | 引言词 | 内容 | 依据 |  |")
        w("|:--|:--|:--|:--|:--|:--|:--|:--|")
        for (_o, _s, fid, sid, now, final, intro, body, note,
             changed) in rows:
            w("| `%s` | %s | %s | %s | %s | `%s` | %s | %s |"
              % (fid, sid, now, final, intro, body, note,
                 "**changed**" if changed else ""))
        w("")

    w("## 逐句清单\n")
    w("每句给出原句和分词结果。⚠ 后面的标记来自这句所含公式的 `flags`，"
      "说明那句话在哪一步做了自动判断。\n")
    n = 1
    for name, group in sections.items():
        w("### %d. %s\n" % (n, name))
        w("%d 句，%d 词元。\n"
          % (len(group), sum(len(r["tokens"]) for r in group)))
        for rec in group:
            marks = sentence_flags(rec)
            mark = " ⚠ " + "、".join(marks) if marks else ""
            w("**%s** · `%s` · %s · %d 词元%s  "
              % (rec["sid"], rec.get("unit"), rec.get("speech_act"),
                 len(rec["tokens"]), mark))
            w("")
            w("> %s" % rec["text"])
            w("")
            w("```")
            w(" ".join(rec["tokens"]))
            w("```")
            w("")
        n += 1

    text = "\n".join(out).rstrip() + "\n"
    tmp = out_path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(text)
    print("sentences : %d" % len(recs))
    print("tokens    : %d (%d types)" % (total, types))
    os.replace(tmp, out_path)
    print("written   : %s (%d bytes)" % (out_path, len(text.encode("utf-8"))))
    if no_final:
        # the list itself is in the sheet; here a count and a few ids are enough
        print("no final punctuation: %d  (%s%s)"
              % (len(no_final), ", ".join(no_final[:4]),
                 " …" if len(no_final) > 4 else ""))
    if inner_dots:
        print("inner periods: %d  (%s%s)"
              % (len(inner_dots), ", ".join(inner_dots[:4]),
                 " …" if len(inner_dots) > 4 else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
