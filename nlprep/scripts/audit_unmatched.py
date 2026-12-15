#!/usr/bin/env python3
"""Third level: audit the nodes that the matching left without a counterpart.

Level one proposed pairs, level two judged them.  What remains is a pile of
sentences with no group and groups with no sentence, and that pile is not
uniform: some of it is not a counterpart at all (narration, implementation
helper), some is a genuine miss on our side, and some is content the
formalisation does not express.  This asks which, one node at a time, and
records the answer next to its reason.

The question differs by side:

  --side nl   given a sentence, decide whether it carries independent
              mathematics, repeats something already matched, is already
              expressed elsewhere in Lean, looks like a miss, or lies outside
              what the formalisation covers.

  --side fl   given a group of declarations, decide whether it is an
              implementation helper, a variant of an already matched result,
              a paper claim that was missed, or new mathematics the paper does
              not state.

A failed request is recorded as such: a timeout must never be written down as
"no counterpart".

    python3 audit_unmatched.py --side nl --shard 0/3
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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pending_names  # noqa: E402
import pair_align  # noqa: E402

D = os.environ.get("NL_PREP_ROOT", "out/prose-roles")
RUN = os.environ.get("NL_PREP_RUN", "")

NL_LABELS = ("not-mathematical", "duplicate", "covered-implicitly",
             "candidate-miss", "out-of-scope", "unknown")
FL_LABELS = ("technical", "variant", "paper-claim", "new-math", "unknown")

NL_SYSTEM = """A paper's formalisation has been matched against the paper text. You
are given one sentence that got no counterpart, plus its section and neighbours.

Decide which one description fits, and answer with exactly one:

- "not-mathematical": it states no mathematics of its own -- motivation, overview,
  a pointer, an editorial remark, or a restatement of what the paper will do.
- "duplicate": it repeats content that already has a counterpart elsewhere.
- "covered-implicitly": Lean expresses it, but inside another declaration's
  statement or a proof step rather than as a declaration of its own.
- "candidate-miss": it does state a piece of mathematics that a formalisation
  would normally declare, and no counterpart was found for it.
- "out-of-scope": it is mathematics, but not the kind the formalisation targets
  (for instance a statement about computational complexity).
- "unknown": you cannot tell from what you were given.

Rules:
1. Judge only from the sentence and its context; do not guess at declarations you
   were not shown.
2. "why" is one short clause.
3. If you choose "duplicate" or "covered-implicitly", say where in "where".
4. One entry per sentence, same ids, same order.

Answer as JSON: {"items": [{"sid": "...", "label": "...", "why": "...",
"where": ""}]}"""

FL_SYSTEM = """A paper's Lean formalisation contains declarations that were matched
to nothing in the paper text. You are given one group: declarations that state the
same result in slightly different forms, with their statements.

Decide which one description fits, and answer with exactly one:

- "technical": it exists to make the formalisation work -- unfolding a definition,
  measurability, integrability, type plumbing -- and is not a result the paper
  states.
- "variant": it is a special case, a generalisation, or a restatement of
  mathematics the paper does state elsewhere.
- "paper-claim": it states a mathematical claim that the paper also states, in a
  place the matching did not reach.
- "new-math": it states mathematics the paper does not state at all, and that is
  not mere plumbing -- a result the formaliser added.
- "unknown": you cannot tell from what you were given.

Rules:
1. Judge only from the given statements.
2. "why" is one short clause naming what makes it technical, a variant, or new.
3. One entry per group, same ids, same order.

