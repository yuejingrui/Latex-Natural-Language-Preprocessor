#!/usr/bin/env python3
"""Probes for ask_boundaries: the round trip from a doubtful stop to a merge.

No network: the model call is stubbed, and the point is the two joins that the
stub cannot test -- the answer file shape and the effect of --merge-sentence-answers.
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


def run(args):
    return subprocess.run([sys.executable] + args, capture_output=True,
                          text=True, cwd=GTED)


tmp = tempfile.mkdtemp()
out = os.path.join(tmp, "paper")
os.makedirs(out)
tex = os.path.join(tmp, "paper.tex")
open(tex, "w").write(
    "Let $x=1$. the map is onto. And it holds.\n")

# ---- 1. the run produces a doubtful boundary -----------------------------
r = run([os.path.join(SCRIPTS, "normalize.py"), tex,
         "-o", os.path.join(out, "normalized.tex")])
check("1. normalize runs", r.returncode == 0, r.stderr[-200:])
r = run([os.path.join(SCRIPTS, "latex2nl.py"),
         os.path.join(out, "normalized.tex"), "-o", out, "--canonical"])
check("1b. latex2nl runs", r.returncode == 0, r.stderr[-200:])
todo_path = os.path.join(out, "sentence_todo.json")
todo = json.load(open(todo_path, encoding="utf-8"))["items"]
check("1c. the lower-case stop is doubtful", len(todo) >= 1, str(todo)[:120])

# ---- 2. dry run writes nothing ------------------------------------------
import ask_boundaries as A  # noqa: E402
answers_path = os.path.join(tmp, "answers.json")
r = A.main([todo_path, "-o", answers_path, "--dry-run"])
check("2. dry run writes no answer file",
      r == 0 and not os.path.exists(answers_path))

# ---- 3. a stubbed model answers, and the file is the shape latex2nl reads
import pending_names as P  # noqa: E402

def stub(cfg, user, timeout=180, system=""):
    return "1: join\n2: split\n3: split\n"

P.call_model = stub
r = A.main([todo_path, "-o", answers_path, "--backend", "local-openai"])
doc = json.load(open(answers_path, encoding="utf-8"))
check("3. answers are written", r == 0 and doc["items"], str(doc)[:150])
check("3b. only join/split",
      all(it["answer"] in ("join", "split") for it in doc["items"]),
      str(doc["items"])[:150])
check("3c. each answer names its model",
      all(it.get("model") and it.get("source") == "model"
          for it in doc["items"]), str(doc["items"])[:150])

# ---- 5. an unusable answer is not written -------------------------------
bad_path = os.path.join(tmp, "bad_answers.json")
P.call_model = lambda cfg, user, timeout=180, system="": "1: maybe\n"
r = A.main([todo_path, "-o", bad_path, "--backend", "local-openai"])
check("5. a reply with no valid answer writes nothing",
      not os.path.exists(bad_path), "rc=%d" % r)
P.call_model = stub

# ---- 4. merging changes the sentence stream ------------------------------
before = [json.loads(l)["text"] for l in
          open(os.path.join(out, "sentences.jsonl"), encoding="utf-8")]
r = run([os.path.join(SCRIPTS, "latex2nl.py"),
         os.path.join(out, "normalized.tex"), "-o", out, "--canonical",
         "--merge-sentence-answers", answers_path])
after = [json.loads(l)["text"] for l in
         open(os.path.join(out, "sentences.jsonl"), encoding="utf-8")]
check("4. the join merged two sentences",
      len(after) < len(before), "%d -> %d" % (len(before), len(after)))
check("4b. the stop that was not a stop is gone",
      not any(t.startswith("the map") for t in after), str(after)[:160])

shutil.rmtree(tmp, ignore_errors=True)
bad = [x for x in RESULTS if not x[1]]
print("\n%d green, %d red" % (len(RESULTS) - len(bad), len(bad)))
sys.exit(1 if bad else 0)
