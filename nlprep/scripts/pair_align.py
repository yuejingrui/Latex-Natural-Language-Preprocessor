#!/usr/bin/env python3
"""Align paper statements with Lean declarations, in two passes.

The first pass scans batches of sentences against the declaration list and keeps
every pairing that looks plausible -- broad on purpose, since whatever it misses
the second pass can never recover.  The second pass judges each candidate pair on
its own and gives it one of five labels whose direction matters:

    equivalent    the same proposition, allowing notation and instantiation
    fl_stronger   the declaration implies the paper statement, so Lean is stronger
    fl_weaker     the paper statement implies the declaration but not conversely
    partial       they overlap without either implying the other
    none          unrelated

Retirement follows from that.  A declaration is retired once claimed, but a
statement is retired only when the declarations matched to it cover all of it --
otherwise a theorem split into two declarations would look settled after the first
match, which is exactly the weakening this is meant to find.

Declarations are grouped by statement first, because one paper item routinely
becomes several declarations and the group, not the declaration, is the unit.

    python3 pair_align.py --lean DIR --decls lean-statements.json \\
        --candidates audit.jsonl --out OUTDIR --dry-run

With --dry-run no model is called: it groups declarations, builds the candidate
pairs and reports what the second pass would cost.
"""
import argparse
import collections
import json
import os
import re
import sys

LABELS = ("equivalent", "fl_stronger", "fl_weaker", "partial", "none")
VERDICT_LABELS = ("equivalent", "fl_stronger", "fl_weaker", "partial", "none",
                  "unknown")

STOP = set("""the a an of for with and or to in on by is are be as at from that this
these those such which where when if then its their we our it can not no all any
let us show prove holds hold also thus hence therefore since""".split())


def tokens(text):
    """Lower-case words, splitting snake_case and camelCase, minus stopwords."""
    out = []
    for p in re.findall(r"[A-Za-z][A-Za-z0-9']*", text or ""):
        for piece in re.split(r"[_'\.]", p):
            piece = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", piece)
            for w in piece.split():
                w = w.lower()
                if len(w) > 2 and w not in STOP:
                    out.append(w)
    return out


def name_affinity(a, b, need=3):
    """Do two declaration names look like variants of one another?

    Two shapes count: one name continues the other (``opNorm_matrixCombo_le`` and
    ``opNorm_matrixCombo_le_sqrt``), or they share the first three segments
    (``hasQuadSolution_trace_of_exists_...`` and ``..._of_forall_...``).  Sharing
    only two is not enough: ``exists_eta_hasNonzeroQuadSolution`` and
    ``exists_eta_hasQuadSolution_trace`` are two different theorems and must not be
    merged.  Namespaces are dropped first, so a paper-namespaced declaration still
    lines up with its unprefixed sibling.
    """
    sa = re.split(r"[_]", a.rsplit(".", 1)[-1])
    sb = re.split(r"[_]", b.rsplit(".", 1)[-1])
    n = 0
    for x, y in zip(sa, sb):
        if x != y:
            break
        n += 1
    if n == min(len(sa), len(sb)) and n >= 2:      # 一个是另一个的前缀
        return True
    return n >= need


