#!/usr/bin/env python3
"""Probe show_sentences.py on a synthetic run."""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "scripts", "show_sentences.py")
FAILED = []


def check(label, ok, detail=""):
    print("%-58s %s" % (label, "green" if ok else "RED"))
    if not ok:
        FAILED.append(label)
        if detail:
            print("   ", detail)


def main():
    d = tempfile.mkdtemp(prefix="show-")
    with open(os.path.join(d, "sentences.jsonl"), "w", encoding="utf-8") as fh:
        for sid, env, unit, sec, text in (
                ("s1", "theorem", "thm:a", "Intro", "Let X be a group."),
                ("s2", "prose", "prose#0", "Intro",
                 "Throughout, all groups are finite.")):
            fh.write(json.dumps({"sid": sid, "env": env, "unit": unit,
                                 "section": sec, "text": text}) + "\n")
    r = subprocess.run([sys.executable, SCRIPT, "--run", d],
                       capture_output=True, text=True)
    check("show_sentences exits 0", r.returncode == 0, r.stderr[-200:])
    check("prints both sids", "s1" in r.stdout and "s2" in r.stdout)
    check("prints the sentence text", "all groups are finite" in r.stdout)
    r2 = subprocess.run([sys.executable, SCRIPT, "--run", d, "--grep",
                         "groups are finite"], capture_output=True, text=True)
    check("--grep keeps the matching sentence", "s2" in r2.stdout)
    check("--grep drops the other sentence", "s1" not in r2.stdout)
    if FAILED:
        print("RED:", FAILED)
        return 1
    print("probe_show: all green")
    return 0


if __name__ == "__main__":
    sys.exit(main())
