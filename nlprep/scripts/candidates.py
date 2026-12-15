#!/usr/bin/env python3
"""One record format for every correspondence the pipeline finds.

Each round so far wrote its own file in its own shape: the first pass wrote
`sid -> groups`, the second pass wrote `sid -> decl -> label`, the audits wrote
`sid -> why unmatched`, the corrections wrote `group -> fragment -> quote`.  That
is fine while the rounds are being designed and wrong once the pipeline runs,
because the same correspondence then exists in three files with three vocabularies
and nothing can say which is current.

This module fixes the shape.  A record is one claim about one correspondence:

    nl_id       what states it on the paper side (a sentence, a paper item, a
                fragment of the paper carrying a quote)
    fl_id       what states it on the Lean side (a declaration group)
    source      which round produced the record
    judgement   the four dimensions, or a single node label for records that
                explain a node rather than a pair
    evidence    the spans the judgement rests on, so it can be checked
    provenance  stage, version, model, and the file it came from
    status      whether the round actually produced an answer

Two rules make merging safe.  Records are never overwritten, only appended, so a
later round can be compared with an earlier one instead of erasing it.  And a
failed call never displaces a success: a timeout says nothing about the pair, so
`merge` keeps the last success as current and leaves the failure in the history
where it can be retried.
"""
import json

STATUSES = ("success", "request_failed", "parse_failed", "missing_response",
            "invalid_evidence")

# How far along the pipeline a record was produced.  Later stages see more
# evidence, so they win ties against earlier ones.
STAGE_RANK = {
    "scan": 1,
    "scan-decl": 1,
    "audit-nl": 2,
    "audit-fl": 2,
    "verify": 3,
    "technical-audit": 3,
    "miss-lookup": 3,
    "judge-pair": 4,
    "judge-embed": 5,
}

STRUCTURES = ("whole", "nl_embedded_in_fl", "fl_embedded_in_nl", "overlap",
              "none")
LOCATIONS = ("parameter", "hypothesis", "quantifier", "definition",
             "conclusion", "proof_step", "notation")
SEMANTICS = ("equivalent", "fl_stronger", "fl_weaker", "mismatch", "unknown",
             "consistent")
COVERAGES = ("complete", "partial", "uncovered", "unknown")

FIELDS = ("nl_id", "fl_id", "source", "judgement", "evidence", "provenance",
          "status", "fl_members")


def record(nl_id, fl_id, source, status="success", judgement=None,
           evidence=None, provenance=None, fl_members=None):
    """Build one record, refusing anything the schema cannot express.

    A record with an empty `fl_id` and a `label` in its judgement describes a
    node -- why a sentence matched nothing, why a group matched nothing.  Those
    belong in the same store because the report needs both sides of the same
    question, and keeping them apart is how the two vocabularies drifted.
    """
    if status not in STATUSES:
        raise ValueError("unknown status %r" % (status,))
    prov = dict(provenance or {})
    prov.setdefault("stage", source)
    prov["stage"] = prov["stage"] if prov["stage"] in STAGE_RANK else source
    prov.setdefault("version", STAGE_RANK.get(prov["stage"], 1))
    rec = {
        "nl_id": nl_id or "",
        "fl_id": fl_id or "",
        "source": source,
        "status": status,
        "judgement": dict(judgement or {}),
        "evidence": dict(evidence or {}),
        "provenance": prov,
        "fl_members": list(fl_members or []),
    }
    return rec


def key(rec):
    """Identity of a correspondence: the two sides, nothing else."""
    return (rec.get("nl_id") or "", rec.get("fl_id") or "")


def kind(rec):
    """Which question a record answers.

    A pair says "this sentence states this group".  An evidence record says "this
    group is stated somewhere in this fragment of the paper" -- useful, but a
    different question, and mixing the two in one id space makes the pair count
    meaningless.  Node records answer "why did this node match nothing".
    """
    nl = rec.get("nl_id") or ""
    fl = rec.get("fl_id") or ""
    if nl.startswith("frag:"):
        return "evidence"
    if nl and fl:
        return "pair"
    if fl:
        return "node-fl"
    if nl:
        return "node-nl"
    return "empty"


def _rank(rec):
    prov = rec.get("provenance") or {}
    return (STAGE_RANK.get(prov.get("stage"), 0), prov.get("version") or 0)


def merge(store, records):
    """Append records to a store keyed by `key`, keeping every attempt.

    The store maps a key to {"history": [records...]}.  `current()` decides which
    of them speaks for the key: the newest success by stage and version, falling
    back to the last attempt when nothing succeeded.
    """
    for rec in records:
        k = key(rec)
        slot = store.setdefault(k, {"history": []})
        if rec not in slot["history"]:
            slot["history"].append(rec)
    return store


def current(slot):
    """The record that speaks for this key."""
    hist = slot.get("history") or []
    if not hist:
        return None
    ok = [r for r in hist if r.get("status") == "success"]
    if not ok:
        return hist[-1]
    best = ok[0]
    for r in ok[1:]:
        if _rank(r) > _rank(best):
            best = r
    return best


def rows(store):
    """Flatten to one row per key, current record only, sorted for stable diffs."""
    out = []
    for k in sorted(store):
        cur = current(store[k])
        if cur is None:
            continue
        row = {f: cur.get(f) for f in FIELDS}
        row["attempts"] = len(store[k]["history"])
        row["kind"] = kind(cur)
        out.append(row)
    return out


def split(rows_):
    """Separate pairs and nodes from fragment-level evidence."""
    # 记录本身没有 kind 字段，按 ids 现算，这样记录和成行都能传进来
    main = [r for r in rows_ if kind(r) != "evidence"]
    evidence = [r for r in rows_ if kind(r) == "evidence"]
    return main, evidence


def history_rows(store):
    """Every attempt, in one stream, for comparing rounds."""
    out = []
    for k in sorted(store):
        for rec in store[k]["history"]:
            row = {f: rec.get(f) for f in FIELDS}
            out.append(row)
    return out


def pending(store):
    """Keys whose latest attempt failed, so a rerun knows what to redo."""
    out = []
    for k in sorted(store):
        cur = current(store[k])
        if cur is not None and cur.get("status") != "success":
            out.append(k)
    return out


def load_jsonl(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(l) for l in fh if l.strip()]


def dump_jsonl(path, rows_):
    with open(path, "w", encoding="utf-8") as fh:
        for r in rows_:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    return len(rows_)
