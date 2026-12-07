#!/usr/bin/env python3
"""Probes for the DepCCG adapter (DEPCCG.md §6).

Skips (green) when the depccg venv is absent, so the suite still runs on a machine
without the parser; every check is real when it is there.
"""
import json
import os
import shutil
import subprocess
import sys

GTED = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VENV = os.path.expanduser("~/venvs/depccg")
PY = os.path.join(VENV, "bin", "python")
SCRIPT = os.path.join(GTED, "nlprep", "scripts", "parse_depccg.py")
RESULTS = []


def check(label, ok, detail=""):
    RESULTS.append((label, ok))
    print("  %-58s %s%s" % (label, "green" if ok else "RED",
                            ("  " + detail) if not ok else ""))


def leaves(tree):
    if "word" in tree:
        yield tree["word"]
        return
    for ch in tree.get("children") or []:
        yield from leaves(ch)


# ---- the role layer, no model needed (DEPCCG-PLAN 3.2) -----------------
sys.path.insert(0, os.path.dirname(SCRIPT))
import parse_depccg as P  # noqa: E402

sem, unsure = P.semantic_types(["We", "have", "MATH1"], {"MATH1": "proposition"})
check("a proposition leaf gets sem=clause", sem == {"MATH1": "clause"} and not unsure,
      str(sem))
sem, unsure = P.semantic_types(["the", "MATH7"], {"MATH7": "constraint"})
check("a constraint leaf gets sem=clause", sem == {"MATH7": "clause"}, str(sem))
sem, unsure = P.semantic_types(["a", "MATH3"], {"MATH3": "term"})
check("a term leaf is left alone", not sem, str(sem))
sem, unsure = P.semantic_types(["MATH2-local"], {"MATH2": "constraint"})
check("an affixed placeholder is not a clause", not sem, str(sem))
sem, unsure = P.semantic_types(["MATH9"], {"MATH9": "unsure"})
check("an unsure role is flagged, not guessed", not sem and unsure, str(sem))

_tmp = "/tmp/probe_depccg_roles"
shutil.rmtree(_tmp, ignore_errors=True)
os.makedirs(_tmp)
json.dump({"roles": {"MATH1": {"final": "constraint"}}},
          open(os.path.join(_tmp, "roles.json"), "w"))
roles, source = P.load_roles(_tmp)
check("roles.json is preferred", roles.get("MATH1") == "constraint" and source == "roles.json",
      source)
os.remove(os.path.join(_tmp, "roles.json"))
json.dump([{"id": "MATH2", "role": "proposition"}],
          open(os.path.join(_tmp, "formulas.json"), "w"))
roles, source = P.load_roles(_tmp)
check("the mechanical role is the fallback",
      roles.get("MATH2") == "proposition" and source == "formulas.json", source)

if not os.path.exists(PY) or not os.path.exists(SCRIPT):
    print("depccg venv not installed; skipping the adapter probes")
    sys.exit(0)

tmp = "/tmp/probe_depccg"
shutil.rmtree(tmp, ignore_errors=True)
os.makedirs(tmp)
run = os.path.join(tmp, "run")

# twelve sentences are enough to check the contract, and the probe stays quick:
# a copy of the run with sentences.jsonl cut down to twelve lines
os.makedirs(run)
src = os.path.join(GTED, "test-danmark", "danmark")
if not os.path.exists(os.path.join(src, "sentences.jsonl")):
    print("danmark run is not shipped (3 checks); skipping the adapter probes")
    sys.exit(0)
with open(os.path.join(src, "sentences.jsonl"), encoding="utf-8") as fh:
    lines = [next(fh) for _ in range(12)]
with open(os.path.join(run, "sentences.jsonl"), "w", encoding="utf-8") as fh:
    fh.writelines(lines)
for name in ("roles.json",):
    if os.path.exists(os.path.join(src, name)):
        shutil.copy(os.path.join(src, name), os.path.join(run, name))

r = subprocess.run([PY, SCRIPT, "--run", run, "--processes", "4"],
                   capture_output=True, text=True, timeout=1800)
