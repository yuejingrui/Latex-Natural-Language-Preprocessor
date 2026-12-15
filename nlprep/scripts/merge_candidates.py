#!/usr/bin/env python3
"""Merge every round's output into one candidate table.

The rounds produced eight shapes of file.  Each adapter below reads one shape and
yields `candidates.record`s; `candidates.merge` then keeps them all, one key per
correspondence with its full history.  The adapters are deliberately dumb -- they
translate vocabulary, they do not re-judge anything.

`fl_id` needs one decision.  The scan writes group ids, the pair judge writes
declaration names, and the same declaration can appear in both.  So a declaration
is mapped to its group when the plan file knows the mapping, and left as
`decl:<name>` when it does not.  Keeping both in one id space is what lets the
second pass's label sit on the same key as the first pass's candidate.

    python3 merge_candidates.py --root out/prose-roles
"""
import argparse
import collections
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import candidates as C  # noqa: E402


def decl_to_group(root):
    """Map declaration name to the group the clustering put it in."""
    path = os.path.join(root, "align-plan.json")
    out = {}
    if not os.path.exists(path):
        return out
    plan = json.load(open(path, encoding="utf-8"))
    for g in plan.get("groups") or []:
        for m in g.get("members") or []:
            out[m] = g["group"]
    return out


def gid(decl, d2g):
    """Group id if known, else a namespaced declaration key."""
    return d2g.get(decl) or ("decl:" + decl)


def norm_status(raw, label):
    """Engineering status plus whether a label came back.

    The audits record "ok" for the request and put the verdict in `label`; the
    store only knows success and the failure kinds, so a request that came back
    without a usable label is a parse failure, not a success.
    """
    if label:
        return "success"
    return raw if raw in C.STATUSES else "parse_failed"


def scan_files(root):
    """The level-1 outputs in a work directory.

    2106 has one merged file; a paper scanned in parts has several.  Prefer the
    merged file when it exists, so the parts (and any backup copies) are not read
    twice.
    """
    one = os.path.join(root, "groups-grp1.jsonl")
    if os.path.exists(one):
        return [one]
    return sorted(p for p in glob.glob(os.path.join(root, "groups-*.jsonl"))
                  if not p.endswith("-tasks.jsonl"))


def read_scan(root, d2g):
    out = []
    for path in scan_files(root):
        base = os.path.basename(path)
        for r in C.load_jsonl(path):
            for g in r.get("groups") or []:
                out.append(C.record(
                    r["sid"], g, "scan",
                    judgement={},
                    evidence={"why": r.get("why") or "",
                              "text": r.get("text") or ""},
                    provenance={"stage": "scan", "version": 1, "file": base},
                ))
    return out


def read_scan_decl(root, d2g):
    path = os.path.join(root, "candidates-grp1.jsonl")
    if not os.path.exists(path):
        return []
    out = []
    for r in C.load_jsonl(path):
        out.append(C.record(
            r["sid"], gid(r["lean"], d2g), "scan-decl",
            judgement={},
            evidence={"text": r.get("text") or "", "decl": r.get("lean") or ""},
            provenance={"stage": "scan-decl", "version": 1,
                        "file": "candidates-grp1.jsonl"},
            fl_members=[r.get("lean") or ""],
        ))
    return out


def read_pairs(root, d2g):
    path = os.path.join(root, "align-labelled.jsonl")
    if not os.path.exists(path):
        return []
    out = []
    for r in C.load_jsonl(path):
        label = (r.get("label") or "").strip().lower()
        status = "success" if label in C.SEMANTICS else "parse_failed"
        out.append(C.record(
            r["sid"], gid(r["decl"], d2g), "judge-pair", status=status,
            judgement={"semantic": label or None},
            evidence={"why": r.get("why") or "", "quote": r.get("quote") or "",
                      "decl": r.get("decl") or ""},
            provenance={"stage": "judge-pair", "version": 1,
                        "file": "align-labelled.jsonl"},
            fl_members=[r.get("decl") or ""],
        ))
    return out


def read_audit_nl(root, d2g):
    out = []
    for p in sorted(glob.glob(os.path.join(root, "unmatched-nl-*.jsonl"))):
        for r in C.load_jsonl(p):
            label = r.get("label")
            out.append(C.record(
                r["id"], "", "audit-nl",
                status=norm_status(r.get("status"), label),
                judgement={"label": label},
                evidence={"why": r.get("why") or "", "where": r.get("where") or "",
                          "text": r.get("text") or ""},
                provenance={"stage": "audit-nl", "version": 1,
                            "file": os.path.basename(p)},
            ))
    return out