Answer as JSON: {"items": [{"id": "...", "label": "...", "why": ""}]}"""


def load_jsonl(path):
    if not os.path.exists(path):
        return []
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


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


def call(cfg, system, user, timeout=600, attempts=2, max_tokens=2000):
    """Returns (items, status).  status is ok / request_failed / parse_failed."""
    url = cfg["base"].rstrip("/") + "/chat/completions"
    payload = {"model": cfg["model"], "temperature": 0, "max_tokens": max_tokens,
               "messages": [{"role": "system", "content": system},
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
            print("    请求失败 %s（%d/%d）" % (type(exc).__name__, i + 1, attempts),
                  flush=True)
    else:
        return [], "request_failed"
    for cand in (text, (re.search(r"\{.*\}", text, re.S) or
                        type("x", (), {"group": lambda *_: ""})()).group(0)):
        try:
            return json.loads(cand).get("items") or [], "ok"
        except Exception:  # noqa: BLE001
            continue
    return [], "parse_failed"


def load_scan(root):
    """All level-1 scan rows in a work directory, deduplicated by sid."""
    seen, out = set(), []
    for p in sorted(glob.glob(os.path.join(root, "groups-*.jsonl"))):
        if p.endswith("-tasks.jsonl"):
            continue
        for r in load_jsonl(p):
            if r.get("sid") in seen:
                continue
            seen.add(r.get("sid"))
            out.append(r)
    return out



def nl_items():
    """Sentences with no group, with their section and neighbours."""
    rows = load_scan(D)
    fmap = {f["id"]: f for f in json.load(gzip.open(
        os.path.join(RUN, "formulas.json.gz"), "rt", encoding="utf-8"))
        if f.get("id")}
    sents = {s["sid"]: s for s in
             (json.loads(l) for l in gzip.open(
                 os.path.join(RUN, "sentences.jsonl.gz"), "rt", encoding="utf-8")
              if l.strip())}
    order = [s["sid"] for s in sents.values()]
    pos = {sid: i for i, sid in enumerate(order)}
    out = []
    for r in rows:
        if r.get("groups"):
            continue
        s = sents.get(r["sid"]) or {}
        text = r.get("text") or s.get("text") or ""
        i = pos.get(r["sid"], -1)
        prev = expand((sents.get(order[i - 1]) or {}).get("text"), fmap) \
            if 0 < i < len(order) else ""
        nxt = expand((sents.get(order[i + 1]) or {}).get("text"), fmap) \
            if 0 <= i < len(order) - 1 else ""
        out.append({"sid": r["sid"], "section": s.get("section") or "",
                    "text": expand(text, fmap),
                    "prev": prev[:300], "next": nxt[:300]})
    return out


def fl_items():
    """Groups no sentence reached, with their statements."""
    rows = load_scan(D)
    reached = set()
    for r in rows:
        reached |= set(r.get("groups") or [])
    decls = json.load(open(D + "/lean-statements.json", encoding="utf-8"))
    by = {d.get("full_name") or d["name"]: d for d in decls}
    groups = pair_align.group_declarations(decls, 0.6)
    out = []
    for g in groups:
        if g["group"] in reached:
            continue
        body = []
        for m in g["members"][:3]:
            d = by.get(m) or {}
            body.append("%s : %s" % (d.get("name") or m,
                                      (d.get("statement") or "")[:220]))
        out.append({"id": g["group"], "file": (by.get(g["members"][0]) or {}).get("file", ""),
                    "n": len(g["members"]), "body": "\n".join(body)})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--side", choices=("nl", "fl"), required=True)
    ap.add_argument("--shard", default="0/1")
    ap.add_argument("--batch", type=int, default=3)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--model", default="")
    ap.add_argument("--root", default=None)
    ap.add_argument("--run", default=None)
    a = ap.parse_args()
    if a.root:
        globals()["D"] = a.root
    if a.run:
        globals()["RUN"] = a.run

    items = nl_items() if a.side == "nl" else fl_items()
    i, n = (int(x) for x in a.shard.split("/"))
    items = items[i::n]
    if a.limit:
        items = items[:a.limit]
    print("%s 侧未匹配 %d 个（本分片）" % (a.side, len(items)))

    cfg = pending_names.backend_config()
    if a.model:
        cfg["model"] = a.model
    system = NL_SYSTEM if a.side == "nl" else FL_SYSTEM
    labels = NL_LABELS if a.side == "nl" else FL_LABELS

    out = os.path.join(D, "unmatched-%s-%s.jsonl"
                       % (a.side, a.shard.replace("/", "of")))
    done = {json.loads(l)["id"] for l in open(out, encoding="utf-8")
            if l.strip()} if os.path.exists(out) else set()
    todo = [it for it in items
            if (it.get("sid") or it.get("id")) not in done]
    print("待判 %d（已完成 %d），每批 %d 条约 %d 次"
          % (len(todo), len(items) - len(todo), a.batch,
             (len(todo) + a.batch - 1) // a.batch))

    with open(out, "a", encoding="utf-8") as sink:
        for k in range(0, len(todo), a.batch):
            part = todo[k:k + a.batch]
            if a.side == "nl":
                body = "\n\n".join(
                    "[%s]\nsection: %s\nprevious: %s\nSENTENCE: %s\nnext: %s"
                    % (it["sid"], it["section"], it["prev"], it["text"],
                       it["next"]) for it in part)
            else:
                body = "\n\n".join("[%s] (%s, %d declarations)\n%s"
                                   % (it["id"], it["file"], it["n"], it["body"])
                                   for it in part)
            got, status = call(cfg, system, body)
            by = {str(x.get("sid") or x.get("id")): x for x in got}
            for it in part:
                key = it.get("sid") or it.get("id")
                x = by.get(key) or {}
                label = (x.get("label") or "").strip().lower()
                sink.write(json.dumps({
                    "id": key, "side": a.side,
                    "status": status if label in labels else
                              ("ok" if status == "ok" else status),
                    "label": label if label in labels else None,
                    "why": x.get("why") or "", "where": x.get("where") or "",
                    "text": it.get("text") or it.get("body", "")[:200],
                }, ensure_ascii=False) + "\n")
            sink.flush()
            try:
                os.fsync(sink.fileno())
            except OSError:
                pass
            print("   批次 %d–%d：%s，模型回 %d 条"
                  % (k + 1, k + len(part), status, len(got)), flush=True)
            time.sleep(1)

    rows = load_jsonl(out)
    import collections
    print()
    print("status:", collections.Counter(r["status"] for r in rows).most_common())
    print("label :", collections.Counter(r["label"] for r in rows).most_common())
    return 0


if __name__ == "__main__":
    sys.exit(main())
