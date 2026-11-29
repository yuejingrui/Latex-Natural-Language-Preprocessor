#!/usr/bin/env python3
"""Probes for selection.py and the question/answer cycle (SELECTION-PLAN 1-2).

Builds one run directory, checks that the mechanical decisions are exactly the
certain ones, that every other decision is a question of the right kind, that
answers fill only empty places, and that two runs are byte-identical.
"""
import json
import os
import atexit
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPT = os.path.join(ROOT, "scripts", "selection.py")
RESULTS = []


def check(label, ok, detail=""):
    RESULTS.append((label, ok))
    print("  %-58s %s%s" % (label, "green" if ok else "RED",
                            ("  " + detail) if not ok else ""))


def sent(sid, text, unit, env, scope=(1,), formulas=(), enc=(), kind="prose",
         section="1 Introduction"):
    return {"sid": sid, "text": text, "unit": unit, "env": env,
            "section": section, "title": None, "section_scope": list(scope),
            "speech_act": "assertion", "formulas": list(formulas),
            "tokens": text.split(), "words": len(text.split()), "flags": [],
            "content_kind": kind, "enclosing_units": list(enc)}


def formula(fid, kind, ref_kind=None, target=None, label=None, resolved=None):
    rec = {"id": fid, "kind": kind, "role": "term", "expanded": "x", "raw": "x",
           "ref_kind": ref_kind, "ref_target": target, "label": label}
    if resolved is not None:
        rec["resolved_references"] = resolved
    return rec


def write_run(path, sentences, formulas, blocks, status):
    os.makedirs(path)
    with open(os.path.join(path, "sentences.jsonl"), "w", encoding="utf-8") as fh:
        for s in sentences:
            fh.write(json.dumps(s, ensure_ascii=False) + "\n")
    json.dump({"formulas": formulas},
              open(os.path.join(path, "formulas.json"), "w", encoding="utf-8"))
    json.dump(blocks, open(os.path.join(path, "content_blocks.json"), "w",
                           encoding="utf-8"))
    json.dump(status, open(os.path.join(path, "split_status.json"), "w",
                           encoding="utf-8"))


def run(path, answers=None):
    cmd = [sys.executable, SCRIPT, "--run", path, "--paper", "p"]
    if answers:
        cmd += ["--answers", answers]
    r = subprocess.run(cmd, capture_output=True, text=True)
    rows = []
    sel = os.path.join(path, "selection.jsonl")
    if os.path.exists(sel):
        rows = [json.loads(l) for l in open(sel, encoding="utf-8") if l.strip()]
    todo = {}
    tp = os.path.join(path, "selection_llm_todo.json")
    if os.path.exists(tp):
        todo = json.load(open(tp, encoding="utf-8"))
    meta = {}
    mp = os.path.join(path, "selection.meta.json")
    if os.path.exists(mp):
        meta = json.load(open(mp, encoding="utf-8"))
    return r, rows, todo.get("items") or [], meta


# ---- the table drives certain_role -------------------------------------
import importlib.util as _ilu
_spec = _ilu.spec_from_file_location("select_rules", SCRIPT)
_S = _ilu.module_from_spec(_spec)
_spec.loader.exec_module(_S)


def _role(text, purpose="assertion", nxt_item=False, first=False):
    return _S.certain_role({"text": text, "content_kind": "prose"}, purpose,
                           nxt_item, first)[0]


_t = [("Hence MATH1 holds.", "assertion", False, False, "conclusion"),
      ("Then MATH1 holds.", "assertion", False, False, None),
      ("Let G be a group.", "assertion", False, False, "premise"),
      ("We say X is compact.", "assertion", False, False, None),
      ("We say X is compact.", "definition", False, False, "definition"),
      ("Moreover X is open.", "assertion", False, True, None),
      ("Hence X is open.", "assertion", True, False, None),
      ("Let X be a set if Y.", "assertion", False, False, None)]
