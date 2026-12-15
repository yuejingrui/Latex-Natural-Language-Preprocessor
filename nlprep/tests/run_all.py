#!/usr/bin/env python3
"""Run every probe suite; each one exits non-zero when a check fails."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SUITES = ["probe_align", "probe_anchor", "probe_bindings", "probe_candidates", "probe_extraction", "probe_flow", "probe_judge_embed", "probe_lean_env", "probe_pipeline", "probe_reverse"]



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
