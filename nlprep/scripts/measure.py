#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Measure normalize.py on a corpus and dump the numbers to JSON.

    python3 measure.py OUT.json [--corpus DIR] [--step N] [--workers N]

Reports only what the current round of fixes is supposed to move, so two runs
can be diffed: papers, fixed-point failures, unknown environments, commands
outside the vocabulary (pairs and distinct names), and a watch-list.
"""
import argparse
import collections
import json
import multiprocessing as mp
import os
import signal
import sys

GTED = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(GTED, "nlprep", "scripts"))
import latex2nl as L            # noqa: E402
import normalize as N           # noqa: E402

CORPUS = None
WATCH = """author title address email date subjclass keywords thanks affil
and orcid maketitle draw node arrow coordinate filldraw xymatrix ar ar@
Hom Spec GL End Aut Ker id supp colim Z R C Q N cF cO bP mathds widecheck
iddots slashed floor cref abstract hbox over atop choose quad qquad
refstepcounter stepcounter setcounter addtocounter newcounter hyperref
href url texorpdfstring printbibliography newpage linebreak item""".split()


class Timeout(Exception):
    pass


def _alarm(_s, _f):
    raise Timeout()


def one(job):
    pid, root = job
    signal.signal(signal.SIGALRM, _alarm)
    signal.alarm(90)
    rec = {"id": pid}
    try:
        tex = os.path.join(CORPUS, pid, root)
        src = N.read_source(tex)
        if not src.strip():
            rec["error"] = "empty source"
            return rec
        styles = N.local_styles(tex, src)
        n = N.Normalizer(paper=pid)
        out = n.normalize(src, styles)
        again = N.Normalizer(n.names)._run(out, styles)
        rec["fixed"] = again == out
        rec["len"] = len(out)
        rec["unknown_envs"] = dict(n.unknown_envs)
        rec["outside"] = n.vocabulary(out)
        rec["unrendered"] = sum(n.unrendered.values())
        rec["stats"] = {k: v for k, v in n.stats.items()
                        if k.startswith(("def_", "declared_env", "diagram",
                                         "xymatrix"))
                        or k in ("not_converged", "extra_round")}
    except Timeout:
        rec["error"] = "timeout"
    except Exception as exc:                        # noqa: BLE001
        rec["error"] = type(exc).__name__
    finally:
        signal.alarm(0)
    return rec


def main(argv=None):
    global CORPUS
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--corpus", default=os.path.join(GTED, "newarticle"))
    ap.add_argument("--step", type=int, default=1)
    ap.add_argument("--workers", type=int, default=16)
    a = ap.parse_args(argv)
    CORPUS = os.path.abspath(a.corpus)
    man = os.path.join(CORPUS, "manifest.tsv")
    with open(man, encoding="utf-8") as fh:
        next(fh)
        jobs = [(p[0], p[5]) for p in (l.rstrip("\n").split("\t") for l in fh)
                if len(p) >= 6][::a.step]
    with mp.Pool(a.workers, maxtasksperchild=60) as pool:
        recs = list(pool.imap_unordered(one, jobs, chunksize=4))
    bad = [r for r in recs if "error" in r]
    good = [r for r in recs if "error" not in r]
    out = collections.Counter()
    env = collections.Counter()
    stats = collections.Counter()
    for r in good:
        out.update(r["outside"])
        env.update(r["unknown_envs"])
        stats.update(r["stats"])
    per = sorted(sum(r["outside"].values()) for r in good) or [0]
    res = {
        "corpus": CORPUS, "step": a.step, "papers": len(recs),
        "failed": dict(collections.Counter(r["error"] for r in bad)),
        "not_fixed": sum(1 for r in good if not r["fixed"]),
        "out_pairs": sum(out.values()), "out_names": len(out),
        "out_per_paper": [per[len(per) // 2], per[int(len(per) * .9)]],
        "top_outside": out.most_common(60),
        "unknown_env_names": len(env),
        "unknown_env_papers": sum(1 for r in good if r["unknown_envs"]),
        "watch": {w: out.get(w, 0) for w in WATCH},
        "stats": stats.most_common(40),
    }
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1)
    print("papers=%d failed=%s not_fixed=%d" % (len(recs), res["failed"],
                                                res["not_fixed"]))
    print("outside: %d pairs, %d distinct; per paper median=%d p90=%d"
          % (res["out_pairs"], res["out_names"], per[len(per) // 2],
             per[int(len(per) * .9)]))
    print("unknown envs: %d names in %d papers"
          % (res["unknown_env_names"], res["unknown_env_papers"]))
    print("watch: " + ", ".join("%s:%d" % kv for kv in res["watch"].items()
                                if kv[1]))
    print("top: " + ", ".join("%s:%d" % kv for kv in res["top_outside"][:25]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
