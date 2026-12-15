#!/usr/bin/env python3
"""Ask the paper back about a Lean group: which sentences state it?

The opposite direction of reverse_lookup.py.  There, a sentence with no group was
put to the groups; here, a group that no sentence claimed is put to the paper.
Groups that the first pass matched nothing to are the ones this serves -- the
`paper-claim`, `technical`, `variant` and `new-math` labels all say something about
a group with no partner, and only the paper can settle it.

The paper is cut into fragments because 337 sentences run to 65k characters.
Each fragment carries sentence ids, so an answer comes back as real pairs rather
than as a quoted passage.

    python3 reverse_from_fl.py --root out/prose-roles-2204 \\
        --run PATH/to/symrun/2204.10309 --shard 0/2
"""
import argparse
import glob
import gzip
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

SYSTEM = """You are given a fragment of a mathematics paper (sentences labelled with
ids) and a group of Lean declarations stating one result in slightly different
forms.

For each group, list the sentence ids in THIS fragment that state it -- as a
statement of its own, as hypotheses or parameters, or as a step inside a proof
the group states.

Rules:
- An empty list is a normal answer: most fragments do not state it.
- Use only sentence ids from the fragment.
- "quote" is at most 30 words copied from the fragment.

Answer as JSON: {"items": [{"id": "...", "sents": ["..."], "quote": "", "why": ""}]}"""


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


def load_jsonl(path):
    if not os.path.exists(path):
        return []
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


def paper_fragments(run, n):
    fmap = {}
    p = os.path.join(run, "formulas.json.gz")
    if os.path.exists(p):
        fmap = {f["id"]: f for f in json.load(gzip.open(p, "rt", encoding="utf-8"))
                if f.get("id")}
    lines = []
    sp = os.path.join(run, "sentences.jsonl.gz")
    for line in gzip.open(sp, "rt", encoding="utf-8"):
        if line.strip():
            r = json.loads(line)
            lines.append("%s | %s" % (r["sid"], expand(r.get("text"), fmap)))
    per = max(1, (len(lines) + n - 1) // n)
    return ["\n".join(lines[i:i + per]) for i in range(0, len(lines), per)]


def groups_of(root):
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


def unmatched_groups(root, labels):
    ids = set()
    for p in sorted(glob.glob(os.path.join(root, "unmatched-fl-*.jsonl"))):
        for r in load_jsonl(p):
            if not labels or r.get("label") in labels:
                ids.add(r["id"])
    return ids


def call(cfg, user, timeout=600, attempts=2, max_tokens=2000):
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
    ap.add_argument("--labels", default="")
    ap.add_argument("--chunks", type=int, default=12)
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--shard", default="0/1")
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args(argv)

    labels = set(x.strip() for x in a.labels.split(",") if x.strip())
    gb = groups_of(a.root)
    want = unmatched_groups(a.root, labels) & set(gb)
    ids = sorted(want)
    frags = paper_fragments(a.run, a.chunks)
    print("未认领组 %d，论文 %d 段" % (len(ids), len(frags)))

    tasks = []
    for ci in range(len(frags)):
        for bi in range(0, len(ids), a.batch):
            tasks.append((ci, ids[bi:bi + a.batch]))
    si, sn = (int(x) for x in a.shard.split("/"))
    mine = tasks[si::sn]
    if a.limit:
        mine = mine[:a.limit]

    out = os.path.join(a.root, "fromfl-%s.jsonl" % a.shard.replace("/", "of"))
    done = set()
    for r in load_jsonl(out):
        if r.get("status") == "success":
            done.add((r["evidence"].get("chunk"), r["fl_id"]))
    def todo(t):
        ci, gids = t
        return any((ci, g) not in done for g in gids)

    cfg = pending_names.backend_config()
    with open(out, "a", encoding="utf-8") as sink:
        for ci, gids in mine:
            if not todo((ci, gids)):
                continue
            body = "\n\n".join("[%s]\n%s" % (g, gb[g][:400]) for g in gids)
            user = ("FRAGMENT (%d/%d):\n%s\n\nGROUPS:\n%s"
                    % (ci + 1, len(frags), frags[ci], body))
            items, status = call(cfg, user)
            if status != "ok":
                print("   片段 %d：%s" % (ci + 1, status), flush=True)
                continue
            got = {str(x.get("id")): x for x in items}
            for g in gids:
                x = got.get(g) or {}
                for sid in x.get("sents") or []:
                    sink.write(json.dumps(C.record(
                        sid, g, "fl-to-nl",
                        evidence={"quote": x.get("quote") or "",
                                  "why": x.get("why") or "",
                                  "chunk": ci},
                        provenance={"stage": "fl-to-nl", "version": 1,
                                    "file": os.path.basename(out)}),
                        ensure_ascii=False) + "\n")
                sink.write(json.dumps(C.record(
                    "frag:chunk%d" % ci, g, "fl-to-nl",
                    judgement={"label": "checked"},
                    evidence={"quote": x.get("quote") or "",
                              "why": x.get("why") or "",
                              "chunk": ci},
                    provenance={"stage": "fl-to-nl", "version": 1,
                                "file": os.path.basename(out)}),
                    ensure_ascii=False) + "\n")
            sink.flush()
            try:
                os.fsync(sink.fileno())
            except OSError:
                pass
            print("   片段 %d：ok，组 %d" % (ci + 1, len(gids)), flush=True)
            time.sleep(1)
    print("写入 %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
