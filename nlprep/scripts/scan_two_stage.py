#!/usr/bin/env python3
"""Two-stage check: first ask "is there a dependency?", then ask which kind.

    python3 scan_two_stage.py --windows context_windows.jsonl --answer --out two_stage.jsonl

Stage 1 is a cheap binary screen; only the surviving candidates reach the
five-way type question in stage 2.  Output has the same shape as scan_window's,
so edge_metrics.py reads it unchanged.  This is a branch: the proven brief check
in scan_window.py is untouched.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import os
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pending_names as P  # noqa: E402
import scan_window as S  # noqa: E402

SYS_KEEP = ("You read a mathematical statement A and a list of candidate contexts.  "
            "For each candidate decide whether A has any semantic dependence on it: "
            "true if A uses an assumption, convention, definition, notation or "
            "result stated in the candidate; false if the candidate is only "
            "mentioned, compared, or unrelated.  Judge each candidate alone.\n"
            "Answer JSON only: {\"answers\":[{\"index\":<number>,"
            "\"keep\":true|false}]}")
SYS_TYPE = ("You read a mathematical statement A and a candidate context it depends "
            "on.  Say which kind of dependence:\n"
            "premise = A uses an assumption or convention stated in the candidate.\n"
            "notation = A uses a notation or definition introduced in the candidate.\n"
            "both = A uses an assumption and a notation from the candidate.\n"
            "reference = the candidate is only mentioned or pointed to.\n"
            "Answer JSON only: {\"answers\":[{\"index\":<number>,"
            "\"decision\":\"premise|notation|both|reference\"}]}")


def call_retry(cfg, prompt, system, tries=3, timeout=240):
    """Call the model, retrying timeouts and transient failures."""
    import time
    last = None
    for attempt in range(tries):
        try:
            return P.call_model(cfg, prompt, timeout=timeout, system=system)
        except Exception as exc:                       # noqa: BLE001
            last = exc
            time.sleep(2 * (attempt + 1))
    raise last


def stage1_prompt(w, items, offset):
    lines = [SYS_KEEP, "", "A:", w.get("a_text") or "", "", "candidates:"]
    for i, it in enumerate(items):
        lines.append("%d. [%s] %s" % (offset + i, it.get("kind"),
                                      it.get("text")))
    return "\n".join(lines)


def stage2_prompt(w, items, offset):
    lines = [SYS_TYPE, "", "A:", w.get("a_text") or "", "", "candidates:"]
    for i, it in enumerate(items):
        lines.append("%d. [%s] %s" % (offset + i, it.get("kind"),
                                      it.get("text")))
    return "\n".join(lines)


def parse_keep(text, items, offset):
    got = P._json_from(text) or {}
    out = {}
    for a in got.get("answers") or []:
        try:
            idx = int(a.get("index")) - offset
        except (TypeError, ValueError):
            continue
        if 0 <= idx < len(items):
            out[offset + idx] = bool(a.get("keep"))
    return out


def parse_type(text, items, offset):
    got = P._json_from(text) or {}
    out = {}
    for a in got.get("answers") or []:
        try:
            idx = int(a.get("index")) - offset
        except (TypeError, ValueError):
            continue
        if not (0 <= idx < len(items)):
            continue
        dec = str(a.get("decision") or "").strip()
        if dec not in ("premise", "notation", "both", "reference"):
            continue
        out[offset + idx] = dec
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--windows", required=True)
    ap.add_argument("--answer", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--chunk", type=int, default=8)
    ap.add_argument("--backend", default=None)
    ap.add_argument("--model", default=None)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--out", default="two_stage.jsonl")
    a = ap.parse_args(argv)
    wins = [json.loads(l) for l in open(a.windows, encoding="utf-8") if l.strip()]
    print("%d windows" % len(wins), flush=True)
    if a.dry_run:
        w = wins[0]
        print(stage1_prompt(w, w["items"][:a.chunk], 0)[:1200])
        return 0
    if not a.answer:
        return 0
    cfg = P.backend_config(a.backend)
    if a.model:
        cfg["model"] = a.model
    print("backend %s model %s" % (cfg["backend"], cfg["model"]), flush=True)

    import gzip
    import re

    def expand(text, fmap):
        if not fmap:
            return text
        return re.sub(r"MATH\d+",
                      lambda m: (fmap.get(m.group(0)) or {}).get("expanded")
                      or m.group(0), text or "")
    fmap_cache = {}
    for w in wins:
        pid = w.get("paper") or ""
        if pid not in fmap_cache:
            fmap_cache[pid] = S.load_formulas(pid, os.path.expanduser("~/nlprep-data/symruns"))
        fm = fmap_cache[pid]
        if fm:
            w["a_text"] = expand(w.get("a_text") or "", fm)
            for it in w["items"]:
                it["text"] = expand(it.get("text") or "", fm)

    def screen(w):
        keeps = {}
        items = w["items"]
        for start in range(0, len(items), a.chunk):
            sub = items[start:start + a.chunk]
            try:
                text = call_retry(cfg, stage1_prompt(w, sub, start), SYS_KEEP)
            except Exception as exc:                   # noqa: BLE001
                return w, "stage1 %r" % (exc,)
            keeps.update(parse_keep(text, sub, start))
        return w, keeps

    results = []
    with cf.ThreadPoolExecutor(max_workers=a.workers) as pool:
        for fut in cf.as_completed([pool.submit(screen, w) for w in wins]):
            w, keeps = fut.result()
            if isinstance(keeps, str):
                print("  %s failed: %s" % (w.get("prop"), keeps), flush=True)
                continue
            kept = [it for i, it in enumerate(w["items"]) if keeps.get(i)]
            results.append((w, kept))
    total_kept = sum(len(k) for _, k in results)
    print("stage1 kept %d of %d candidates" % (total_kept,
                                               sum(len(w["items"]) for w in wins)),
          flush=True)

    def classify(pair):
        w, kept = pair
        rows = []
        for start in range(0, len(kept), a.chunk):
            sub = kept[start:start + a.chunk]
            try:
                text = call_retry(cfg, stage2_prompt(w, sub, start), SYS_TYPE)
            except Exception as exc:                   # noqa: BLE001
                return w, "stage2 %r" % (exc,)
            got = parse_type(text, sub, start)
            for i, it in enumerate(sub):
                dec = got.get(start + i)
                if not dec:
                    continue
                decision = "premise" if dec == "both" else dec
                rows.append({"paper": w["paper"], "prop": w["prop"],
                             "node": it.get("node"), "sid": it.get("sid"),
                             "kind": it.get("kind"), "decision": decision})
        return w, rows

    out = []
    with cf.ThreadPoolExecutor(max_workers=a.workers) as pool:
        for fut in cf.as_completed([pool.submit(classify, p) for p in results]):
            w, rows = fut.result()
            if isinstance(rows, str):
                print("  %s failed: %s" % (w.get("prop"), rows), flush=True)
                continue
            out.extend(rows)
    with open(a.out, "w", encoding="utf-8") as fh:
        for r in out:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    from collections import Counter
    print("answers", len(out), "->", a.out)
    print("decisions", dict(Counter(r["decision"] for r in out)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
