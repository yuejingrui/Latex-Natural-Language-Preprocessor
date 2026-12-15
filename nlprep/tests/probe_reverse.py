#!/usr/bin/env python3
"""Probe reverse_from_fl: fragmenting the paper, picking unmatched groups."""
import gzip
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import reverse_from_fl as R  # noqa: E402

FAILED = []


def check(label, ok, detail=""):
    print("%-56s %s" % (label, "green" if ok else "RED"))
    if not ok:
        FAILED.append(label)
        if detail:
            print("   ", detail)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        run = os.path.join(tmp, "run")
        os.makedirs(run)
        with gzip.open(os.path.join(run, "sentences.jsonl.gz"), "wt",
                       encoding="utf-8") as fh:
            for i in range(1, 6):
                fh.write(json.dumps({"sid": "s%d" % i,
                                     "text": "sentence %d" % i}) + "\n")
        with gzip.open(os.path.join(run, "formulas.json.gz"), "wt",
                       encoding="utf-8") as fh:
            json.dump([], fh)
        frags = R.paper_fragments(run, 2)
        check("论文切成 2 段", len(frags) == 2, len(frags))
        check("片段带句子编号", "s1 | sentence 1" in frags[0], frags[0][:60])
        check("句子不丢", sum(f.count(" | ") for f in frags) == 5)

        with open(os.path.join(tmp, "unmatched-fl-0of1.jsonl"), "w",
                  encoding="utf-8") as fh:
            for gid, lab in (("g1", "technical"), ("g2", "paper-claim"),
                             ("g3", "new-math")):
                fh.write(json.dumps({"id": gid, "label": lab, "status": "ok"}) + "\n")
        hit = R.unmatched_groups(tmp, {"paper-claim"})
        check("按标签筛组", hit == {"g2"}, hit)
        allg = R.unmatched_groups(tmp, set())
        check("空标签表示全部", allg == {"g1", "g2", "g3"}, allg)

    print()
    if FAILED:
        print("RED: %d %s" % (len(FAILED), FAILED))
        return 1
    print("全部 green")
    return 0


if __name__ == "__main__":
    sys.exit(main())
