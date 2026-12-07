#!/usr/bin/env python3
"""Probes for the two askers and for I2 on the boundary and slot layers.

The model call is stubbed; what is tested is the round trip each asker promises --
question file in, answer file in the shape the merge step reads, and the merge
actually applying it.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

GTED = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS = os.path.join(GTED, "nlprep", "scripts")
sys.path.insert(0, SCRIPTS)
RESULTS = []


def check(label, ok, detail=""):
    RESULTS.append((label, ok))
    print("  %-58s %s%s" % (label, "green" if ok else "RED",
                            ("  " + detail) if not ok else ""))


def run(script, args):
    return subprocess.run([sys.executable, os.path.join(SCRIPTS, script)] + args,
                          capture_output=True, text=True, cwd=GTED)


tmp = tempfile.mkdtemp()

# ---- 1. constructions: todo -> answers -> merge -------------------------
formulas = os.path.join(tmp, "formulas.json")
json.dump({"formulas": [
    {"id": "MATH1", "expanded": "x y", "kind": "inline", "role": "term"},
    {"id": "MATH2", "expanded": "u v", "kind": "inline", "role": "term"},
]}, open(formulas, "w"))
out = os.path.join(tmp, "lex.json")
r = run("lexicon.py", [formulas, "-o", out, "--no-judgements"])
todo = os.path.join(tmp, "construction_todo.json")
check("1. the lexicon writes a construction todo", os.path.exists(todo))

import ask_lexicon as AL  # noqa: E402
import pending_names as P  # noqa: E402

P.call_model = lambda cfg, user, timeout=180, system="": (
    '{"answers": [{"n": 1, "answer": "label"}, {"n": 2, "answer": "multiply"}]}')
answers = os.path.join(tmp, "construction_answers.json")
rc = AL.main([todo, "-o", answers, "--backend", "local-openai"])
doc = json.load(open(answers, encoding="utf-8")) if os.path.exists(answers) else {}
check("2. the asker writes answers keyed by the construction key",
      rc == 0 and doc.get("items")
      and all("key" in i and "answer" in i for i in doc["items"]),
      str(doc)[:140])
check("3. only allowed readings were written",
      all(i["answer"] in ("label", "multiply", "apply", "index")
          for i in doc.get("items") or []))

r = run("lexicon.py", [formulas, "-o", out, "--no-judgements",
                       "--merge-answers", answers])
after = json.load(open(out, encoding="utf-8"))
settled = [c for c in after["constructions"].values()
           if c.get("status") == "settled_by_answer"]
check("4. the merge applies them and the questions are gone",
      "answers applied" in r.stdout and len(settled) == 2
      and not os.path.exists(todo), r.stdout[-140:])

# ---- 2. slots: todo -> answers -> merge ---------------------------------
import ask_slots as AS  # noqa: E402

image = os.path.join(tmp, "paper")
os.makedirs(image)
tex = os.path.join(tmp, "paper.tex")
open(tex, "w").write(r"We have $x=\text{Iso}(z)$ here. End.")
run("normalize.py", [tex, "-o", os.path.join(image, "normalized.tex")])
r = run("latex2nl.py", [os.path.join(image, "normalized.tex"), "-o", image,
                        "--canonical"])
slot_todo = os.path.join(image, "slot_todo.json")
check("5. latex2nl writes a slot todo", os.path.exists(slot_todo), r.stdout[-160:])

P.call_model = lambda cfg, user, timeout=180, system="": (
    '{"answers": [{"n": 1, "answer": "predicate"}]}')
slot_answers = os.path.join(tmp, "slot_answers.json")
rc = AS.main([slot_todo, "-o", slot_answers, "--backend", "local-openai"])
doc = json.load(open(slot_answers, encoding="utf-8")) if os.path.exists(slot_answers) else {}
check("6. the slot asker answers by sig",
      rc == 0 and doc.get("items") and doc["items"][0]["sig"],
      str(doc)[:140])
check("7. only allowed slot roles were written",
      all(i["answer"] in json.load(open(slot_todo, encoding="utf-8"))["allowed_answers"]
          for i in doc.get("items") or []))

# The splitter now takes slot answers per occurrence (each question carries a
# slot id and a paper anchor); a phrase-only answer file is refused instead of
# being applied to every phrase with the same shape.  Our asker here still writes
# the phrase-only shape -- it has not been brought to the occurrence schema yet --
# so this check pins the refusal, not a successful merge.  When ask_slots.py is
# synced, flip it to assert the role actually changed.
table = os.path.join(tmp, "slot_roles.json")
r = run("latex2nl.py", [os.path.join(image, "normalized.tex"), "-o", image,
                        "--canonical", "--merge-slot-answers", slot_answers,
                        "--slot-table", table])
roles = json.load(open(table, encoding="utf-8"))["roles"] if os.path.exists(table) else {}
applied = "Legacy phrase-only answers lack locations" in r.stdout
check("8. a phrase-only answer file is refused, not applied everywhere",
      r.returncode == 0 and applied and not roles,
      (r.stdout[-160:], str(roles)[:80]))

# ---- 3. a rerun resumes instead of overwriting ---------------------------
resume = os.path.join(tmp, "resume")
os.makedirs(resume)
f3 = os.path.join(resume, "formulas.json")
json.dump({"formulas": [
    {"id": "MATH1", "expanded": "x y", "kind": "inline", "role": "term"},
    {"id": "MATH2", "expanded": "u v", "kind": "inline", "role": "term"},
    {"id": "MATH3", "expanded": "p q", "kind": "inline", "role": "term"},
]}, open(f3, "w"))
out3 = os.path.join(resume, "lex.json")
run("lexicon.py", [f3, "-o", out3, "--no-judgements"])
todo3 = os.path.join(resume, "construction_todo.json")
ans3 = os.path.join(resume, "construction_answers.json")

# the first run answers only the first item of each batch
P.call_model = lambda cfg, user, timeout=180, system="": (
    '{"answers": [{"n": 1, "answer": "label"}]}')
AL.main([todo3, "-o", ans3, "--backend", "local-openai"])
first = json.load(open(ans3, encoding="utf-8"))["items"]
check("9. a partial run keeps what it got", len(first) == 1, str(len(first)))

# the second run resumes and asks only the rest
calls = []


def stub(cfg, user, timeout=180, system=""):
    calls.append(user.count("\n1."))
    return '{"answers": [{"n": 1, "answer": "multiply"}, ' \
           '{"n": 2, "answer": "multiply"}, {"n": 3, "answer": "multiply"}]}'


P.call_model = stub
AL.main([todo3, "-o", ans3, "--backend", "local-openai"])
second = json.load(open(ans3, encoding="utf-8"))["items"]
check("10. the rerun completes the file", len(second) == 3, str(len(second)))
check("11. and a single answer for the same id was replaced, not duplicated",
      len({i["key"] for i in second}) == 3, str([i["key"] for i in second]))

# --restart asks everything again
P.call_model = lambda cfg, user, timeout=180, system="": (
    '{"answers": [{"n": 1, "answer": "label"}, {"n": 2, "answer": "label"}, '
    '{"n": 3, "answer": "label"}]}')
AL.main([todo3, "-o", ans3, "--backend", "local-openai", "--restart"])
third = json.load(open(ans3, encoding="utf-8"))["items"]
check("12. --restart asks everything again",
      len(third) == 3 and all(i["answer"] == "label" for i in third),
      str([i["answer"] for i in third]))

shutil.rmtree(tmp, ignore_errors=True)
bad = [x for x in RESULTS if not x[1]]
print("\n%d green, %d red" % (len(RESULTS) - len(bad), len(bad)))
sys.exit(1 if bad else 0)