for text, purpose, nxt, first, want in _t:
    got = _role(text, purpose, nxt, first)
    check("table role %-28r -> %s" % (text[:26], want), got == want, repr(got))

tmp = tempfile.mkdtemp(prefix="probe_select-")
atexit.register(shutil.rmtree, tmp, True)
run1 = os.path.join(tmp, "run")
status = {"pending": {"content": 0, "boundaries": 0, "unresolved": 0}}
sents = [
    sent("s1", "We denote by MATH1 the set of all maps.", "prose#1", "prose"),
    sent("s2", "Throughout this paper, MATH2 is fixed.", "prose#2", "prose"),
    sent("s3", "Throughout, MATH3 is fixed.", "prose#3", "prose"),
    sent("s4", "Let MATH4 be as in REF1.", "thm:a", "theorem",
         formulas=("MATH4", "REF1")),
    sent("s5", "Then", "thm:a", "theorem"),
    sent("s6", "(a) MATH5 holds.", "thm:a/item1", "theorem", formulas=("MATH5",)),
    sent("s7", "(b) MATH6 holds.", "thm:a/item2", "theorem", formulas=("MATH6",)),
    sent("s8", "We use REF2, REF3, REF4 and REF5.", "thm:b", "theorem",
         formulas=("REF2", "REF3", "REF4", "REF5")),
    sent("s9", "A note is attached REF6.", "thm:b", "theorem", formulas=("REF6",)),
    sent("s10", "A prose list item.", "prose#4/item1", "prose"),
    sent("s11", "Some sentence in an unknown environment.", "main#m", "main"),
    sent("s12", "Thanks to everyone.", "acknowledgments#a",
         "acknowledgments"),
    sent("s13", "Outer statement.", "thm:outer", "theorem"),
    sent("s14", "Inner statement.", "thm:inner", "lemma", enc=("thm:outer",)),
    sent("s15", "The main theorem shows that MATH8 is true.", "thm:intro",
         "theorem", formulas=("MATH8",)),
    sent("s16", "The main theorem shows that MATH8 is true.", "thm:later",
         "theorem", formulas=("MATH8",), section="2 Results"),
    # the splitter numbers the lead-in before "(a)" as /item1 too:
    sent("s17", "Let MATH9 be given.", "thm:c/item1", "theorem",
         formulas=("MATH9",)),
    sent("s18", "Then", "thm:c/item1", "theorem"),
    sent("s19", "(a) MATH10 holds.", "thm:c/item2", "theorem",
         formulas=("MATH10",)),
    # a convention that names the whole paper in words
    sent("s20", "Throughout the paper, MATH11 is fixed.", "prose#5", "prose"),
    # one introduction statement restated twice in the body
    sent("s21", "Every compact set is closed and bounded.", "thm:r", "theorem",
         formulas=("MATH12",)),
    sent("s22", "Every compact set is closed and bounded.", "thm:r2",
         "theorem", formulas=("MATH12",), section="3 Results"),
    sent("s23", "Every compact set is closed and bounded.", "thm:r3",
         "theorem", formulas=("MATH12",), section="4 Results"),
    # ",where" without the space must not raise
    sent("s24", "The value MATH13 is the sum,where MATH14 is fixed.",
         "thm:w", "theorem", formulas=("MATH13", "MATH14")),
    # from-here: a convention with no stated scope sits between two statements;
    # only the later one may carry it, and only when the answer says from-here.
    # Its content_kind is formula_only so that it is not also a prose paragraph.
    sent("s25", "The value MATH15 is fixed.", "thm:before", "theorem",
         formulas=("MATH15",), section="5 Later"),
    sent("s26", "Henceforth, MATH16 is fixed.", "prose#6", "prose",
         formulas=("MATH16",), kind="formula_only", section="5 Later"),
    sent("s27", "Then MATH17 holds.", "thm:after", "theorem",
         formulas=("MATH17",), section="5 Later"),
]
forms = [
    formula("MATH1", "display", label="eq:1"),
    formula("MATH2", "inline"), formula("MATH3", "inline"),
    formula("MATH4", "display"), formula("MATH5", "display"),
    formula("MATH6", "display"), formula("MATH8", "display"),
    formula("REF1", "ref", "ref", "thm:b"),
    formula("REF2", "ref", "ref", "thm:a"),
    formula("REF3", "ref", "ref", "thm:a/item2"),
    formula("REF4", "ref", "ref", "eq:1"),
    formula("REF5", "ref", "ref", "no:such"),
    formula("REF6", "ref", "content"),
    formula("MATH9", "display"), formula("MATH10", "display"),
    formula("MATH11", "inline"), formula("MATH12", "display"),
    formula("MATH13", "inline"), formula("MATH14", "inline"),
    formula("MATH15", "inline"), formula("MATH16", "inline"),
    formula("MATH17", "inline"),
]
blocks = [{"id": "content1", "kind": "footnote", "status": "parsed",
           "anchor_ref": "REF6", "raw": "\\footnote{a note}"}]
