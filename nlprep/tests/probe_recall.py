#!/usr/bin/env python3
"""Probe edge_recall.py on a synthetic graph with known annotations."""
import csv
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
GRAPH = os.path.join(HERE, "..", "scripts", "doc_graph.py")
RECALL = os.path.join(HERE, "..", "scripts", "edge_recall.py")
FAILED = []


def check(label, ok, detail=""):
    print("%-58s %s" % (label, "green" if ok else "RED"))
    if not ok:
        FAILED.append(label)
        if detail:
            print("   ", detail)


def write(path, rows):
    with open(path, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


def main():
    d = tempfile.mkdtemp(prefix="recall-")
    paper = os.path.basename(d)
    sents = []
    for sid, text, env, unit, sec in (
            ("s1", "Let MATH1 be a group.", "theorem", "thm:a", "Intro"),
            ("s2", "Then MATH1 is smooth.", "theorem", "thm:a", "Intro"),
            ("s3", "Throughout, all groups are finite.", "prose", "prose#0", "Intro"),
            ("s4", "We fix MATH2.", "prose", "prose#0", "Intro"),
            ("s5", "As in REF3, MATH2 holds.", "prose", "prose#1", "Intro"),
            ("s6", "See the previous result.", "prose", "prose#1", "Intro")):
        sents.append({"sid": sid, "text": text, "env": env, "unit": unit,
                      "section": sec, "formulas": [w for w in ("MATH1", "MATH2",
                                                              "REF3")
                                                   if w in text]})
    write(os.path.join(d, "sentences.jsonl"), sents)
    write(os.path.join(d, "selection.jsonl"),
          [{"paper": "t", "id": "a", "section": "Intro", "sentences":
            [{"sid": "s1"}, {"sid": "s2"}], "carried": [], "conventions":
            [{"sid": "s3"}], "context": [{"sid": "s4"}], "flags": {}},
           {"paper": "t", "id": "b", "section": "Intro", "sentences":
            [{"sid": "s6"}], "carried": [], "conventions": [], "context": [],
            "flags": {}}])
    write(os.path.join(d, "selection_prose.jsonl"),
          [{"paper": "t", "unit": "prose#0", "node": "prose:prose#0",
            "origin": "prose", "section": "Intro", "sids": ["s3", "s4"]},
           {"paper": "t", "unit": "prose#1", "node": "prose:prose#1",
            "origin": "prose", "section": "Intro", "sids": ["s5", "s6"]}])
    json.dump([{"id": "MATH1", "expanded": "x"},
               {"id": "MATH2", "expanded": "y"},
               {"id": "REF3", "ref_target": "b"}],
              open(os.path.join(d, "formulas.json"), "w"))
    subprocess.run([sys.executable, GRAPH, "--run", d,
                    "--out", os.path.join(d, "graph.jsonl")], check=True,
                   capture_output=True)
    ann = os.path.join(d, "ann.csv")
    with open(ann, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["paper", "prop", "sid", "what", "quote_a", "quote_b"])
        w.writerow([paper, "prop:a", "s3", "convention", "q", "q"])
        w.writerow([paper, "prop:a", "s5", "assumption", "q", "q"])
        w.writerow([paper, "prop:a", "s1", "definition", "q", "q"])
    out = os.path.join(d, "recall.json")
    r = subprocess.run([sys.executable, RECALL, "--annotations", ann,
                        "--graphs", os.path.dirname(d), "--out", out],
                       capture_output=True, text=True)
    check("edge_recall exits 0", r.returncode == 0, r.stderr[-300:])
    s = json.load(open(out, encoding="utf-8"))
    check("annotation count is 3", s["annotations"] == 3, str(s["annotations"]))
    check("one annotation is linked directly", s["direct"] == 1, str(s["direct"]))
    check("two are missed (cross-node absent / own node)",
          s["missed"] == 2, str(s["missed"]))
    check("direct recall is 1/3", s["direct_recall"] == 0.333, str(s["direct_recall"]))
    check("convention contributed the direct hit",
          s["kinds"]["convention"]["matched"] == 1, json.dumps(s["kinds"]))
    check("convention and context both reach the node, neither is sole",
          s["kinds"]["convention"]["sole"] == 0
          and s["kinds"]["context"]["sole"] == 0
          and s["kinds"]["context"]["matched"] == 1, json.dumps(s["kinds"]))
    check("no-fallback recall counts the convention hit",
          s["recall_without_fallback"] == 0.333, str(s["recall_without_fallback"]))
    if FAILED:
        print("RED:", FAILED)
        return 1
    print("probe_recall: all green")
    return 0


if __name__ == "__main__":
    sys.exit(main())
