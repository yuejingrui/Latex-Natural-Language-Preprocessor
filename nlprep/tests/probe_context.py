#!/usr/bin/env python3
"""Probe assemble_context.py on a synthetic paper."""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "scripts", "assemble_context.py")
FAILED = []


def check(label, ok, detail=""):
    print("%-58s %s" % (label, "green" if ok else "RED"))
    if not ok:
        FAILED.append(label)
        if detail:
            print("   ", detail)


def run(root, papers, extra=None, k=1):
    cmd = [sys.executable, SCRIPT, "--papers", papers, "--graph-root", root,
           "--sents-root", root, "--k", str(k), "--out",
           os.path.join(root, "win.jsonl")]
    if extra:
        cmd += ["--edge-answers", extra]
    subprocess.run(cmd, check=True, capture_output=True, text=True)
    return [json.loads(l) for l in open(os.path.join(root, "win.jsonl"),
                                        encoding="utf-8") if l.strip()]


def main():
    d = tempfile.mkdtemp(prefix="ctx-")
    paper = "t"
    os.makedirs(os.path.join(d, paper))
    with open(os.path.join(d, paper, "sentences.jsonl"), "w", encoding="utf-8") as fh:
        for sid, unit, sec, text in (
                ("s1", "prose#n0", "Intro", "Throughout all groups are finite."),
                ("s2", "thm:p1", "Intro", "Every smooth morphism is flat."),
                ("s3", "prose#n1", "Intro", "A morphism is smooth if ...")):
            fh.write(json.dumps({"sid": sid, "unit": unit, "section": sec,
                                 "text": text}) + "\n")
    with open(os.path.join(d, paper, "graph.jsonl"), "w", encoding="utf-8") as fh:
        nodes = [("prop:p1", "prop", "Intro", ["s2"]),
                 ("prose:n0", "prose", "Intro", ["s1"]),
                 ("prose:n1", "prose", "Intro", ["s3"])]
        for node, origin, sec, sids in nodes:
            fh.write(json.dumps({"type": "node", "node": node, "origin": origin,
                                 "section": sec, "sids": sids}) + "\n")
        for e in (("prop:p1", "prose:n1", "ref", {"sid": "s3"}),
                  ("prop:p1", "prose:n0", "term", {"sid": "s1"})):
            fh.write(json.dumps({"type": "edge", "from": e[0], "to": e[1],
                                 "kind": e[2], "evidence": e[3]}) + "\n")
    papers = os.path.join(d, "papers.txt")
    open(papers, "w").write(paper + "\n")

    rows = run(d, papers, k=1)
    w = [x for x in rows if x["prop"] == "prop:p1"][0]
    check("k=1 keeps only the ref item",
          len(w["items"]) == 1 and w["items"][0]["kind"] == "ref",
          json.dumps(w["items"]))
    check("the term item is truncated, not kept",
          any(x["kind"] == "term" for x in w["truncated"]),
          json.dumps(w["truncated"]))

    ans = os.path.join(d, "answers.jsonl")
    with open(ans, "w", encoding="utf-8") as fh:
        fh.write(json.dumps({"from": "prop:p1", "to": "prose:n1", "kind": "ref",
                             "decision": "premise"}) + "\n")
        fh.write(json.dumps({"from": "prop:p1", "to": "prose:n0", "kind": "term",
                             "decision": "unrelated"}) + "\n")
    rows = run(d, papers, extra=ans, k=3)
    w = [x for x in rows if x["prop"] == "prop:p1"][0]
    check("a premise decision overrides the kind weight",
          w["items"][0]["kind"] == "premise", json.dumps(w["items"]))
    check("an unrelated edge is dropped entirely",
          not any(x["kind"] == "term" for x in w["items"])
          and not any(x["kind"] == "term" for x in w["truncated"]),
          json.dumps(w))
    if FAILED:
        print("RED:", FAILED)
        return 1
    print("probe_context: all green")
    return 0


if __name__ == "__main__":
    sys.exit(main())
