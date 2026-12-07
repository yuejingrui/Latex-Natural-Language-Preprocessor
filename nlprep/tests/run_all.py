#!/usr/bin/env python3
"""Run every probe suite; each one exits non-zero when a check fails."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SUITES = ["probe_split", "probe_boundaries", "probe_questions",
          "probe_askers", "probe_drawing", "probe_envs", "probe_grid",
          "probe_gaps", "probe_m1d6", "probe_human", "probe_dgroup",
          "probe_j", "probe_small", "probe_part", "probe_depccg",
          "probe_brace", "probe_audit", "probe_review",
          "probe_a",
          "probe_b1",
          "probe_b2", "probe_b3",
          "probe_b5", "probe_b6", "probe_b8", "probe_b11", "probe_b12",
          "probe_tail_lex", "probe_tail_roles", "probe_select", "probe_graph", "probe_recall", "probe_show", "probe_edge", "probe_context", "probe_scan", "probe_scope", "probe_llmdirect", "probe_jev", "probe_jev_classify"]


def main() -> int:
    failed = []
    for name in SUITES:
        path = os.path.join(HERE, name + ".py")
        r = subprocess.run([sys.executable, path], capture_output=True,
                           text=True)
        last = (r.stdout or "").strip().splitlines()
        tail = last[-1] if last else (r.stderr or "").strip()[-80:]
        print("%-18s rc=%-3d %s" % (name, r.returncode, tail))
        if r.returncode != 0:
            print(r.stdout[-800:])
            failed.append(name)
    print("\n%d/%d suites passed" % (len(SUITES) - len(failed), len(SUITES)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