write_run(run1, sents, forms, blocks, status)
r, rows, todo, meta = run(run1)
by_id = {p["id"]: p for p in rows}
kinds = {}
for it in todo:
    kinds.setdefault(it["kind"], []).append(it)

check("1. the run succeeds", r.returncode == 0, (r.stdout + r.stderr)[-200:])
check("2. items merge, and their sentences are items",
      [it["unit"] for it in by_id["thm:a"]["items"]] == ["thm:a/item1",
                                                         "thm:a/item2"]
      and {x["sid"] for x in by_id["thm:a"]["sentences"]} == {"s4", "s5"},
      str(by_id["thm:a"]))
roles = {x["sid"]: x.get("role") for p in rows for x in p["sentences"]}
check("3. a bare Then before items is a leadin", roles.get("s5") == "leadin",
      str(roles))
check("4. a sentence-initial Let is a premise", roles.get("s4") == "premise",
      str(roles))
check("5. an ambiguous sentence is a role question",
      roles.get("s8") is None
      and any(it["sid"] == "s8" for it in kinds.get("role", [])),
      str(roles.get("s8")))
check("6. an unknown environment is a purpose question, not a proposition",
      "main#m" not in by_id
      and any(it["unit"] == "main#m" for it in kinds.get("purpose", [])),
      str(list(by_id)))
check("7. acknowledgments are dropped", "acknowledgments#a" not in by_id,
      str(list(by_id)))
check("8. context is a candidate plus a question, not a decision",
      any(c["sid"] == "s1" for c in by_id["thm:a"]["context_candidates"])
      and by_id["thm:a"]["context"] == []
      and any(it["kind"] == "context" and it["sid"] == "s1" for it in todo),
      str(by_id["thm:a"]["context_candidates"]))
check("9. an explicit convention scope is mechanical",
      any(c["sid"] == "s2" and c["by"] == "rule"
          for c in by_id["thm:a"]["conventions"]),
      str(by_id["thm:a"]["conventions"]))
check("10. a convention without a scope is a question",
      any(it["kind"] == "convention_scope" for it in todo)
      and not any(c["sid"] == "s3" for c in by_id["thm:a"]["conventions"]),
      str([c["sid"] for c in by_id["thm:a"]["conventions"]]))
check("11. a nested unit is a question",
      any(it["kind"] == "nested" and it["unit"] == "thm:inner" for it in todo),
      str(kinds.get("nested")))
check("12. an introduction restatement is a question",
      by_id["thm:intro"]["flags"]["restated_by"] is None
      and any(it["kind"] == "restated" for it in todo),
      str(by_id["thm:intro"]["flags"]))

carried = by_id["thm:b"]["carried"]
para_q = [it for it in todo if it["kind"] == "paragraph"]
check("12b. an untouched prose paragraph is a paragraph question",
      len(para_q) == 1 and para_q[0]["unit"] == "prose#4/item1",
      str([(it["kind"], it["unit"]) for it in todo if it["kind"] == "paragraph"]))

