#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Audit every paper's displays: D9 (empty) and D10 (prose inside).

    python3 audit_displays.py --jobs 16 -o nlprep/out/corpus-audit

For each paper it runs normalize + latex2nl only (no lexicon, no roles, no model)
and records every display that is empty, holds a nested `$`, or reads like prose.
The empty ones are classified from the **source**: an env whose body is only a
label/tag is an author-written empty formula; a body holding tabular, graphics or a
drawing is dropped by design; anything else is a candidate misplacement.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from typing import Dict, List, Optional

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import latex2nl as L  # noqa: E402
import normalize as N  # noqa: E402

PROSE_RUN = re.compile(r"(?:[A-Za-z]{2,}\s+){3,}")
GRAPHIC = re.compile(r"tabular|includegraphics|tikz|pspicture|xymatrix|xy\b|"
                     r"picture|pgfpicture", re.I)


def _root_tex(folder: str) -> Optional[str]:
    # manifest.tsv names the root (some papers keep it in a subdirectory)
    man = os.path.join(os.path.dirname(folder), "manifest.tsv")
    pid = os.path.basename(folder)
    if os.path.exists(man):
        with open(man, encoding="utf-8") as fh:
            next(fh)
            for line in fh:
                cols = line.rstrip("\n").split("\t")
                if len(cols) >= 6 and cols[0] == pid:
                    cand = os.path.join(folder, cols[5])
                    if os.path.exists(cand):
                        return cand
                    break
    texes = sorted(glob.glob(os.path.join(folder, "*.tex")))
    if not texes:
        return None
    best, best_score = None, -1
    for f in texes:
        try:
            text = open(f, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        score = (2 if "\\documentclass" in text else 0) + (1 if "\\begin{document}" in text else 0)
        score += len(text) / 1e7        # prefer the largest on a tie
        if score > best_score:
            best, best_score = f, score
    return best


def audit_one(pid: str) -> Dict:
    folder = os.path.join(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "newarticle"), pid)
    tex_path = _root_tex(folder)
    if not tex_path:
        return {"paper": pid, "error": "no .tex"}
    try:
        tex = N.read_source(tex_path)
        norm = N.Normalizer(paper=pid).normalize(tex)
        conv = L.LatexToNL()
        conv.canonical = True
        doc = conv.convert(norm)
    except Exception as exc:                      # noqa: BLE001 - one paper must not stop the run
        return {"paper": pid, "error": "%s: %s" % (type(exc).__name__, exc)[:200]}

    out = {"paper": pid, "sentences": len(doc["sentences"]),
           "formulas": len(doc["formulas"]), "empty": 0, "dollar": 0,
           "prose": 0, "kinds": []}
    for f in doc["formulas"]:
        if f.get("kind") != "display":
            continue
        exp = (f.get("expanded") or "").strip()
        raw = (f.get("raw") or "").strip()
        if not exp:
            out["empty"] += 1
            body = re.sub(r"\\(?:label|taglabel|tag)\s*\{[^}]*\}", " ", raw).strip()
            if not body:
                cls = "a_label_only"
            elif GRAPHIC.search(body):
                cls = "b_graphic"
            else:
                cls = "c_other"
            out["kinds"].append({"id": f["id"], "class": cls,
                                 "raw": raw[:160]})
        if "$" in exp:
            out["dollar"] += 1
        if PROSE_RUN.search(exp):
            out["prose"] += 1
            out["kinds"].append({"id": f["id"], "class": "d_prose",
                                 "raw": exp[:200]})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--jobs", type=int, default=16)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("-o", "--out", default="nlprep/out/corpus-audit")
    a = ap.parse_args(argv)

    papers = sorted(os.path.basename(p.rstrip("/"))
                    for p in glob.glob(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "newarticle", "*")))
    if a.limit:
        papers = papers[:a.limit]
    results: List[Dict] = []
    with ProcessPoolExecutor(max_workers=a.jobs) as pool:
        for res in pool.map(audit_one, papers, chunksize=8):
            results.append(res)

    os.makedirs(a.out, exist_ok=True)
    empty_classes = {"a_label_only": 0, "b_graphic": 0, "c_other": 0}
    with open(os.path.join(a.out, "displays.jsonl"), "w", encoding="utf-8") as fh:
        for res in results:
            if res.get("error"):
                continue
            for k in res["kinds"]:
                if k["class"] in empty_classes:
                    empty_classes[k["class"]] += 1
                fh.write(json.dumps({"paper": res["paper"], **k},
                                    ensure_ascii=False) + "\n")
    summary = {
        "papers": len(results),
        "errors": [r for r in results if r.get("error")][:20],
        "error_count": sum(1 for r in results if r.get("error")),
        "sentences": sum(r.get("sentences", 0) for r in results),
        "formulas": sum(r.get("formulas", 0) for r in results),
        "empty_displays": sum(r.get("empty", 0) for r in results),
        "empty_classes": empty_classes,
        "displays_with_dollar": sum(r.get("dollar", 0) for r in results),
        "displays_like_prose": sum(r.get("prose", 0) for r in results),
    }
    with open(os.path.join(a.out, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=1)
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