def group_declarations(decls, threshold=0.6):
    """Cluster declarations whose statements share most of their words.

    A single pass over the declarations: each one joins the first cluster whose
    representative it is similar enough to, otherwise it starts a cluster.  Cheap,
    deterministic, and good enough to keep `_of_forall_` style variants together.
    """
    def did(d):
        """Canonical declaration id: full Lean name when available."""
        return d.get("full_name") or d["name"]

    def same_shape(d, c):
        """Elaboration gives an alpha-normalised structural key for each type.

        Identical theorem types (binder names ignored) are the same statement
        even when names and surface wording differ.  For definitions, require
        the value shape too, so two definitions with the same type but different
        bodies are not merged.
        """
        ts = d.get("type_shape") or ""
        if not ts or ts != c.get("type_shape"):
            return False
        if d.get("kind") != c.get("kind"):
            return False
        if d.get("kind") in ("theorem", "axiom"):
            return True
        vs = d.get("value_shape") or ""
        return bool(vs) and vs == c.get("value_shape")

    def structural_conflict(d, c):
        """Known elaboration structures disagree: never merge by surface words.

        A missing structural key (legacy/source-only data) is not a conflict; in
        that case the old lexical heuristic remains available.  When both sides
        were elaborated and their type shapes differ, or their definition value
        shapes differ, the name/token heuristic must not merge them.
        """
        td = d.get("type_shape") or ""
        tc = c.get("type_shape") or ""
        if not td or not tc:
            return False
        if d.get("kind") != c.get("kind"):
            return True
        if td != tc:
            return True
        if d.get("kind") in ("theorem", "axiom"):
            return False
        vd = d.get("value_shape") or ""
        vc = c.get("value_shape") or ""
        return bool(vd and vc and vd != vc)

    clusters = []
    for d in decls:
        # 只看陈述本体：名字里的词会把相似度冲淡，名字只用来判同族
        toks = set(tokens(d["statement"]))
        placed = False
        for c in clusters:
            if same_shape(d, c):
                c["members"].append(did(d))
                c["tokens"] |= toks
                c["names"].append(d["name"])
                if c.get("basis") in ("singleton", "exact"):
                    c["basis"] = "exact"
                else:
                    c["basis"] = "mixed"
                placed = True
                break
        if not placed:
            for c in clusters:
                if structural_conflict(d, c):
                    continue
                inter = len(toks & c["tokens"])
                union = len(toks | c["tokens"]) or 1
                if (inter / union >= threshold
                        and name_affinity(d["name"], c["head"])):
                    c["members"].append(did(d))
                    c["tokens"] |= toks
                    c["names"].append(d["name"])
                    c["basis"] = "heuristic" if c.get("basis") in ("singleton", "exact") else "mixed"
                    placed = True
                    break
        if not placed:
            clusters.append({"members": [did(d)], "tokens": toks,
                             "head": d["name"], "names": [d["name"]],
                             "kind": d.get("kind"),
                             "type_shape": d.get("type_shape") or "",
                             "value_shape": d.get("value_shape") or "",
                             "basis": "singleton"})
    out = []
    for i, c in enumerate(clusters):
        out.append({"group": "g%d" % i, "members": sorted(c["members"]),
                    "basis": c.get("basis", "heuristic")})
    return out


def parse_label(value):
    """Normalise whatever the judge wrote into one of LABELS, else None."""
    v = (value or "").strip().lower().replace("-", "_").replace(" ", "_")
    if v in LABELS:
        return v
    for lab in LABELS:
        if v.startswith(lab):
            return lab
    aliases = {
        "equal": "equivalent", "same": "equivalent", "identical": "equivalent",
        "stronger": "fl_stronger", "weaker": "fl_weaker",
        "unrelated": "none", "different": "none",
    }
    return aliases.get(v)


def retire(pairs, groups):
    """Which declarations and which statements leave the matching.

    A declaration leaves once it is claimed by an equivalent or stronger pair.  A
    statement leaves only when the covered declarations span every group it
    touched and no pair of its own was labelled weaker or partial.
    """
    member_of = {}
    for g in groups:
        for m in g["members"]:
            member_of[m] = g["group"]

    claimed = set()
    for p in pairs:
        if p["label"] in ("equivalent", "fl_stronger"):
            claimed.add(p["decl"])

    by_sid = collections.defaultdict(list)
    for p in pairs:
        by_sid[p["sid"]].append(p)

    members_of = {g["group"]: set(g["members"]) for g in groups}

    retired_sids = []
    for sid, ps in by_sid.items():
        groups_touched = {member_of.get(p["decl"]) for p in ps}
        # 一个组算覆盖，只有当组里每个成员都已被认领
        groups_covered = {g for g in groups_touched
                          if g and members_of.get(g, set()) <= claimed}
        bad = any(p["label"] in ("fl_weaker", "partial") for p in ps)
        if not bad and groups_touched and groups_touched <= groups_covered:
            retired_sids.append(sid)
    return sorted(claimed), sorted(retired_sids)


