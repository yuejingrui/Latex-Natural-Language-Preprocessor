#!/usr/bin/env python3
"""First pass, at group granularity: ask each sentence which groups it states.

Section 9 puts clustering before matching. A group is a set of declarations that
state the same result in slightly different forms -- the three variants of th1.3,
the left/right pair of a lemma -- so a sentence should be matched to a group, not
to whichever member happened to be nearest. Matching members one by one inflates
the candidate count and lets one sentence claim two near-duplicates of one result.

Groups come from pair_align.group_declarations, the same clustering the second pass
uses, so both passes speak the same units.

    python3 audit_groups.py --run DIR --decls lean-statements.json \\
        --audit audit-a1.jsonl --tag grp1
"""
import argparse
import collections
import gzip
import json
import os
import re
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pending_names  # noqa: E402
import pair_align  # noqa: E402

SYSTEM = """You are given a paper's formalization, organised into GROUPS. A group holds
declarations that state the same result in slightly different forms (one restricted
to a special case, one with an extra hypothesis). You are also given sentences from
the paper's body text.

For each sentence, list every GROUP that the sentence states.

Rules:
1. "states" means the group asserts what the sentence asserts. A group that merely
   supplies a fact used here, or a related result, does not count.
2. List every group that fits, not the closest one. An empty list is a normal
   answer -- most sentences state nothing that any group asserts.
3. Use only group ids from the list, exactly as written (g0, g17, ...). Never
   invent an id.
4. One entry per sentence, same ids, same order.

Answer as JSON: {"items": [{"sid": "...", "groups": ["g0"], "why": ""}]}"""


def load_gz_jsonl(path):
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        return [json.loads(l) for l in fh if l.strip()]


def expand(text, fmap):
    def sub(m):
        f = fmap.get(m.group(0))
        if not f:
            return m.group(0)
        if m.group(0).startswith("REF"):
            tgt = f.get("ref_target") or f.get("label")
            return "[%s]" % (tgt or f.get("raw") or m.group(0))
        return "$%s$" % (f.get("expanded") or f.get("raw") or m.group(0))
    return re.sub(r"\b(?:MATH|REF)\d+\b", sub, text or "")


def ask(cfg, user, timeout=900, attempts=3, max_tokens=3000):
    url = cfg["base"].rstrip("/") + "/chat/completions"
    payload = {"model": cfg["model"], "temperature": 0, "max_tokens": max_tokens,
               "messages": [{"role": "system", "content": SYSTEM},
                            {"role": "user", "content": user}]}
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer " + cfg["key"]})
    out = None
    for i in range(attempts):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                out = json.loads(r.read().decode())
            break
        except Exception as exc:  # noqa: BLE001
            print("   失败 %s，重试 %d/%d"
                  % (type(exc).__name__, i + 1, attempts), flush=True)
    if out is None:
        return []
    text = (out.get("choices") or [{}])[0].get("message", {}).get("content", "")
    for cand in (text, (re.search(r"\{.*\}", text, re.S) or
                        type("x", (), {"group": lambda *_: ""})()).group(0)):
        try:
            return json.loads(cand).get("items") or []
        except Exception:  # noqa: BLE001
            continue
    return []


