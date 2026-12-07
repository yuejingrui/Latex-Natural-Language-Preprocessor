#!/usr/bin/env python3
"""Probes for the defects the diff reader found in the eleven batches."""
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
for name in ("download.py", "harvest.py", "make_index.py", "check.py"):
    shutil.copy(os.path.join(GTED, "scripts", name),
                os.path.join(work, name))
out = os.path.join(tmp, "newarticle")
os.makedirs(out)
open(os.path.join(work, "works.jsonl"), "w").write("\n".join(
    json.dumps({"arxiv_id": a, "doi": "", "title": "t", "authors": [],
                "date": "", "journal": "j", "volume": "", "issue": "",
                "first_page": "", "last_page": ""})
    for a in ("1111.11111", "2222.22222")) + "\n")


def run(script, args=()):
    return subprocess.run([sys.executable, os.path.join(work, script)]
                          + list(args), capture_output=True, text=True,
                          env=dict(os.environ, GTED_NEWARTICLE=out))


# ---- 1. --force with a limit runs the limit, not the corpus --------------
r = run("download.py", ["--force", "1"])
first = r.stdout.splitlines()[0] if r.stdout else ""
check("1. --force 1 runs one paper, not all of them",
      "running=1" in r.stdout, first + " | " + (r.stdout or "")[:80])

# ---- 2. a paper that failed before and succeeded now leaves failures.txt --
open(os.path.join(work, "failures.txt"), "w").write(
    "1111.11111\ttimed out\n2222.22222\te-print 404")
open(os.path.join(out, "manifest.tsv"), "w").write(
    "arxiv_id\tpages\tdefinitions\tfiles\tsize\troot_tex\n")
os.makedirs(os.path.join(out, "2222.22222"), exist_ok=True)
open(os.path.join(out, "2222.22222", "main.tex"), "w").write(
    "\\documentclass{article}\n")
# a real success needs the network: stub fetch/extract and run the module
probe2 = '''
import json, os, sys
sys.path.insert(0, %r)
os.environ["GTED_NEWARTICLE"] = %r
import download
download.OUT = %r
download.fetch = lambda aid: (b"x", "application/x-tar")
def extract(data, tmp):
    open(os.path.join(tmp, "main.tex"), "w").write("\\\\documentclass{article}")
    return ["main.tex"]
download.extract = extract
sys.argv = ["download.py", "1"]
download.main()
''' % (work, out, out)
subprocess.run([sys.executable, "-c", probe2], capture_output=True,
               text=True, cwd=work)
left = open(os.path.join(work, "failures.txt")).read()
check("2. failures.txt forgets a paper that has now downloaded",
      "1111.11111" not in left,
      left[:80])

# ---- 8. an empty harvest does not replace works.jsonl --------------------
before = open(os.path.join(work, "works.jsonl")).read()
probe = '''
import sys
sys.path.insert(0, %r)
import harvest
harvest.JOURNALS = [("J", "j", ["0000-0000"])]
harvest.get = lambda url: {"results": []}
try:
    harvest.harvest()
except SystemExit:
    pass
''' % work
subprocess.run([sys.executable, "-c", probe], capture_output=True, text=True,
               cwd=work)
check("8. no works: works.jsonl unchanged",
      open(os.path.join(work, "works.jsonl")).read() == before)

# ---- 10. make_index with no meta.json: exit 2 and the scanned count ------
# a tree of its own: the earlier tests leave a meta.json behind
out2 = os.path.join(tmp, "empty_corpus")
for aid in ("3333.33333", "4444.44444"):
    os.makedirs(os.path.join(out2, aid))
r = subprocess.run([sys.executable, os.path.join(work, "make_index.py")],
                   capture_output=True, text=True,
                   env=dict(os.environ, GTED_NEWARTICLE=out2))
check("10. make_index exits 2 with no rows", r.returncode == 2,
      "rc=%d" % r.returncode)
check("10b. the count is the directories scanned",
      "2 directories scanned" in r.stdout, r.stdout.strip()[:120])

# ---- 3/4/5. lexicon ------------------------------------------------------
sys.path.insert(0, os.path.join(GTED, "nlprep", "scripts"))
import lexicon as LX  # noqa: E402

lex = LX.Lexicon.load(os.path.join(GTED, "nlprep", "data",
                                   "latex_lexicon.json"))


def kinds(body):
    return [(it.get("t"), it.get("k") or it.get("sig") or it.get("text"))
            for it in LX.FormulaScan(lex, body).top]


check("4. \\ldotp keeps the token after it",
      kinds(r"a \ldotp b")[-1][0] == "factor", str(kinds(r"a \ldotp b")))
check("5. \\tag*{WPIC} adds no letters",
      not any(k in ("W", "P", "I", "C") for _t, k in kinds(r"x \tag*{WPIC}")),
      str(kinds(r"x \tag*{WPIC}")))
scan = LX.FormulaScan(lex, r"\intertext{for every n} x=1")
idents = [it["sig"] for it in scan.top
          if it["t"] == "factor" and it.get("k") == "ident"]
check("3. \\intertext's prose is consumed (one identifier: x)",
      idents == ["x"], str(idents))

# ---- 6/9. roles ----------------------------------------------------------
sys.path.insert(0, os.path.join(GTED, "nlprep", "scripts"))
import roles as R  # noqa: E402

roles = {}
applied, skipped, _rej, stale = R.apply_answers(roles, [
    {"fid": "MATH5", "answer": "constraint", "formula": "old", "paper": "P"},
    {"fid": "MATH5", "answer": "proposition", "formula": "a=b", "paper": "P"}],
    paper="P", current={"MATH5": "a=b"})
check("6. a stale first copy does not hide the good second",
      applied == 1 and roles["MATH5"]["final"] == "proposition",
      "%d %s" % (applied, roles))

r = subprocess.run([sys.executable, os.path.join(GTED, "nlprep", "scripts",
                                                 "roles.py"),
                    "--reanchor", "--run", out, "--dry-run",
                    "--judgements", os.path.join(GTED, "nlprep", "data",
                                                 "judgements_roles.json")],
                   capture_output=True, text=True, cwd=GTED)
check("9. a dry run exits 0 even when papers are missing", r.returncode == 0,
      "rc=%d" % r.returncode)

shutil.rmtree(tmp, ignore_errors=True)
bad = [x for x in RESULTS if not x[1]]
print("\n%d green, %d red" % (len(RESULTS) - len(bad), len(bad)))
sys.exit(1 if bad else 0)
