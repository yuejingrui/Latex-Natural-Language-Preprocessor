#!/usr/bin/env python3
"""Ask the Lean side back about the sentences the forward scan could not place.

The forward pass compared every paper sentence against every group and left 247
sentences with nothing.  Of those, the audit called 20 'candidate-miss' (states
mathematics a formalisation would normally declare) and 94 'covered-implicitly'
(the content is in Lean, inside another declaration or a proof step, rather than
as a declaration of its own).  Both claims say a correspondence exists; neither
locates it.

This goes the other way: for those sentences only, offer the groups in slices and
ask which of them express each sentence.  Slicing keeps the request small -- 371
groups is about 16k characters, above what the endpoint answers reliably, so four
slices of about 90 groups each.

    python3 reverse_lookup.py --root out/prose-roles-2204 \\
        --run PATH/to/symrun/2204.10309 --shard 0/2 --labels candidate-miss
"""
import argparse
import glob
import json
import os
import re
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import candidates as C  # noqa: E402
import pair_align  # noqa: E402
import pending_names  # noqa: E402

SYSTEM = """You are given a sentence from a mathematics paper and a list of groups of
Lean declarations from its formalisation. A group holds declarations stating the
same result in slightly different forms.

For the sentence, list every group that expresses it -- as a statement of its own,
as part of a declaration's hypotheses or parameters, or as a step inside a proof
that the group states.

Rules:
- An empty list is a normal answer: most sentences correspond to nothing here.
- Use only group ids from the list.
- "why" is one short clause.

Answer as JSON: {"items": [{"id": "...", "groups": ["..."], "why": ""}]}"""


def load_jsonl(path):
    if not os.path.exists(path):
        return []
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


def group_bodies(root):
    decls = json.load(open(os.path.join(root, "lean-statements.json"),
                           encoding="utf-8"))
    by = {d.get("full_name") or d["name"]: d for d in decls}
    out = {}
    for g in pair_align.group_declarations(decls, 0.6):
        body = "\n".join("%s : %s" % ((by.get(m) or {}).get("name") or m,
                                         (by.get(m) or {}).get("statement") or "")
                         for m in g["members"][:3])
        out[g["group"]] = body
    return out


def call(cfg, user, timeout=600, attempts=3, max_tokens=2000):
    url = cfg["base"].rstrip("/") + "/chat/completions"
    payload = {"model": cfg["model"], "temperature": 0, "max_tokens": max_tokens,
               "messages": [{"role": "system", "content": SYSTEM},
                            {"role": "user", "content": user}]}
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer " + cfg["key"]})
    text = ""
    for i in range(attempts):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                out = json.loads(r.read().decode())
            text = (out.get("choices") or [{}])[0].get("message", {}).get(
                "content", "")
            break
        except Exception as exc:  # noqa: BLE001
            print("   请求失败 %s（%d/%d）" % (type(exc).__name__, i + 1, attempts),
                  flush=True)
    else:
        return None, "request_failed"
    for cand in (text, (re.search(r"\{.*\}", text, re.S) or
                        type("x", (), {"group": lambda *_: ""})()).group(0)):
        try:
            return json.loads(cand).get("items") or [], "ok"
        except Exception:  # noqa: BLE001
            continue
    return None, "parse_failed"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", required=True)
    ap.add_argument("--run", required=True)
    ap.add_argument("--labels", default="",
                    help="只查这些审计标签；留空=全部未匹配句")
    ap.add_argument("--slice", default="0/4", help="把组表切成 N 份，只喂第 i 份")
    ap.add_argument("--shard", default="0/1", help="句子按此分片")
    ap.add_argument("--batch", type=int, default=3)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args(argv)

    labels = set(x.strip() for x in a.labels.split(",") if x.strip())
    audit = []
    for p in sorted(glob.glob(os.path.join(a.root, "unmatched-nl-*.jsonl"))):
        audit += load_jsonl(p)
    seen, todo = set(), []
    for r in audit:
        if (not labels or r.get("label") in labels) and r.get("id") not in seen:
            seen.add(r["id"])
            todo.append({"sid": r["id"], "text": r.get("text") or "",
                         "label": r.get("label")})
    i, n = (int(x) for x in a.shard.split("/"))
    todo = todo[i::n]
    if a.limit:
        todo = todo[:a.limit]

    gb = group_bodies(a.root)
    ids = list(gb)
    si, sn = (int(x) for x in a.slice.split("/"))
    mine = ids[si::sn]
    # 组表是每个请求里最大的部分：298 组切成 4 片仍有 13.8k 字符，远超端点
    # 能稳定处理的约 6k。截短每条陈述到 110 字符，并把切片数提到 8。
    listing = "\n".join("%s: %s" % (g, " ".join(gb[g].split())[:110])
                        for g in mine)
    tag = os.path.splitext(os.path.basename(a.slice))[0] if False else a.slice.replace("/", "of")
    if labels == {"candidate-miss"}:
        tag_name = "miss"
    elif labels == {"covered-implicitly"}:
        tag_name = "cover"
    else:
        tag_name = "all"
    out = os.path.join(a.root, "reverse-%s-%s.jsonl" % (tag_name, tag))
    done = set()
    if os.path.exists(out):
        for r in load_jsonl(out):
            if r.get("status") == "success":
                done.add(r["nl_id"])
    todo = [t for t in todo if t["sid"] not in done]
    print("组 %d（本片 %d），待问 %d 句" % (len(ids), len(mine), len(todo)))

    cfg = pending_names.backend_config()
    with open(out, "a", encoding="utf-8") as sink:
        for k in range(0, len(todo), a.batch):
            part = todo[k:k + a.batch]
            body = "\n\n".join("[%s] %s" % (t["sid"], t["text"]) for t in part)
            items, status = call(cfg, "GROUPS:\n%s\n\nSENTENCES:\n%s"
                                 % (listing, body))
            if status != "ok":
                print("   批 %d：%s" % (k // a.batch + 1, status), flush=True)
                continue
            got = {str(x.get("id")): x for x in items}
            for t in part:
                x = got.get(t["sid"]) or {}
                gs = [g for g in (x.get("groups") or []) if g in gb]
                for g in gs:
                    sink.write(json.dumps(C.record(
                        t["sid"], g, "miss-lookup",
                        evidence={"why": x.get("why") or "",
                                  "label": t["label"]},
                        provenance={"stage": "miss-lookup", "version": 1,
                                    "file": os.path.basename(out)}),
                        ensure_ascii=False) + "\n")
                if not gs:
                    sink.write(json.dumps(C.record(
                        t["sid"], "", "miss-lookup",
                        judgement={"label": "no-group"},
                        evidence={"why": x.get("why") or "",
                                  "label": t["label"]},
                        provenance={"stage": "miss-lookup", "version": 1,
                                    "file": os.path.basename(out)}),
                        ensure_ascii=False) + "\n")
            sink.flush()
            try:
                os.fsync(sink.fileno())
            except OSError:
                pass
            print("   批 %d：ok，%d 句" % (k // a.batch + 1, len(part)), flush=True)
            time.sleep(1)
    print("写入 %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