JUDGE_SYSTEM = """You compare one sentence from a mathematics paper with one Lean
declaration and say how their meanings relate. Choose exactly one label:

- "equivalent": they state the same proposition. Notation changes and direct
  instantiation are allowed.
- "fl_stronger": the Lean declaration implies the paper sentence, so Lean says
  strictly more (fewer hypotheses, wider domain, stronger conclusion).
- "fl_weaker": the paper sentence implies the Lean declaration but not conversely,
  so Lean says strictly less. A dropped hypothesis or a narrowed conclusion lands
  here.
- "partial": they overlap but neither implies the other -- for instance the same
  result with a different parameter range, or one covers part of the other's
  content without implying it.
- "none": unrelated. Use this for declarations that merely supply proof material
  or a related fact.

Rules:
1. The paper sentence is the specification. Ask whether Lean implies it, not
   whether it looks similar.
2. Give "why" in one clause naming the decisive difference, or "same" for
   equivalent.
3. Quote the words from the paper sentence that carry the assertion, in "quote".
4. One entry per pair, same ids, same order.

Answer as JSON: {"items": [{"id": "...", "label": "...", "why": "...",
"quote": "..."}]}"""


def expand(text, fmap):
    """Put the formulas back: MATH placeholders carry no meaning on their own."""
    def sub(m):
        f = fmap.get(m.group(0))
        if not f:
            return m.group(0)
        if m.group(0).startswith("REF"):
            tgt = f.get("ref_target") or f.get("label")
            return "[%s]" % (tgt or f.get("raw") or m.group(0))
        return "$%s$" % (f.get("expanded") or f.get("raw") or m.group(0))
    return re.sub(r"\b(?:MATH|REF)\d+\b", sub, text or "")


