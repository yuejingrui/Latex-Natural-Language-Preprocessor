#!/usr/bin/env python3
"""Edge-level metrics against the human ground truth, with class imbalance.

Reports edge precision / recall / F1 (against premise+notation kept decisions),
and CompleteRecall: the share of propositions whose whole true dependency set is
recovered.  Accuracy is printed only to show why it is not the metric here.
"""
import argparse
import json
import os

GT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "nlprep", "out", "edge-survey", "ground-truth-2103.00377.jsonl")
RUN = os.path.expanduser("~/nlprep-data/one/2103.00377")


def norm_prop(p):
    while p.startswith("prop:"):
        p = p[len("prop:"):]
    return p


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--answers", required=True)
    ap.add_argument("--classes", default="")
    ap.add_argument("--keep", choices=("premise", "premise+notation"),
                    default="premise")
    a = ap.parse_args()

    props = {p["id"]: p for p in
             [json.loads(l) for l in open(RUN + "/selection.jsonl",
                                          encoding="utf-8") if l.strip()]}
    node_sids = {}
    for pid, p in props.items():
        sids = [x.get("sid") for x in (p.get("sentences") or []) if x.get("sid")]
        for it in (p.get("items") or []):
            sids.extend(it.get("sids") or [])
        node_sids["prop:" + pid] = sids

    gt = [json.loads(l) for l in open(GT, encoding="utf-8")]
    true_edges = {}
    true_table = {}
    for r in gt:
        key = (norm_prop(r["prop"]), r["sid"])
        if r["verdict"] == "y":
            true_edges[key] = r["where"]
        elif r["where"] == "定义表":
            true_table[key] = True

    kept = set()
    predicted = set()
    for line in open(a.answers, encoding="utf-8"):
        if not line.strip():
            continue
        r = json.loads(line)
        dec = r.get("decision")
        key = (norm_prop(r["prop"]), r["sid"])
        predicted.add(key)
        if dec == "premise" or (a.keep == "premise+notation"
                                and dec == "notation"):
            kept.add(key)

    classes = {}
    if a.classes and os.path.exists(a.classes):
        for line in open(a.classes, encoding="utf-8"):
            if line.strip():
                r = json.loads(line)
                classes[r["sid"]] = r
    # table hits come from the table classifier too
    table_hit = {k for k in true_table
                 if k in kept or (classes.get(k[1], {}).get("what")
                                  in ("definition", "notation"))}

    tp = len(kept & set(true_edges))
    fp = len(kept - set(true_edges))
    fn = len(set(true_edges) - kept)
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    print("=== edge level (%s) ===" % a.keep)
    print("true edges %d | kept %d | tp %d fp %d fn %d"
          % (len(true_edges), len(kept), tp, fp, fn))
    print("precision %.1f%%  recall %.1f%%  f1 %.1f%%"
          % (100 * prec, 100 * rec, 100 * f1))
    print("table recall %d/%d = %.1f%%"
          % (len(table_hit), len(true_table),
             100.0 * len(table_hit) / len(true_table)))
    acc = (tp + table_hit.__len__()) / (len(true_edges) + len(true_table))
    print("(accuracy would be %.1f%% if judging both; not the metric)"
          % (100 * acc))

    # CompleteRecall: per proposition, does the kept set cover all its true edges
    by_prop = {}
    for r in gt:
        if r["verdict"] != "y":
            continue
        by_prop.setdefault(norm_prop(r["prop"]), set()).add(r["sid"])
    complete = 0
    for prop, sids in by_prop.items():
        if all((prop, s) in kept for s in sids):
            complete += 1
    print("CompleteRecall %d/%d = %.1f%%"
          % (complete, len(by_prop), 100.0 * complete / len(by_prop)))


if __name__ == "__main__":
    main()
