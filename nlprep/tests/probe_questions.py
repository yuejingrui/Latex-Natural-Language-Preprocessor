#!/usr/bin/env python3
"""Probes for question routing, in the shape QUESTION-ROUTING.md §5 describes.

A miss in the tables must become a question in the same run, in
``construction_todo.json``; the set on disk is checked against the undecided set
before the run is allowed to print its summary, and an answered item leaves the
file.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

GTED = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LEX = os.path.join(GTED, "nlprep", "scripts", "lexicon.py")
RESULTS = []


def check(label, ok, detail=""):
    RESULTS.append((label, ok))
    print("  %-58s %s%s" % (label, "green" if ok else "RED",
                            ("  " + detail) if not ok else ""))


def run(args):
    return subprocess.run([sys.executable, LEX] + args, capture_output=True,
                          text=True, cwd=GTED)


tmp = tempfile.mkdtemp()
formulas = os.path.join(tmp, "formulas.json")
json.dump({"formulas": [
    {"id": "MATH1", "expanded": "x y", "kind": "inline", "role": "term"},
    {"id": "MATH2", "expanded": "\\foo(a)", "kind": "inline", "role": "term"},
    {"id": "MATH3", "expanded": "u v", "kind": "inline", "role": "term"},
]}, open(formulas, "w"))
out = os.path.join(tmp, "lex.json")
todo = os.path.join(tmp, "construction_todo.json")

r = run([formulas, "-o", out, "--no-judgements"])
doc = json.load(open(out, encoding="utf-8"))
cons = doc["constructions"]
open_keys = {k for k, c in cons.items() if not c["reading"]}

check("1. every construction carries a status",
      all("status" in c for c in cons.values()), str(list(cons)[:2]))
check("2. the undecided one is open, never 'settled'",
      any(c["status"] == "open" for c in cons.values()),
      str([c.get("status") for c in cons.values()]))
check("3. there is no questions array in the lexicon file",
      "questions" not in doc, str(sorted(doc))[:120])
check("4. the run writes construction_todo.json", os.path.exists(todo))
items = json.load(open(todo, encoding="utf-8"))["items"] if os.path.exists(todo) else []
written = {i["key"] for i in items if i.get("kind") != "unknown_command"}
check("5. the file's keys equal the undecided set (I2, on disk)",
      written == open_keys, "%s vs %s" % (sorted(written), sorted(open_keys)))
check("6. an unknown command is NOT a construction question",
      not any(i.get("kind") == "unknown_command" for i in items), str(items)[:120])
check("6b. it stays listed for the name layer",
      "\\foo" in json.dumps(doc.get("unknown_commands") or {}),
      str(doc.get("unknown_commands")))
check("7. the print says how many are open, not that they are decided",
      "open constructions" in r.stdout and "default=multiply" not in r.stdout,
      r.stdout[-140:])

# ---- an answer settles it and takes it out of the file -------------------
answers = os.path.join(tmp, "answers.json")
json.dump({"items": [{"key": sorted(open_keys)[0], "answer": "multiply"}]},
          open(answers, "w"))
r = run([formulas, "-o", out, "--no-judgements", "--merge-answers", answers])
doc = json.load(open(out, encoding="utf-8"))
items2 = json.load(open(todo, encoding="utf-8"))["items"]
left = {i["key"] for i in items2 if i.get("kind") != "unknown_command"}
check("8. the answered construction leaves the question file",
      len(left) == len(open_keys) - 1,
      "%d -> %d" % (len(open_keys), len(left)))
check("9. and its status becomes settled_by_answer",
      doc["constructions"][sorted(open_keys)[0]]["status"]
      == "settled_by_answer",
      doc["constructions"][sorted(open_keys)[0]].get("status"))

# ---- nothing undecided: a stale file is removed -------------------------
clean = os.path.join(tmp, "clean")
os.makedirs(clean)
f2 = os.path.join(clean, "formulas.json")
json.dump({"formulas": [{"id": "MATH1", "expanded": "2 x", "kind": "inline",
                         "role": "term"}]}, open(f2, "w"))
stale = os.path.join(clean, "construction_todo.json")
open(stale, "w").write('{"items": []}\n')
r = run([f2, "-o", os.path.join(clean, "lex.json"), "--no-judgements"])
check("10. with nothing open the stale file is removed",
      r.returncode == 0 and not os.path.exists(stale), r.stdout[-120:])

shutil.rmtree(tmp, ignore_errors=True)
bad = [x for x in RESULTS if not x[1]]
print("\n%d green, %d red" % (len(RESULTS) - len(bad), len(bad)))
sys.exit(1 if bad else 0)