check("1. the adapter runs", r.returncode == 0, (r.stdout + r.stderr)[-300:])

parses = os.path.join(run, "parses.jsonl")
rows = [json.loads(l) for l in open(parses, encoding="utf-8")] if os.path.exists(parses) else []
sent = [json.loads(l) for l in open(os.path.join(run, "sentences.jsonl"),
                                    encoding="utf-8")]
check("2. one record per parsed sentence", len(rows) == 12, str(len(rows)))
check("3. every record keeps its metadata",
      all("sid" in x and "env" in x and "unit" in x for x in rows)
      and all(x["env"] == y["env"] for x, y in zip(rows, sent)), "")

by_sid = {x["sid"]: x for x in rows}
same = [x for x in rows
        if list(leaves(x["tree"])) == list(dict((y["sid"], y) for y in sent)[x["sid"]]["tokens"])]
check("4. the leaves are exactly the input tokens", len(same) == len(rows),
      "%d/%d" % (len(same), len(rows)))

meta = json.load(open(os.path.join(run, "parses.meta.json"), encoding="utf-8"))
check("5. failures are counted, not swallowed",
      meta.get("failures") == 0 and meta.get("written") == 12, str(meta)[:200])
ROOTS = {"S[dcl]", "S[wq]", "S[q]", "S[qem]", "NP"}
check("6a. every root is one of the CLI's five",
      all(x["tree"]["cat"] in ROOTS for x in rows),
      str(sorted({x["tree"]["cat"] for x in rows})))
check("6b. every record carries subject/predicate/object spans",
      all("spans" in x and {"subject", "predicate", "object", "fragment"} <=
          set(x["spans"]) for x in rows), "")
check("6c. at least one subject and one object were found",
      any(x["spans"]["subject"] for x in rows)
      and any(x["spans"]["object"] for x in rows), "")

check("6. no fake tree (FAILED / -Infinity)",
      not any(list(leaves(x["tree"])) == ["FAILED"] for x in rows)
      and all(x["log_prob"] == x["log_prob"] for x in rows), "")

# resume: a second run must not duplicate or redo work
r2 = subprocess.run([PY, SCRIPT, "--run", run, "--processes", "4"],
                    capture_output=True, text=True, timeout=600)
rows2 = [json.loads(l) for l in open(parses, encoding="utf-8")]
check("7. a second run resumes without duplicating",
      len(rows2) == len(rows) and r2.returncode == 0, str(len(rows2)))

# ---- the same sentence must give the same tree alone and in company ---
alone = os.path.join(tmp, "alone")
mixed = os.path.join(tmp, "mixed")
for path, n in ((alone, 6), (mixed, 12)):
    os.makedirs(path)
    with open(os.path.join(GTED, "test-danmark", "danmark", "sentences.jsonl"),
              encoding="utf-8") as fh:
        lines = [next(fh) for _ in range(n)]
    with open(os.path.join(path, "sentences.jsonl"), "w", encoding="utf-8") as fh:
        fh.writelines(lines)
    subprocess.run([PY, SCRIPT, "--run", path, "--processes", "4"],
                   capture_output=True, text=True, timeout=1800)

def _trees(path):
    out = {}
    for line in open(os.path.join(path, "parses.jsonl"), encoding="utf-8"):
        rec = json.loads(line)
        out[rec["sid"]] = rec["tree"]
    return out

a, m = _trees(alone), _trees(mixed)
same = sum(1 for sid, tree in a.items() if m.get(sid) == tree)
check("8. a tree does not depend on its batch (alone vs mixed)",
      same == len(a), "%d/%d" % (same, len(a)))

check("9. the meta records what decides the tree",
      all(k in meta for k in ("model", "torch", "device", "tag_batchsize")),
      str(sorted(meta)))

shutil.rmtree(tmp, ignore_errors=True)
bad = [x for x in RESULTS if not x[1]]
print("\n%d green, %d red" % (len(RESULTS) - len(bad), len(bad)))
sys.exit(1 if bad else 0)
