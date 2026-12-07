#!/usr/bin/env python3
"""Probes for batch 11: a write that fails must not destroy the old file."""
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
                            ("  " + detail) if not ok else ""))


tmp = tempfile.mkdtemp()
work = os.path.join(tmp, "scripts")
os.makedirs(work)
for name in ("fill_failures.py", "harvest.py"):
    shutil.copy(os.path.join(GTED, "scripts", name), os.path.join(work, name))

# a corpus directory under the checkout the script lives in
root = os.path.dirname(work)
out = os.path.join(root, "newarticle")
os.makedirs(out)
open(os.path.join(work, "works.jsonl"), "w").write(json.dumps(
    {"arxiv_id": "1111.11111", "doi": "", "title": "t", "authors": [],
     "date": "", "journal": "j", "volume": "", "issue": "",
     "first_page": "", "last_page": ""}) + "\n")

# ---- 1. fill_failures refuses without failures.txt ----------------------
r = subprocess.run([sys.executable, os.path.join(work, "fill_failures.py")],
                   capture_output=True, text=True)
check("1. no failures.txt is an error, not an empty run",
      r.returncode != 0 and "no failures.txt" in (r.stdout + r.stderr),
      "rc=%d" % r.returncode)

# ---- 2. a stale id in failures.txt is skipped, not a KeyError -----------
open(os.path.join(work, "failures.txt"), "w").write("9999.99999\n1111.11111\n")
r = subprocess.run([sys.executable, os.path.join(work, "fill_failures.py")],
                   capture_output=True, text=True)
check("2. an id the harvest no longer has is skipped",
      r.returncode == 0 and "not in works.jsonl" in r.stdout,
      "rc=%d %r" % (r.returncode, (r.stdout + r.stderr)[:140]))
check("2b. and the known id is still filled",
      os.path.exists(os.path.join(out, "1111.11111", "meta.json")))
check("2c. no .tmp left behind",
      not os.path.exists(os.path.join(out, "1111.11111", "meta.json.tmp")))

# ---- 3. an interrupted write leaves the old file intact -----------------
# patch json.dump to fail after writing part of the file, then run the same fill
meta = os.path.join(out, "1111.11111", "meta.json")
open(meta, "w").write('{"old": true}\n')
probe = '''
import json, os, sys
sys.path.insert(0, %r)
real = json.dump
def boom(obj, fh, **kw):
    fh.write("{")
    raise RuntimeError("interrupted")
json.dump = boom
sys.argv = ["fill_failures.py"]
exec(open(os.path.join(%r, "fill_failures.py")).read())
''' % (work, work)
r = subprocess.run([sys.executable, "-c", probe], capture_output=True,
                   text=True)
check("3. the final meta.json is untouched when the write dies",
      open(meta).read().strip() == '{"old": true}', open(meta).read()[:40])

# ---- 4. harvest does not truncate works.jsonl in place ------------------
open(os.path.join(work, "works.jsonl"), "w").write('{"previous": true}\n')
probe2 = '''
import json, os, sys
sys.path.insert(0, %r)
import harvest
harvest.JOURNALS = [("J", "j", ["0000-0000"])]
def get(url):
    raise RuntimeError("openalex 500")
harvest.get = get
try:
    harvest.harvest()
except RuntimeError:
    pass
''' % work
r = subprocess.run([sys.executable, "-c", probe2], capture_output=True,
                   text=True, cwd=work)
check("4. a failed harvest leaves the previous works.jsonl",
      open(os.path.join(work, "works.jsonl")).read().strip()
      == '{"previous": true}',
      open(os.path.join(work, "works.jsonl")).read()[:60])

shutil.rmtree(tmp, ignore_errors=True)
bad = [x for x in RESULTS if not x[1]]
print("\n%d green, %d red" % (len(RESULTS) - len(bad), len(bad)))
sys.exit(1 if bad else 0)