check("13. unit, item and formula targets are carried",
      {c["kind"] for c in carried} == {"unit", "item", "formula"},
      str(carried))
check("14. an unknown target is recorded",
      by_id["thm:b"]["unresolved_refs"] == ["no:such"],
      str(by_id["thm:b"]["unresolved_refs"]))
check("15. a parsed footnote is carried",
      by_id["thm:b"]["footnotes"] == [{"ref": "REF6", "block": "content1"}],
      str(by_id["thm:b"]["footnotes"]))

# ---- the four fixes of the 11-27 review --------------------------------
check("17. a lead-in inside /item1 is not an item",
      [it["unit"] for it in by_id["thm:c"]["items"]] == ["thm:c/item2"]
      and {x["sid"] for x in by_id["thm:c"]["sentences"]} == {"s17", "s18"},
      str(by_id["thm:c"])[:180])
roles2 = {x["sid"]: x.get("role") for p in rows for x in p["sentences"]}
check("18. the premise and the Then of that lead-in get roles",
      roles2.get("s17") == "premise" and roles2.get("s18") == "leadin",
      str({k: roles2.get(k) for k in ("s17", "s18")}))
check("19. 'throughout the paper' needs no scope question",
      any(c["sid"] == "s20" and c["by"] == "rule" and c["scope"] == []
          for p in rows for c in p["conventions"])
      and not any(it["kind"] == "convention_scope" and it["sid"] == "s20"
                  for it in todo),
      str([c["sid"] for p in rows for c in p["conventions"]]))
intro_q = [it for it in todo if it["kind"] == "restated"
           and it["evidence"].get("statement") == "thm:r"]
check("20. one restatement with two candidates is two questions",
      len(intro_q) == 2 and len({it["id"] for it in intro_q}) == 2,
      str([(it["id"], it["evidence"].get("later")) for it in intro_q]))
check("21. ',where' without a space does not raise and is marked",
      r.returncode == 0
      and [x.get("has_where") for p in rows for x in p["sentences"]
           if x["sid"] == "s24"] == [True],
      (r.returncode, r.stderr[-160:]))

# determinism
before = open(os.path.join(run1, "selection.jsonl"), "rb").read()
run(run1)
check("16. two runs are byte-identical",
      before == open(os.path.join(run1, "selection.jsonl"), "rb").read())

# ---- answers fill only the empty places ---------------------------------
ans = {}
for it in todo:
    if it["kind"] == "role" and it["sid"] == "s8":
        ans[it["id"]] = "conclusion"
    elif it["kind"] == "purpose" and it["unit"] == "main#m":
        ans[it["id"]] = "assertion"
    elif it["kind"] == "context" and it["sid"] == "s1":
        ans[it["id"]] = "need"
    elif it["kind"] == "convention_scope" and it["sid"] == "s3":
        ans[it["id"]] = "section"
    elif it["kind"] == "convention_scope" and it["sid"] == "s26":
        ans[it["id"]] = "from-here"
    elif it["kind"] == "nested" and it["unit"] == "thm:inner":
        ans[it["id"]] = "merge"
    elif it["kind"] == "restated":
        ans[it["id"]] = "same"
    elif it["kind"] == "paragraph":
        ans[it["id"]] = {"kind": "assertion", "keep": "yes"}
ans_path = os.path.join(run1, "selection_answers.json")
json.dump({"answers": ans}, open(ans_path, "w"), ensure_ascii=False)
r2, rows2, todo2, meta2 = run(run1, ans_path)
by2 = {p["id"]: p for p in rows2}
roles2 = {x["sid"]: (x.get("role"), x.get("role_by"))
          for p in rows2 for x in p["sentences"]}
check("17. an answer fills the role with by=model",
      roles2.get("s8") == ("conclusion", "model"), str(roles2.get("s8")))
