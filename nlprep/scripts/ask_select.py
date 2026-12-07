#!/usr/bin/env python3
"""Ask the selection questions and write the answers back.

selection.py leaves a question in selection_llm_todo.json whenever the wording does not
settle a decision.  This script asks a model in fixed batches and writes answers to
selection_answers.json; --merge re-runs selection.py with that file, which fills only the
empty places (answers are keyed by the question's id).

    python3 ask_select.py --run OUT               # what is open, by kind
    python3 ask_select.py --run OUT --answer      # ask the model
    python3 ask_select.py --run OUT --merge       # re-run selection.py with answers

The evidence in a question is a list of sentence ids; the asker loads
sentences.jsonl from the run and shows the model the actual text (a question without
the sentence is unanswerable).  Answers are checkpointed every fifth batch, so a
killed run loses at most five batches.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import os
import subprocess
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import pending_names as P  # noqa: E402

BATCH = 12
WORKERS = 8
PROMPTS = {
    # The role prompt deliberately names no trigger word: the mechanical rules
    # already handle the unambiguous ones, and paraphrasing them here would ask
    # the model to copy a guess instead of reading the statement.
    "role": ("The item is one sentence of a mathematical statement; you get the whole "
             "statement in order, with the target sentence marked. Say what the target "
             "does: premise (introduces an object, notation or assumption the statement "
             "then uses), leadin (announces the items that follow and asserts nothing "
             "itself), conclusion (asserts the claim, or is the inference drawn from "
             "the premises), continuation (adds a further claim to one already made), "
             "definition (introduces the meaning of a term), or abstain."),
    "purpose": ("Each item is an environment from a paper. Say what it is: assertion, "
                "definition, notation, setup, open (conjecture/question), drop (remark/"
                "example/proof or no mathematical statement), or abstain."),
    "nested": ("An inner environment sits inside an outer one. Should its sentences be "
               "merged into the outer statement (merge), kept separate (separate), or "
               "abstain?"),
    "context": ("For each item say whether understanding the statement needs the "
                "candidate sentence (need), not (not-needed), or abstain."),
    "convention_scope": ("Say how far the convention applies: paper (the whole "
                         "paper), section (its whole section), from-here (only the "
                         "rest of its section, from this sentence on), or abstain."),
    "restated": ("Two statements are compared. Are they the same statement (same), "
                 "different (different), or abstain?"),
    "paragraph": ("Each item is a paragraph of running text, not a theorem "
                  "environment. Answer two fields: kind = definition (defines a "
                  "term or introduces notation needed later), assertion (states a "
                  "result), setup (fixes a standing assumption), argument (needed "
                  "part of a proof or computation), navigation (outline, history, "
                  "motivation), other; keep = yes (needed for formalising the "
                  "statements), no (only argument, motivation, survey or guide), "
                  "abstain."),
}


def load(path, default):
    if not os.path.exists(path):
        return default
    return json.load(open(path, encoding="utf-8"))


def load_sentences(run):
    by_sid, by_unit = {}, {}
    path = os.path.join(run, "sentences.jsonl")
    if not os.path.exists(path):
        return by_sid, by_unit
    for line in open(path, encoding="utf-8"):
        if not line.strip():
            continue
        rec = json.loads(line)
        by_sid[rec["sid"]] = rec
        by_unit.setdefault(rec.get("unit") or "", []).append(rec)
    return by_sid, by_unit


def cut(text, n=240):
    text = " ".join((text or "").split())
    return text[:n] + ("…" if len(text) > n else "")


def evidence_for(item, by_sid, by_unit):
    """Turn the id-only evidence into the text the model needs."""
    ev = item.get("evidence") or {}
    kind = item["kind"]
    out = {}
    if kind == "role":
        sids = ev.get("proposition") or []
        targets = set(ev.get("item_sids") or [])
        out["purpose"] = ev.get("purpose")
        # the model has to see the order: "continuation, but not the first
        # sentence" and "announces the items that follow" are both positional
        rows = []
        for n, sid in enumerate(sids, 1):
            rec = by_sid.get(sid)
            if not rec:
                continue
            rows.append({"n": n, "text": cut(rec.get("text"), 200),
                         "target": sid == item.get("sid"),
                         "item": sid in targets})
        out["statement"] = rows[:10]
        out["note"] = ("the statement, in order; \"target\" is the sentence to "
                       "classify and \"item\" marks the numbered items it may "
                       "announce")
    elif kind == "purpose":
        out["env"] = ev.get("env")
        out["unit"] = ev.get("unit")
        out["first_sentences"] = [cut(by_sid[s].get("text"))
                                  for s in (ev.get("first_sentences") or [])
                                  if s in by_sid][:3]
    elif kind == "context":
        out["statement_sentences"] = [cut(by_sid[s].get("text"))
                                      for s in (ev.get("proposition") or [])
                                      if s in by_sid][:4]
        if ev.get("candidate") in by_sid:
            out["candidate"] = cut(by_sid[ev["candidate"]].get("text"))
    elif kind == "nested":
        for key in ("inner", "outer"):
            recs = by_unit.get(ev.get(key) or "") or []
            if recs:
                out[key] = {"env": recs[0].get("env"),
                            "section": recs[0].get("section"),
                            "sentences": [cut(r.get("text")) for r in recs[:4]]}
    elif kind == "convention_scope":
        sid = ev.get("sentence")
        if sid in by_sid:
            rec = by_sid[sid]
            out["sentence"] = cut(rec.get("text"))
            out["section"] = rec.get("section")
    elif kind == "paragraph":
        out["section"] = ev.get("section")
        out["n_sentences"] = ev.get("n_sentences")
        out["paragraph_sentences"] = [cut(by_sid[s].get("text"))
                                      for s in (ev.get("sids") or [])
                                      if s in by_sid]
    elif kind == "restated":
        for key in ("statement", "later"):
            recs = by_unit.get(ev.get(key) or "") or []
            if recs:
                out[key] = {"env": recs[0].get("env"),
                            "section": recs[0].get("section"),
                            "sentences": [cut(r.get("text")) for r in recs[:4]]}
    return out


def prompt_for(items, by_sid, by_unit):
    lines = [PROMPTS[items[0]["kind"]], ""]
    if items[0]["kind"] == "paragraph":
        lines.append('Answer as JSON: {"answers":[{"id":"<id>","kind":"<kind>",'
                     '"keep":"<yes|no>","confident":"<yes|no>"}]}. Use only the '
                     'listed values. confident=yes only when the evidence makes '
                     'the drop certain.')
    else:
        lines.append('Answer as JSON: {"answers":[{"id":"<id>","answer":"<option>"}]}. '
                     "Use only the listed options, and abstain when unsure.")
    lines += ["", "items:"]
    for it in items:
        lines.append(json.dumps({
            "id": it["id"], "question": it.get("question"),
            "options": it.get("options"),
            "evidence": evidence_for(it, by_sid, by_unit)}, ensure_ascii=False))
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--run", required=True)
    ap.add_argument("--answer", action="store_true")
    ap.add_argument("--merge", action="store_true")
    ap.add_argument("--backend", default=None)
    ap.add_argument("--model", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=WORKERS)
    ap.add_argument("--kind", default=None,
                    help="answer only questions of this kind (e.g. paragraph)")
    a = ap.parse_args(argv)
    todo_path = os.path.join(a.run, "selection_llm_todo.json")
    if not os.path.exists(todo_path):
        print("no selection_llm_todo.json; run selection.py first")
        return 2
    items = (load(todo_path, {}) or {}).get("items") or []
    if a.kind:
        items = [it for it in items if it.get("kind") == a.kind]
    ans_path = os.path.join(a.run, "selection_answers.json")
    answers = (load(ans_path, {}) or {}).get("answers") or {}
    by_sid, by_unit = load_sentences(a.run)

    if not a.answer and not a.merge:
        counts = {}
        for it in items:
            counts[it["kind"]] = counts.get(it["kind"], 0) + 1
        print("%d questions open" % len(items))
        for k in sorted(counts):
            print("  %-18s %d" % (k, counts[k]))
        return 0

    if a.merge:
        if not answers:
            print("no answers to merge")
            return 1
        r = subprocess.run([sys.executable, os.path.join(HERE, "selection.py"),
                            "--run", a.run, "--answers", ans_path],
                           capture_output=True, text=True)
        print(r.stdout.strip() or r.stderr[-400:])
        if r.returncode == 0:
            left = (load(todo_path, {}) or {}).get("items") or []
            if left:
                # answers can open new questions (a purpose answer turns one unit
                # into several statements, which then need role answers)
                print("%d questions are still open; run --answer again" % len(left))
        return r.returncode

    cfg = P.backend_config(a.backend)
    if a.model:
        cfg["model"] = a.model
    open_items = [it for it in items if it["id"] not in answers]
    if a.limit:
        open_items = open_items[:a.limit]
    print("backend %s model %s | %d open of %d"
          % (cfg["backend"], cfg["model"], len(open_items), len(items)),
          flush=True)
    lock = threading.Lock()

    def save():
        tmp = ans_path + ".tmp"
        json.dump({"answers": answers}, open(tmp, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        os.replace(tmp, ans_path)

    def ask(block):
        try:
            text = P.call_model(cfg, prompt_for(block, by_sid, by_unit),
                                timeout=240)
        except Exception as exc:                        # noqa: BLE001
            return block, "error %r" % (exc,)
        got = P._json_from(text) or {}
        out = {}
        want = {it["id"]: it["options"] for it in block}
        for ans in got.get("answers") or []:
            ident = str(ans.get("id") or "")
            if block[0]["kind"] == "paragraph":
                k = str(ans.get("kind") or "").strip()
                kp = str(ans.get("keep") or "").strip()
                cf = str(ans.get("confident") or "").strip()
                if (ident in want
                        and k in ("definition", "assertion", "setup",
                                  "argument", "navigation", "other")
                        and kp in ("yes", "no") and cf in ("yes", "no")):
                    out[ident] = {"kind": k, "keep": kp, "confident": cf}
                continue
            option = str(ans.get("answer") or "").strip()
            if ident in want and option in want[ident] and option != "abstain":
                out[ident] = option
        return block, out

    by_kind = {}
    for it in open_items:
        by_kind.setdefault(it["kind"], []).append(it)
    tasks = []
    for kind, group in by_kind.items():
        for start in range(0, len(group), BATCH):
            tasks.append(group[start:start + BATCH])
    done = 0
    with cf.ThreadPoolExecutor(max_workers=a.workers) as pool:
        futs = [pool.submit(ask, b) for b in tasks]
        for fut in cf.as_completed(futs):
            block, out = fut.result()
            if isinstance(out, str):
                print("  batch failed:", out, flush=True)
                continue
            with lock:
                answers.update(out)
                done += 1
                if done % 5 == 0 or done == len(tasks):
                    save()
                    print("  %d/%d batches, %d answers"
                          % (done, len(tasks), len(answers)), flush=True)
    with lock:
        save()
    print("%d answers -> %s" % (len(answers), ans_path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
