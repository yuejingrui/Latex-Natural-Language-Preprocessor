#!/usr/bin/env python3
"""Build scan_window-compatible windows from the LLM-direct assembly.

    python3 build_windows.py --edges edges.jsonl --run DIR --out context_windows.jsonl

Groups the assembled candidate edges by proposition: each window carries the
proposition statement (A) and its candidate setting sentences, ready for
scan_window.py to judge premise/notation/reference/unrelated.
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import re


def load_jsonl(path, default):
    if not os.path.exists(path):
        return default
    opener = gzip.open if path.endswith(".gz") else open
    out = []
    with opener(path, "rt", encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                out.append(json.loads(line))
    return out


def load_formulas(run):
    path = os.path.join(run, "formulas.json")
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    return {f.get("id"): f for f in data if isinstance(f, dict)}


def expand(text, fmap):
    if not fmap:
        return text
    return re.sub(r"MATH\d+",
                  lambda m: (fmap.get(m.group(0)) or {}).get("expanded")
                  or m.group(0), text)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--edges", required=True)
    ap.add_argument("--definitions", default=None)
    ap.add_argument("--run", required=True)
    ap.add_argument("--out", default="context_windows.jsonl")
    ap.add_argument("--paper", default=None)
    a = ap.parse_args(argv)
    run = a.run
    paper = a.paper or os.path.basename(os.path.normpath(run))
    props = {p["id"]: p for p in load_jsonl(os.path.join(run, "selection.jsonl"), [])}
    sents = {s["sid"]: s for s in load_jsonl(os.path.join(run, "sentences.jsonl"), [])}
    fmap = load_formulas(run)

    def prop_sids(p):
        sids = []
        for x in (p.get("sentences") or []):
            if isinstance(x, dict) and x.get("sid"):
                sids.append(x["sid"])
        for it in (p.get("items") or []):
            if isinstance(it, dict):
                for sid in (it.get("sids") or []):
                    sids.append(sid)
        return sids

    node_sids = {}
    for pid, p in props.items():
        sids = [x.get("sid") for x in (p.get("sentences") or []) if x.get("sid")]
        for it in (p.get("items") or []):
            sids.extend(it.get("sids") or [])
        node_sids["prop:" + pid] = sids

    def prop_text(pid):
        p = props.get(pid)
        if not p:
            return ""
        return " ".join((sents.get(s) or {}).get("text") or ""
                        for s in prop_sids(p))

    edges = [json.loads(l) for l in open(a.edges, encoding="utf-8") if l.strip()]
    by_prop = {}
    for e in edges:
        by_prop.setdefault(e["from"], []).append(e)

    # optional definitions: include a definition sentence as a candidate when its
    # text shares a symbol with A (a cheap use-matching hook)
    defs = []
    if a.definitions and os.path.exists(a.definitions):
        defs = [json.loads(l) for l in open(a.definitions, encoding="utf-8")
                if l.strip()]

    def formulas_of(text):
        syms = set()
        for m in re.finditer(r"MATH\d+", text or ""):
            f = fmap.get(m.group(0))
            exp = (f or {}).get("expanded")
            if exp:
                syms.add(exp.strip())
        return syms

    windows = []
    for prop, es in sorted(by_prop.items()):
        pid = prop[5:] if prop.startswith("prop:") else prop
        raw_a = prop_text(pid)
        atext = expand(raw_a, fmap)
        seen = {}
        for e in es:
            to = e["to"]
            if to.startswith("sent:"):
                candidates = [to[len("sent:"):]]
            elif to in node_sids:
                # ref edge to a theorem node: use that node's sentences
                candidates = [x for x in node_sids[to] if x in sents][:1]
            else:
                candidates = [to]
            for sid in candidates:
                if sid in sents:
                    seen[sid] = e
        items = []
        for sid, e in seen.items():
            items.append({"node": e["to"], "sid": sid,
                          "kind": "%s:%s" % (e["kind"], e.get("scope", "")),
                          "text": (sents[sid].get("text") or "")})
        # definitions whose expanded symbols overlap A's symbols
        a_syms = formulas_of(raw_a)
        added = set()
        for d in defs:
            dsid = d.get("sid")
            if not dsid or dsid in seen or dsid in added:
                continue
            if formulas_of(d.get("text") or "") & a_syms:
                items.append({"node": "def:" + dsid, "sid": dsid,
                              "kind": "definition:" + d.get("type", ""),
                              "text": d.get("text") or ""})
                added.add(dsid)
        windows.append({"paper": paper, "prop": prop, "a_text": atext,
                        "items": items})
    with open(a.out, "w", encoding="utf-8") as fh:
        for w in windows:
            fh.write(json.dumps(w, ensure_ascii=False) + "\n")
    print("%d windows -> %s" % (len(windows), a.out))
    return 0


if __name__ == "__main__":
    main()