def group_listing(groups):
    """One line per group: id, then its members."""
    lines = []
    for g in groups:
        lines.append("%s: %s" % (g["group"], " | ".join(g["members"])))
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--decls", required=True, help="lean-statements.json")
    ap.add_argument("--audit", required=True, help="sentences + their old verdicts")
    ap.add_argument("--out", default="out/prose-roles")
    ap.add_argument("--tag", required=True)
    ap.add_argument("--batch", type=int, default=10)
    ap.add_argument("--threshold", type=float, default=0.6)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--items", default=None,
                    help="论文条目 jsonl（sid/text），补上定理环境的出处")
    ap.add_argument("--slice", default="",
                    help="i/N，把组表切成 N 块只喂第 i 块（0 起）")
    a = ap.parse_args()

    decls = json.load(open(a.decls, encoding="utf-8"))
    groups = pair_align.group_declarations(decls, a.threshold)
    ids = {g["group"] for g in groups}
    member_of = {m: g["group"] for g in groups for m in g["members"]}
    print("声明 %d → 组 %d（多成员组 %d）"
          % (len(decls), len(groups),
             sum(1 for g in groups if len(g["members"]) > 1)))

    rows = [json.loads(l) for l in open(a.audit, encoding="utf-8") if l.strip()]
    cand = list(rows)
    if a.limit:
        cand = cand[:a.limit]
    if a.items and os.path.exists(a.items):
        extra = []
        for l in open(a.items, encoding="utf-8"):
            if l.strip():
                extra.append(json.loads(l))
        cand = extra + cand
        print("附加论文条目 %d（定理环境，不在正文句里）" % len(extra))
    print("候选 %d（不预设 verdict，宽扫）" % len(cand))

    fmap = {f["id"]: f for f in json.load(gzip.open(
        os.path.join(a.run, "formulas.json.gz"), "rt", encoding="utf-8"))
        if f.get("id")}
    sents = {s["sid"]: s for s in load_gz_jsonl(
        os.path.join(a.run, "sentences.jsonl.gz"))}

    if a.slice:
        i, n = (int(x) for x in a.slice.split("/"))
        groups = groups[i::n]
        print("切片 %d/%d：只喂 %d 个组" % (i, n, len(groups)))

    cfg = pending_names.backend_config()
    os.makedirs(a.out, exist_ok=True)
    suffix = "" if not a.slice else "-s" + a.slice.replace("/", "of")
    path = os.path.join(a.out, "groups-%s%s.jsonl" % (a.tag, suffix))
    done = set()
    if os.path.exists(path):
        done = {json.loads(l)["sid"] for l in open(path, encoding="utf-8")
                if l.strip()}
    todo = [r for r in cand if r["sid"] not in done]
    print("待问 %d 条，按每批 %d 条约 %d 次调用"
          % (len(todo), a.batch, (len(todo) + a.batch - 1) // a.batch))

    listing = group_listing(groups)
    with open(path, "a", encoding="utf-8") as sink:
        for i in range(0, len(todo), a.batch):
            part = todo[i:i + a.batch]
            body = "\n".join(
                "%s | %s" % (r["sid"],
                             expand(r.get("text")
                                    or sents.get(r["sid"], {}).get("text"), fmap))
                for r in part)
            items = ask(cfg, "Groups:\n%s\n\nSentences as '<sid> | text>':\n%s"
                        % (listing, body))
            got = {str(it.get("sid")): it for it in items}
            n = 0
            for r in part:
                it = got.get(r["sid"]) or {}
                gs = [g for g in (it.get("groups") or [])
                      if isinstance(g, str) and g in ids]
                sink.write(json.dumps({
                    "sid": r["sid"], "groups": gs,
                    "decls": sorted({m for g in gs
                                     for m in next(x["members"] for x in groups
                                                   if x["group"] == g)}),
                    "why": it.get("why") or "",
                    "text": r.get("text")
                            or sents.get(r["sid"], {}).get("text")},
                    ensure_ascii=False) + "\n")
                n += len(gs)
            sink.flush()
            try:
                os.fsync(sink.fileno())
            except OSError:
                pass
            print("   批次 %d–%d：%d 个组匹配" % (i + 1, i + len(part), n),
                  flush=True)
            time.sleep(1)

    out = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    hit_groups = set()
    for r in out:
        hit_groups |= set(r["groups"])
    silent = [r for r in out if not r["groups"]]
    print()
    print("=== 汇总")
    print("   语句 %d：配上组 %d，一条都没配上 %d"
          % (len(out), len(out) - len(silent), len(silent)))
    print("   被接住的组 %d / %d = %.0f%%%s"
          % (len(hit_groups), len(groups),
             100 * len(hit_groups) / max(1, len(groups)),
             "（本切片）" if a.slice else ""))
    c = collections.Counter(len(r["groups"]) for r in out)
    print("   每句匹配组数分布 %s" % sorted(c.items()))

    old_v = {r["sid"]: r.get("verdict") for r in rows}
    flipped = [r for r in out
               if old_v.get(r["sid"]) == "not-a-result" and r["groups"]]
    print()
    print("=== 旧判定 not-a-result、这次却配上组的：%d 条" % len(flipped))
    for r in flipped[:12]:
        print("   %-6s -> %s" % (r["sid"], ", ".join(r["groups"])))
        print("          %s" % (r.get("text") or "")[:88])
    return 0


if __name__ == "__main__":
    sys.exit(main())