check("18. an answered purpose creates the proposition",
      by2.get("main#m", {}).get("purpose") == "assertion", str(list(by2)))
check("19. an answered context joins the context",
      any(c["sid"] == "s1" and c["by"] == "model"
          for c in by2["thm:a"]["context"]),
      str(by2["thm:a"]["context"]))
check("20. an answered convention scope attaches the convention",
      any(c["sid"] == "s3" and c["by"] == "model"
          for c in by2["thm:a"]["conventions"]),
      str(by2["thm:a"]["conventions"]))
check("21. an answered nested unit merges",
      any(x["sid"] == "s14" and x.get("nested") and x.get("by") == "model"
          for x in by2["thm:outer"]["sentences"]),
      str(by2["thm:outer"]["sentences"]))
check("22. an answered restatement is written",
      by2["thm:intro"]["flags"]["restated_by"] == "thm:later",
      str(by2["thm:intro"]["flags"]))
check("23. answered questions leave the todo",
      len(todo2) < len(todo), "%d -> %d" % (len(todo), len(todo2)))
prose_path = os.path.join(run1, "selection_prose.jsonl")
prose_rows = ([json.loads(l) for l in open(prose_path, encoding="utf-8")
               if l.strip()] if os.path.exists(prose_path) else [])
check("24b. a kept paragraph goes to selection_prose.jsonl",
      len(prose_rows) == 1 and prose_rows[0]["unit"] == "prose#4/item1"
      and prose_rows[0]["kind"] == "assertion",
      str(prose_rows))

check("24. a rule role is not overwritten",
      roles2.get("s4") == ("premise", "rule"), str(roles2.get("s4")))

# ---- from-here: the answer must reach the right statements --------------
def conv_sids(rows_by_id, pid):
    return [c["sid"] for c in rows_by_id.get(pid, {}).get("conventions") or []]


check("26. a from-here convention skips the statement before it",
      "s26" in conv_sids(by2, "thm:after")
      and "s26" not in conv_sids(by2, "thm:before"),
      "after=%s before=%s" % (conv_sids(by2, "thm:after"),
                              conv_sids(by2, "thm:before")))

# the same question answered "section" must reach both, otherwise the check
# above would pass even if from-here were ignored
run3 = os.path.join(tmp, "section_scope")
os.makedirs(run3)
for name in ("sentences.jsonl", "formulas.json", "content_blocks.json",
             "split_status.json"):
    shutil.copy(os.path.join(run1, name), os.path.join(run3, name))
ans3 = dict(ans)
for it in todo:
    if it["kind"] == "convention_scope" and it["sid"] == "s26":
        ans3[it["id"]] = "section"
ans3_path = os.path.join(run3, "selection_answers.json")
json.dump({"answers": ans3}, open(ans3_path, "w"), ensure_ascii=False)
r4, rows4, _todo4, _meta4 = run(run3, ans3_path)
by4 = {p["id"]: p for p in rows4}
check("27. the same convention answered 'section' reaches both statements",
      "s26" in conv_sids(by4, "thm:before")
      and "s26" in conv_sids(by4, "thm:after"),
      "before=%s after=%s" % (conv_sids(by4, "thm:before"),
                              conv_sids(by4, "thm:after")))

# ---- a paper that must be skipped --------------------------------------
run2 = os.path.join(tmp, "pending")
write_run(run2, [sent("s1", "One sentence.", "prose#1", "prose"),
                 sent("s2", "Another.", "prose#2", "prose")],
          [], [], {"pending": {"content": 2}})
r3, rows3, todo3, meta3 = run(run2)
check("25. a paper that did not split is skipped",
      rows3 == [] and meta3.get("skipped") == "paper-pending", str(meta3))

bad = [x for x in RESULTS if not x[1]]
print("\n%d green, %d red" % (len(RESULTS) - len(bad), len(bad)))
sys.exit(1 if bad else 0)