def read_audit_fl(root, d2g):
    out = []
    for p in sorted(glob.glob(os.path.join(root, "unmatched-fl-*.jsonl"))):
        for r in C.load_jsonl(p):
            label = r.get("label")
            out.append(C.record(
                "", r["id"], "audit-fl",
                status=norm_status(r.get("status"), label),
                judgement={"label": label},
                evidence={"why": r.get("why") or "", "text": r.get("text") or ""},
                provenance={"stage": "audit-fl", "version": 1,
                            "file": os.path.basename(p)},
            ))
    return out


def read_fragment_checks(root, d2g, pattern, source):
    """corr1 and verify share a shape: a group against a paper fragment."""
    out = []
    for p in sorted(glob.glob(os.path.join(root, pattern))):
        for r in C.load_jsonl(p):
            if r.get("verdict") is None and r.get("status") != "ok":
                continue
            verdict = (r.get("verdict") or "").strip().lower()
            frag = "frag:c%s.%s" % (r.get("chunk"), r.get("piece", ""))
            out.append(C.record(
                frag, r["id"], source,
                status="success" if verdict else "parse_failed",
                judgement={"label": verdict or None},
                evidence={"quote": r.get("quote") or "", "why": r.get("why") or ""},
                provenance={"stage": source, "version": 1,
                            "file": os.path.basename(p)},
            ))
    return out


def read_miss_lookup(root, d2g):
    out = []
    for p in sorted(glob.glob(os.path.join(root, "corr2-*.jsonl"))):
        for r in C.load_jsonl(p):
            if r.get("status") != "ok":
                continue
            for g in r.get("groups") or []:
                out.append(C.record(
                    r["id"], g, "miss-lookup",
                    judgement={},
                    evidence={"why": r.get("why") or "", "slice": r.get("slice")},
                    provenance={"stage": "miss-lookup", "version": 1,
                                "file": os.path.basename(p)},
                ))
    return out


def read_reverse(root, d2g):
    """Reverse-lookup records (reverse-*.jsonl) are already in store format."""
    out = []
    for pat in ("reverse-*.jsonl", "fromfl-*.jsonl", "anchor-*.jsonl"):
        for p in sorted(glob.glob(os.path.join(root, pat))):
            out.extend(C.load_jsonl(p))
    return out


def read_embed(root, d2g):
    """Four-dimension judgements: already recorded in the store's own vocabulary."""
    out = []
    for p in sorted(glob.glob(os.path.join(root, "embed-*.jsonl"))):
        for r in C.load_jsonl(p):
            out.append(r)
    return out


ADAPTERS = [
    ("scan", read_scan),
    ("scan-decl", read_scan_decl),
    ("judge-pair", read_pairs),
    ("audit-nl", read_audit_nl),
    ("audit-fl", read_audit_fl),
    ("technical-audit", lambda root, d2g: read_fragment_checks(
        root, d2g, "corr1-*.jsonl", "technical-audit")),
    ("verify", lambda root, d2g: read_fragment_checks(
        root, d2g, "verify-*.jsonl", "verify")),
    ("miss-lookup", read_miss_lookup),
    ("reverse", read_reverse),
    ("judge-embed", read_embed),
]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", default="out/prose-roles")
    ap.add_argument("--out", default=None)
    ap.add_argument("--history", default=None)
    ap.add_argument("--evidence", default=None,
                    help="片段级证据单独成表（默认 <root>/evidence.jsonl）")
    a = ap.parse_args(argv)

    d2g = decl_to_group(a.root)
    print("声明→组 映射 %d 条" % len(d2g))
    store = {}
    counts = collections.OrderedDict()
    for name, fn in ADAPTERS:
        recs = fn(a.root, d2g)
        C.merge(store, recs)
        counts[name] = len(recs)
        print("   %-16s %6d 条" % (name, len(recs)))

    rowset = C.rows(store)
    bad = C.pending(store)
    main, evidence = C.split(rowset)
    print()
    print("候选键 %d，其中最新尝试失败的 %d" % (len(rowset), len(bad)))
    print("   ", dict(collections.Counter(r["kind"] for r in rowset)))

    out = a.out or os.path.join(a.root, "candidates.jsonl")
    n = C.dump_jsonl(out, main)
    print("写入 %s（%d 行：配对与节点）" % (out, n))
    ev = a.evidence or os.path.join(a.root, "evidence.jsonl")
    m = C.dump_jsonl(ev, evidence)
    print("写入 %s（%d 行：片段级证据）" % (ev, m))
    if a.history:
        h = C.dump_jsonl(a.history, C.history_rows(store))
        print("写入 %s（%d 行，全部尝试）" % (a.history, h))
    return 0


if __name__ == "__main__":
    sys.exit(main())
