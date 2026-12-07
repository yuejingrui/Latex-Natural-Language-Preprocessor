#!/usr/bin/env python3
"""Probes for batch 3: the fidelity check has to be able to fail."""
import json
import os
import shutil
import subprocess
import sys
import tempfile

GTED = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPT = os.path.join(GTED, "nlprep", "scripts", "verify_formulas.py")
RESULTS = []


def check(label, ok, detail=""):
    RESULTS.append((label, ok))
    print("  %-58s %s%s" % (label, "green" if ok else "RED",
                            ("  " + detail) if not ok else ""))


def paper(root, pid, records, sentences):
    d = os.path.join(root, pid)
    os.makedirs(d, exist_ok=True)
    json.dump({"formulas": records},
              open(os.path.join(d, "formulas.json"), "w"))
    with open(os.path.join(d, "sentences.jsonl"), "w") as fh:
        for s in sentences:
            fh.write(json.dumps({"sid": "s1", "text": s, "unit": "u"}) + "\n")


def run(*paths):
    return subprocess.run([sys.executable, SCRIPT] + list(paths),
                          capture_output=True, text=True)


tmp = tempfile.mkdtemp()

# ---- 1. a command whose case changed ------------------------------------
root = os.path.join(tmp, "case")
paper(root, "P", [{"id": "MATH1", "raw": r"\Delta x", "expanded": r"\delta x",
                   "kind": "inline", "role": "term"}], ["See MATH1."])
r = run(root)
check("case: \\Delta -> \\delta is reported (rc 1)",
      r.returncode == 1 and "lost \\Delta" in r.stdout,
      "rc=%d %r" % (r.returncode, r.stdout[-160:]))

# ---- 2. a control symbol that vanished -----------------------------------
root = os.path.join(tmp, "csym")
paper(root, "P", [{"id": "MATH1", "raw": r"\{x\}", "expanded": "x",
                   "kind": "inline", "role": "term"}], ["See MATH1."])
r = run(root)
check("control symbol: \\{ lost is reported",
      r.returncode == 1 and "(symbol)" in r.stdout,
      "rc=%d %r" % (r.returncode, r.stdout[-160:]))

# ---- 3. an "allow" answer does not excuse a disappearance ---------------
answers = json.load(open(os.path.join(GTED, "nlprep", "data",
                                     "name_answers.json"), encoding="utf-8"))
allowed = [n for n, r in (answers.get("names") or {}).items()
           if (r or {}).get("action") == "allow"]
if allowed:
    name = sorted(allowed)[0]
    root = os.path.join(tmp, "allow")
    paper(root, "P", [{"id": "MATH1", "raw": "\\%s(A)" % name,
                       "expanded": "(A)", "kind": "inline", "role": "term"}],
          ["See MATH1."])
    r = run(root)
    check("allow: \\%s may not vanish (rc 1)" % name, r.returncode == 1,
          "rc=%d %r" % (r.returncode, r.stdout[-160:]))
else:
    check("allow: no allow-answer in the table to probe", False, "skipped")

# ---- 4. duplicate record ids -------------------------------------------
root = os.path.join(tmp, "dup")
paper(root, "P", [{"id": "MATH1", "raw": "a=b", "expanded": "a=b",
                   "kind": "inline", "role": "term"},
                  {"id": "MATH1", "raw": "c=d", "expanded": "c=d",
                   "kind": "inline", "role": "term"}], ["See MATH1."])
r = run(root)
check("duplicate ids are reported (rc 1)",
      r.returncode == 1 and "duplicate record ids" in r.stdout,
      "rc=%d %r" % (r.returncode, r.stdout[-160:]))

# ---- 5. a range condition lifted into side_conditions is not lost -------
root = os.path.join(tmp, "side")
paper(root, "P", [{"id": "MATH1", "raw": r"a=0\quad(1\le h\le i)",
                   "expanded": "a=0", "kind": "display", "role": "term",
                   "side_conditions": [r"(1\le h\le i)"]}], ["See MATH1."])
r = run(root)
check("side_conditions counts as kept (rc 0)", r.returncode == 0,
      "rc=%d %r" % (r.returncode, r.stdout[:160]))

# ---- 6. one paper directory is a valid argument ------------------------
root = os.path.join(tmp, "one")
paper(root, "P", [{"id": "MATH1", "raw": "a=b", "expanded": "a=b",
                   "kind": "inline", "role": "term"}], ["See MATH1."])
r = run(os.path.join(root, "P"))
check("a single paper directory is checked (papers=1, rc 0)",
      r.returncode == 0 and "papers=1" in r.stdout,
      "rc=%d %r" % (r.returncode, r.stdout[:120]))

# ---- 7. nothing to check ------------------------------------------------
empty = os.path.join(tmp, "empty")
os.makedirs(empty)
r = run(empty)
check("nothing to check exits 2", r.returncode == 2, "rc=%d" % r.returncode)

shutil.rmtree(tmp, ignore_errors=True)
bad = [x for x in RESULTS if not x[1]]
print("\n%d green, %d red" % (len(RESULTS) - len(bad), len(bad)))
sys.exit(1 if bad else 0)