def call_model(cfg, user, system=JUDGE_SYSTEM, timeout=600, attempts=3,
               max_tokens=2000):
    """One request, retried on timeout; returns parsed items, or [] if unusable."""
    import urllib.request
    url = cfg["base"].rstrip("/") + "/chat/completions"
    payload = {"model": cfg["model"], "temperature": 0,
               "max_tokens": max_tokens,
               "messages": [{"role": "system", "content": system},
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
            print("   调用失败（%s），重试 %d/%d"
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


def judge_pairs(pairs, texts, decls, cfg, batch=3, limit=None, sink=None,
                done=()):
    """Label the candidate pairs, one model call per batch.

    Rows are written to ``sink`` and flushed as each batch finishes, so an
    interrupted run keeps what it already judged.  ``done`` holds the pairs
    already labelled in an earlier run; those are skipped, which makes the call
    resumable.
    """
    by_name = {d["name"]: d for d in decls}
    todo = [p for p in pairs if (p["sid"], p["decl"]) not in done]
    if limit:
        todo = todo[:limit]
    out = []
    for i in range(0, len(todo), batch):
        part = todo[i:i + batch]
        lines = []
        for p in part:
            d = by_name.get(p["decl"]) or {}
            lines.append("[%s]\nPAPER: %s\nLEAN %s : %s"
                         % (p["sid"] + "|" + p["decl"],
                            texts.get(p["sid"], ""),
                            p["decl"], d.get("statement", "")))
        items = call_model(cfg, "\n\n".join(lines))
        got = {str(it.get("id")): it for it in items}
        rows = []
        for p in part:
            key = p["sid"] + "|" + p["decl"]
            # 模型常把 id 只回成 sid，两种都收
            it = got.get(key) or got.get(p["sid"]) or {}
            rows.append(dict(p,
                             label=parse_label(it.get("label")) or "unknown",
                             why=it.get("why") or "",
                             quote=it.get("quote") or ""))
        out.extend(rows)
        if sink is not None:
            for r in rows:
                sink.write(json.dumps(r, ensure_ascii=False) + "\n")
            sink.flush()
            try:
                os.fsync(sink.fileno())
            except (OSError, AttributeError):
                pass
        print("   批次 %d–%d：模型返回 %d 条，累计落盘 %d/%d"
              % (i + 1, i + len(part), len(items), len(out), len(todo)),
              flush=True)
    return out


def load_jsonl(path):
    if not path or not os.path.exists(path):
        return []
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


def build_candidates(audit_rows, seeds=()):
    """Candidate pairs: what the first pass proposed, plus any given seeds."""
    pairs, seen = [], set()
    for r in audit_rows:
        if r.get("verdict") == "has-counterpart" and r.get("lean"):
            key = (r["sid"], r["lean"])
            if key not in seen:
                seen.add(key)
                pairs.append({"sid": r["sid"], "decl": r["lean"],
                              "from": "scan"})
    for sid, decl in seeds:
        key = (sid, decl)
        if key not in seen:
            seen.add(key)
            pairs.append({"sid": sid, "decl": decl, "from": "seed"})
    return pairs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--decls", required=True, help="lean-statements.json")
    ap.add_argument("--candidates", default=None, help="first-pass output")
    ap.add_argument("--sentences", default=None, help="sentences.jsonl(.gz)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--threshold", type=float, default=0.6)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--run", default=None,
                    help="selection run dir, for sentences and formulas")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--model", default="")
    a = ap.parse_args(argv)

    decls = json.load(open(a.decls, encoding="utf-8"))
    groups = group_declarations(decls, a.threshold)
    size = collections.Counter(len(g["members"]) for g in groups)
    print("声明 %d，按陈述归成 %d 组；成员数分布 %s"
          % (len(decls), len(groups), sorted(size.items())[:6]))
    multi = [g for g in groups if len(g["members"]) > 1]
    print("多成员组 %d 个，例：" % len(multi))
    for g in multi[:5]:
        print("   %s %s" % (g["group"], ", ".join(m[:40] for m in g["members"][:3])))

    pairs = build_candidates(load_jsonl(a.candidates))
    print()
    print("候选对 %d（第一级扫描产出）" % len(pairs))
    print("第二级需判定 %d 对，按每批 3 对约 %d 次调用"
          % (len(pairs), (len(pairs) + 2) // 3))

    os.makedirs(a.out, exist_ok=True)
    json.dump({"groups": groups, "candidates": pairs},
              open(os.path.join(a.out, "align-plan.json"), "w",
                   encoding="utf-8"), ensure_ascii=False, indent=1)
    print("写入 %s" % os.path.join(a.out, "align-plan.json"))

    if a.dry_run or not a.run:
        if not a.dry_run:
            print("没给 --run，无法取原文，按 --dry-run 处理")
        return 0

    # 取原文并展开公式
    import gzip
    sents = {}
    sp = os.path.join(a.run, "sentences.jsonl.gz")
    if os.path.exists(sp):
        sents = {json.loads(l)["sid"]: json.loads(l)
                 for l in gzip.open(sp, "rt", encoding="utf-8") if l.strip()}
    fmap = {}
    fp2 = os.path.join(a.run, "formulas.json.gz")
    if os.path.exists(fp2):
        fmap = {f["id"]: f for f in
                json.load(gzip.open(fp2, "rt", encoding="utf-8")) if f.get("id")}
    texts = {sid: expand((sents.get(sid) or {}).get("text"), fmap)
             for sid in {p["sid"] for p in pairs}}

    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import pending_names
    cfg = pending_names.backend_config()
    if a.model:
        cfg["model"] = a.model
    print()
    print("第二级判定：模型 %s" % cfg["model"])
    lp = os.path.join(a.out, "align-labelled.jsonl")
    existing = load_jsonl(lp)
    done = {(r.get("sid"), r.get("decl")) for r in existing}
    if existing:
        print("已有 %d 条判定，接着跑没判过的" % len(existing))
    with open(lp, "a", encoding="utf-8") as sink:
        fresh = judge_pairs(pairs, texts, decls, cfg,
                            limit=a.limit or None, sink=sink, done=done)
    labelled = existing + fresh
    c = collections.Counter(p["label"] for p in labelled)
    print("标签分布：%s" % c.most_common())
    claimed, retired = retire(labelled, groups)
    print("认领的声明 %d，可退役的语句 %d / %d"
          % (len(claimed), len(retired), len({p["sid"] for p in labelled})))
    print("写入 %s" % lp)
    return 0


if __name__ == "__main__":
    sys.exit(main())
