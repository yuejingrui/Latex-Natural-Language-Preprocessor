#!/usr/bin/env python3
"""Probes for batch 1: the corpus must not be rebuilt or truncated by accident.

Red before the fix, green after.  Everything runs under /tmp.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

GTED = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RESULTS = []


def check(label, ok, detail=""):
    RESULTS.append((label, ok))
    print("  %-58s %s%s" % (label, "green" if ok else "RED",
                            ("  " + detail) if detail and not ok else ""))


def run(script, args, env=None, cwd=None, script_dir=None):
    e = dict(os.environ)
    e.update(env or {})
    where = script_dir or os.path.join(GTED, "scripts")
    return subprocess.run([sys.executable, os.path.join(where, script)]
                          + args, capture_output=True, text=True, env=e,
                          cwd=cwd)


def staged(script_dir, script):
    """A copy of a script next to its own data: WORK is dirname(__file__)."""
    import shutil as _sh
    _sh.copy(os.path.join(GTED, "scripts", script),
             os.path.join(script_dir, script))


# ---- A. make_index with no meta.json: non-zero, csv untouched -------------
tmp = tempfile.mkdtemp()
work = os.path.join(tmp, "scripts")
os.makedirs(work)
home = os.path.join(tmp, "home")
out = os.path.join(home, "gted", "newarticle")
os.makedirs(os.path.join(out, "0708.2512"))
csvp = os.path.join(home, "gted", "newarticle_index.csv")
open(csvp, "w").write("keep-me\n")
before = open(csvp).read()
staged(work, "make_index.py")
staged(work, "check.py")
r = run("make_index.py", [], env={"GTED_NEWARTICLE": out}, script_dir=work)
check("A. make_index with no meta.json exits non-zero", r.returncode != 0,
      "rc=%d out=%r" % (r.returncode, (r.stdout + r.stderr)[:90]))
check("A. it does not touch the existing csv", open(csvp).read() == before)

# ---- B. check.py with nothing to check: non-zero --------------------------
r = run("check.py", [], env={"GTED_NEWARTICLE": out}, script_dir=work)
check("B. check with no meta.json exits non-zero", r.returncode != 0,
      "rc=%d out=%r" % (r.returncode, (r.stdout + r.stderr)[:90]))

# ---- C. check.py with a paper that has no \\documentclass: exit 1 ---------
os.makedirs(os.path.join(home, "gted", "newarticle", "0708.2512"), exist_ok=True)
json.dump({"arxiv_id": "0708.2512", "tex_files": ["main.tex"]},
          open(os.path.join(home, "gted", "newarticle", "0708.2512",
                            "meta.json"), "w"))
open(os.path.join(home, "gted", "newarticle", "0708.2512", "main.tex"),
     "w").write("no documentclass here\n")
r = run("check.py", [], env={"GTED_NEWARTICLE": out})
check("C. a paper without \\documentclass exits 1", r.returncode == 1,
      "rc=%d" % r.returncode)

# ---- D. download.py must treat an existing directory as downloaded --------
# a source list of two ids, one of which already has its sources on disk
work = os.path.join(tmp, "work")
os.makedirs(work)
open(os.path.join(work, "works.jsonl"), "w").write(
    json.dumps({"arxiv_id": "1111.11111", "doi": "", "title": "t",
                "authors": [], "date": "", "journal": "j", "volume": "",
                "issue": "", "first_page": "", "last_page": ""}) + "\n" +
    json.dumps({"arxiv_id": "2222.22222", "doi": "", "title": "t",
                "authors": [], "date": "", "journal": "j", "volume": "",
                "issue": "", "first_page": "", "last_page": ""}) + "\n")
os.makedirs(os.path.join(out, "1111.11111"), exist_ok=True)
open(os.path.join(out, "1111.11111", "main.tex"), "w").write(
    "\\documentclass{article}\n")
open(os.path.join(out, "manifest.tsv"), "w").write(
    "arxiv_id\tpages\tdefinitions\tfiles\tsize\troot_tex\n")

# run only the "plan" part: no network.  The script prints total/present/pending
# before fetching, and we stop it right after that line by giving 0 as limit.
staged(work, "download.py")
r = run("download.py", ["0"], env={"GTED_NEWARTICLE": out},
        script_dir=work)
first = next((l for l in (r.stdout or "").splitlines() if l.startswith("total=")),
             "")
check("D. a directory that already holds a .tex counts as present",
      "present=1" in first, first or (r.stdout + r.stderr)[:120])

# ---- E. --force puts it back in the queue --------------------------------
r = run("download.py", ["0", "--force"], env={"GTED_NEWARTICLE": out},
        script_dir=work)
first = next((l for l in (r.stdout or "").splitlines() if l.startswith("total=")),
             "")
check("E. --force queues it again", "pending=2" in first, first)

# ---- F. a corpus with directories but no manifest is refused -------------
os.remove(os.path.join(out, "manifest.tsv"))
staged(work, "download.py")
r = run("download.py", ["0"], env={"GTED_NEWARTICLE": out},
        script_dir=work)
check("F. directories without a manifest are refused",
      r.returncode == 2, "rc=%d out=%r"
      % (r.returncode, (r.stdout + r.stderr)[:120]))

shutil.rmtree(tmp, ignore_errors=True)
bad = [x for x in RESULTS if not x[1]]
print("\n%d green, %d red" % (len(RESULTS) - len(bad), len(bad)))
sys.exit(1 if bad else 0)
