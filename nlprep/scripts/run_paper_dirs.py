#!/usr/bin/env python3
"""Run the NL pipeline (normalize -> latex2nl -> selection -> doc_graph) over a
directory of papers.

    python3 run_corpus.py --tex-root ~/fp-tex --out-root ~/fp-runs --workers 8

Each paper is a directory under --tex-root that holds at least one .tex file.
Output for paper <id>:

    <out-root>/<id>/sentences.jsonl   formulas.json   selection.jsonl ...
    <out-root>/<id>.graph.jsonl

A paper is skipped when <out-root>/<id>.graph.jsonl already exists (resume).
"""

import argparse
import os
import shutil
import subprocess
import sys
import threading
import json
import time

STATUS = "_status.jsonl"

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
NL_PREP = os.path.join(REPO, "nlprep", "nlprep.sh")


def pick_tex(folder):
    """The most likely main .tex: the one with \\documentclass, else the largest."""
    best, best_size = None, -1
    for root, _, files in os.walk(folder):
        for f in files:
            if not f.endswith(".tex"):
                continue
            p = os.path.join(root, f)
            try:
                head = open(p, encoding="utf-8", errors="replace").read(4000)
            except OSError:
                continue
            if "\\documentclass" in head:
                return p
            size = os.path.getsize(p)
            if size > best_size:
                best, best_size = p, size
    return best


def run_paper(pid, tex_root, out_root, timeout, build_graph=True):
    src = os.path.join(tex_root, pid)
    out = os.path.join(out_root, pid)
    # inside the run dir: doc_graph writes definitions.jsonl next to the graph
    graph = os.path.join(out, "graph.jsonl")
    if not build_graph:
        # resume on the split outputs instead of the graph
        if os.path.exists(os.path.join(out, "selection.jsonl")):
            return "skip"
    elif os.path.exists(graph):
        return "skip"
    tex = pick_tex(src)
    if not tex:
        return "notex"
    # Only the steps the graph needs (normalize -> latex2nl -> selection ->
    # doc_graph).  nlprep.sh additionally runs lexicon/roles and the fidelity
    # verifiers, which cost ~35 s per paper and are not needed here.
    try:
        os.makedirs(out, exist_ok=True)
        norm = os.path.join(out, "normalized.tex")
        subprocess.run([sys.executable, os.path.join(HERE, "normalize.py"), tex,
                        "-o", norm,
                        "--stats", os.path.join(out, "normalize-stats.json"),
                        "--issues", os.path.join(out, "issues_normalize.json")],
                       capture_output=True, timeout=timeout)
        if not os.path.exists(norm):
            return "normalize-failed"
        subprocess.run([sys.executable, os.path.join(HERE, "latex2nl.py"), norm,
                        "-o", out,
                        "--issues", os.path.join(out, "issues_latex2nl.json"),
                        "--canonical", "--paper-id", pid],
                       capture_output=True, timeout=timeout)
        if not os.path.exists(os.path.join(out, "sentences.jsonl")):
            return "pipeline-failed"
        subprocess.run([sys.executable, os.path.join(HERE, "selection.py"),
                        "--run", out], capture_output=True, timeout=timeout)
        if build_graph:
            subprocess.run([sys.executable, os.path.join(HERE, "doc_graph.py"),
                            "--run", out, "--out", graph],
                           capture_output=True, timeout=timeout)
            return "ok" if os.path.exists(graph) else "graph-failed"
        return "ok"
    except subprocess.TimeoutExpired:
        return "timeout"
    except Exception:
        return "error"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--tex-root", required=True)
    ap.add_argument("--out-root", required=True)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--status", action="store_true",
                    help="only report the status ledger and exit")
    ap.add_argument("--no-graph", action="store_true",
                    help="stop after selection (do not build candidate edges)")
    a = ap.parse_args(argv)

    if a.status:
        path = os.path.join(a.out_root, STATUS)
        if not os.path.exists(path):
            print("no status ledger at", path)
            return 0
        from collections import Counter
        c = Counter()
        for line in open(path, encoding="utf-8"):
            if line.strip():
                c[json.loads(line)["status"]] += 1
        print("status:", dict(c))
        return 0

    ids = sorted(d for d in os.listdir(a.tex_root)
                 if os.path.isdir(os.path.join(a.tex_root, d)))
    if a.limit:
        ids = ids[:a.limit]
    os.makedirs(a.out_root, exist_ok=True)
    print("papers: %d, workers: %d" % (len(ids), a.workers))

    lock = threading.Lock()
    counts = {}
    queue = list(ids)
    queue.reverse()

    def worker():
        while True:
            with lock:
                if not queue:
                    return
                pid = queue.pop()
            status = run_paper(pid, a.tex_root, a.out_root, a.timeout,
                               build_graph=not a.no_graph)
            with lock:
                counts[status] = counts.get(status, 0) + 1
                with open(os.path.join(a.out_root, STATUS), "a",
                          encoding="utf-8") as fh:
                    fh.write(json.dumps({"id": pid, "status": status,
                                         "at": time.time()}) + "\n")
                done = sum(counts.values())
                if done % 100 == 0:
                    print("done %d/%d  %s" % (done, len(ids), counts), flush=True)

    threads = [threading.Thread(target=worker, daemon=True)
               for _ in range(a.workers)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    print("finished:", counts)
    return 0


if __name__ == "__main__":
    sys.exit(main())
