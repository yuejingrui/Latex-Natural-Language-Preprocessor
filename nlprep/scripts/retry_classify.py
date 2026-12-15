#!/usr/bin/env python3
"""Re-classify the sentences a batched classify request left unanswered.

    python3 retry_classify.py --papers LIST --classes classes.jsonl --answer

The model sometimes returns fewer answers than the batch asked for, so a few
sentences never get a what/scope.  This pass classifies only those and appends.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import llm_direct as L  # noqa: E402
import pending_names as P  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--papers", required=True)
    ap.add_argument("--classes", required=True)
    ap.add_argument("--answer", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--sents-root", default=os.path.expanduser("~/nlprep-data/symruns"))
    ap.add_argument("--formulas-root", default=os.path.expanduser("~/nlprep-data/symruns"))
    ap.add_argument("--selection-root", default=os.path.expanduser("~/nlprep-data/symruns"))
    ap.add_argument("--backend", default=None)
    ap.add_argument("--model", default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    out = a.out or a.classes

    done = set()
    for line in open(a.classes, encoding="utf-8"):
        if line.strip():
            done.add((json.loads(line)["paper"], json.loads(line)["sid"]))

    items = []
    for paper in [l.strip() for l in open(a.papers, encoding="utf-8") if l.strip()]:
        sents = L.load_sents(paper, a.sents_root)
        fmap = L.load_formulas(paper, a.formulas_root)
        for s in sents:
            if (paper, s["sid"]) in done:
                continue
            items.append({"id": "%s::%s" % (paper, s["sid"]),
                          "paper": paper, "sid": s["sid"],
                          "section": s.get("section") or "",
                          "text": L.cut(L.expand(s.get("text") or "", fmap))})
    print("%d unclassified sentences" % len(items), flush=True)
    if not items:
        return 0
    if a.dry_run:
        print(L.prompt_for(items)[:1200])
        return 0
    if not a.answer:
        return 0
    cfg = P.backend_config(a.backend)
    if a.model:
        cfg["model"] = a.model

    def ask(batch):
        try:
            text = P.call_model(cfg, L.prompt_for(batch), timeout=240,
                                system=L.SYS)
        except Exception as exc:                       # noqa: BLE001
            return batch, "error %r" % (exc,)
        return batch, L.parse(text, batch)

    batches = [items[i:i + 6] for i in range(0, len(items), 6)]
    added = 0
    with open(out, "a", encoding="utf-8") as fh:
        with cf.ThreadPoolExecutor(max_workers=4) as pool:
            for fut in cf.as_completed([pool.submit(ask, b) for b in batches]):
                batch, got = fut.result()
                if isinstance(got, str):
                    print("  batch failed:", got, flush=True)
                    continue
                for ident, val in got.items():
                    src = next(it for it in batch if it["id"] == ident)
                    fh.write(json.dumps({"paper": src["paper"],
                                         "sid": src["sid"],
                                         "section": src.get("section") or "",
                                         **val}, ensure_ascii=False) + "\n")
                    added += 1
                fh.flush()
    print("added %d classifications -> %s" % (added, out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
