#!/usr/bin/env python3
"""Probe doc_graph.py on a synthetic run: nodes, edge kinds, endpoints."""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "scripts", "doc_graph.py")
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
    d = tempfile.mkdtemp(prefix="graph-")
    sents = []
    for sid, text, env, unit, sec in (
            ("s1", "Let MATH1 be a group.", "theorem", "thm:a", "Intro"),
            ("s2", "Then MATH1 is smooth.", "theorem", "thm:a", "Intro"),
            ("s3", "Throughout, all groups are finite.", "prose", "prose#0",
             "Intro"),
            ("s4", "We fix MATH2.", "prose", "prose#0", "Intro"),
            ("s5", "As in REF3, MATH2 holds.", "prose", "prose#1", "Intro"),
            ("s6", "See the previous result.", "prose", "prose#1", "Intro"),
            ("s7", "A remark about MATH2.", "remark", "rem:1", "Intro")):
        sents.append({"sid": sid, "text": text, "env": env, "unit": unit,
                      "section": sec, "formulas": [w for w in ("MATH1", "MATH2",
                                                              "REF3")
                                                   if w in text]})
    write(os.path.join(d, "sentences.jsonl"), sents)
    props = [{"paper": "t", "id": "a", "section": "Intro", "purpose": "assertion",
              "sentences": [{"sid": "s1"}, {"sid": "s2"}],
              "carried": [{"target": "b", "kind": "unit", "sids": ["s5"],
                           "ref": "REF3"}],
              "conventions": [{"sid": "s3", "why": "rule"}],
              "context": [{"sid": "s4"}],
              "flags": {"restated_by": "b"}},
             {"paper": "t", "id": "b", "section": "Intro", "purpose": "assertion",
              "sentences": [{"sid": "s6"}], "carried": [], "conventions": [],
              "context": [], "flags": {}}]
    write(os.path.join(d, "selection.jsonl"), props)
    write(os.path.join(d, "selection_prose.jsonl"),
          [{"paper": "t", "unit": "prose#0", "node": "prose:prose#0",
            "origin": "prose", "section": "Intro", "sids": ["s3", "s4"]},
           {"paper": "t", "unit": "prose#1", "node": "prose:prose#1",
            "origin": "prose", "section": "Intro", "sids": ["s5", "s6"]}])
    json.dump([{"id": "MATH1", "expanded": "x"},
               {"id": "MATH2", "expanded": "y"},
               {"id": "REF3", "ref_target": "b"}],
              open(os.path.join(d, "formulas.json"), "w"))
    out = os.path.join(d, "graph.jsonl")
    r = subprocess.run([sys.executable, SCRIPT, "--run", d, "--out", out],
                       capture_output=True, text=True)
    check("doc_graph exits 0", r.returncode == 0, r.stderr[-300:])
    rows = [json.loads(l) for l in open(out, encoding="utf-8") if l.strip()]
    nodes = [x for x in rows if x["type"] == "node"]
    edges = [x for x in rows if x["type"] == "edge"]
    ids = {n["node"] for n in nodes}
    check("all edge endpoints are nodes",
          all(e["from"] in ids and e["to"] in ids for e in edges), "bad endpoint")
    kinds = {e["kind"] for e in edges}
    known = {"ref", "convention", "context", "restates", "symbol", "anaphora",
             "position", "handnum", "assume-label", "in-section",
             "proof-notation", "symbol-near", "table", "external",
             "section-ref", "title", "term", "setting"}
    check("every edge kind is known", kinds <= known, str(kinds))
    check("all edges are candidates",
          all(e["status"] == "candidate" for e in edges))
    pairs = {(e["from"], e["to"], e["kind"]) for e in edges}
    check("carried reference becomes a ref edge",
          ("prop:a", "prop:b", "ref") in pairs)
    check("prose REFn resolves to the target",
          ("prose:prose#1", "prop:b", "ref") in pairs)
    check("convention becomes an edge",
          any(e["kind"] == "convention" and e["from"] == "prop:a" for e in edges))
    check("context becomes an edge",
          any(e["kind"] == "context" and e["from"] == "prop:a" for e in edges))
    check("restated_by becomes a restates edge",
          ("prop:a", "prop:b", "restates") in pairs)
    check("a remark unit becomes a node",
          any(n["origin"] == "note" for n in nodes))
    check("position edges exist within a section",
          any(e["kind"] == "position" for e in edges))
    check("duplicate edges are removed",
          len(pairs) == len(edges) - 0, "dupes")
    if FAILED:
        print("RED:", FAILED)
        return 1
    print("probe_graph: all green")
    return 0


if __name__ == "__main__":
    sys.exit(main())
