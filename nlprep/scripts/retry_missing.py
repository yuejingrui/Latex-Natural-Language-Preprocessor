#!/usr/bin/env python3
"""Re-ask the window items the model left unanswered.

    python3 retry_missing.py --windows W --answers A --answer --out A

A chunked request sometimes returns fewer answers than it was given.  This pass
finds every (paper, prop, sid) item still missing, asks only those in small
chunks, and appends the new answers to the same file.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pending_names as P  # noqa: E402
import scan_window as S  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--windows", required=True)
    ap.add_argument("--answers", required=True)
    ap.add_argument("--answer", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--chunk", type=int, default=6)
    ap.add_argument("--backend", default=None)
    ap.add_argument("--model", default=None)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    out = a.out or a.answers

    wins = [json.loads(l) for l in open(a.windows, encoding="utf-8") if l.strip()]
    answered = set()
    if os.path.exists(a.answers):
        for line in open(a.answers, encoding="utf-8"):
            if line.strip():
                r = json.loads(line)
                answered.add((r["paper"], r["prop"], r["sid"]))

    tasks = []
    for w in wins:
        miss = [it for it in w["items"]
                if (w["paper"], w["prop"], it["sid"]) not in answered]
        for i in range(0, len(miss), a.chunk):
            tasks.append(dict(w, items=miss[i:i + a.chunk]))
    total = sum(len(t["items"]) for t in tasks)
    print("%d missing items in %d chunks" % (total, len(tasks)), flush=True)
    if not tasks:
        return 0
    if a.dry_run:
        print(S.prompt_for(tasks[0], True)[:1200])
        return 0
    if not a.answer:
        return 0

    cfg = P.backend_config(a.backend)
    if a.model:
        cfg["model"] = a.model
    print("backend %s model %s" % (cfg["backend"], cfg["model"]), flush=True)

    def ask(w):
        try:
            text = P.call_model(cfg, S.prompt_for(w, True), timeout=240,
                                system=S.SYS_BRIEF)
        except Exception as exc:                       # noqa: BLE001
            return w, "error %r" % (exc,)
        return w, S.parse(text, w, True)

    added = 0
    with open(out, "a", encoding="utf-8") as fh:
        with cf.ThreadPoolExecutor(max_workers=a.workers) as pool:
            for fut in cf.as_completed([pool.submit(ask, t) for t in tasks]):
                w, rows = fut.result()
                if isinstance(rows, str):
                    print("  chunk failed:", rows, flush=True)
                    continue
                for r in rows:
                    fh.write(json.dumps({"paper": w["paper"], "prop": w["prop"],
                                         **r}, ensure_ascii=False) + "\n")
                    added += 1
                fh.flush()
    print("added %d answers -> %s" % (added, out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
