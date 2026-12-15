#!/usr/bin/env python3
"""Select what a paper keeps: statements, their candidates, and the questions.

Implements rules 1-11 of SELECTION-PLAN.md, under its first principle: only
structural facts and sentence-initial triggers are decided here, and everything
else becomes a question in selection_llm_todo.json.

    python3 selection.py --run OUT
    python3 selection.py --run OUT --answers OUT/selection_answers.json

Standard library only; no model call, no downstream import.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from collections import OrderedDict

KEEP = ("assertion", "definition", "notation", "setup", "open")
DROP = ("remark", "example", "note", "proof", "prose", "item", "caption",
        "footnote", "footnotetext", "symbolfootnote",
        "acknowledgments", "acknowledgements")
EXACT = {
    "theorem": "assertion", "lemma": "assertion", "proposition": "assertion",
    "corollary": "assertion", "claim": "assertion", "sublemma": "assertion",
    "fact": "assertion", "observation": "assertion",
    "definition": "definition",
    "notation": "notation", "convention": "notation", "terminology": "notation",
    "assumption": "setup", "hypothesis": "setup", "setting": "setup",
    "setup": "setup",
    "conjecture": "open", "question": "open",
}
ITEM_RE = re.compile(r"^(.*?)/item(\d+)$")
LABEL_RE = re.compile(r"^\s*(?:\((?:\w{1,4})\)|[A-Za-z0-9]{1,4}\.)\s+")
CONV_RE = re.compile(r"^(Throughout|Henceforth|From now on|"
                     r"Unless otherwise stated)\b", re.I)
CTX_RE = re.compile(r"^(Let|Denote|Write|Define|Fix|Throughout|Henceforth|"
                    r"From now on|Unless otherwise|We denote|We write|"
                    r"We define|We say)\b|\b(we say|is called)\b", re.I)
DEF_RE = re.compile(r"\b(we say|is called|is said to be)\b", re.I)
ROLE_OPTIONS = ["premise", "conclusion", "continuation", "definition",
                "leadin", "abstain"]
PURPOSE_OPTIONS = ["assertion", "definition", "notation", "setup", "open",
                   "drop", "abstain"]
NESTED_OPTIONS = ["merge", "separate", "abstain"]
CONTEXT_OPTIONS = ["need", "not-needed", "abstain"]
SCOPE_OPTIONS = ["paper", "section", "from-here", "abstain"]
RESTATED_OPTIONS = ["same", "different", "abstain"]
PARAGRAPH_KINDS = ("definition", "assertion", "setup", "argument",
                   "navigation", "other")
PARAGRAPH_KEEP = ("yes", "no", "abstain")
PARAGRAPH_Q = "What kind of paragraph is this, and is it needed?"

DEF_MARK = re.compile(
    r"\b(we (denote|say|call|write|set|define|use the notation)|is called|"
    r"are called|let [^.]{0,40} be)\b", re.I)
OUTLINE = re.compile(
    r"^\s*(the paper is organized as follows|the paper is structured|"
    r"the rest of this (paper|article)|in section\s+(?:ref\d+|\d+)\s+we|"
    r"in the next section)", re.I)
HEADING_DROP = re.compile(r"acknowledg|funding|author|thanks", re.I)
CLAIM = re.compile(
    r"\b(reduce|reduces|reduced|prove|proves|proved|show|shows|shown|establish|"
    r"establishes|obtain|obtains|obtained|derive|derives|derived|hope|hopes|"
    r"question|questions|conjecture|conjectures|problem|problems|goal|aim|"
    r"announce|announces|checked|check|verified|verify|satisfies|satisfy|"
    r"holds|hold|classified|classify|understood|understand)\b", re.I)


def mechanical_drop(ss):
    """Return a dropped_by value when a paragraph can certainly be dropped."""
    text = " ".join((x.get("text") or "") for x in ss)
    low = text.lower()
    section = (ss[0].get("section") or "")
    if HEADING_DROP.search(section):
        return "heading"
    has_math = bool(re.search(r"\b(?:MATH|REF)\d+", text))
    has_def = bool(DEF_MARK.search(low))
    if not has_math and not has_def and OUTLINE.search(low):
        return "outline"
    if (not has_def and "REF" in text and "MATH" not in text
            and not re.search(r"\b(theorem|lemma|proposition|corollary|"
                              r"definition|claim)\b", low)
            and not CLAIM.search(low)):
        return "citations"
    return None

LEDGER_KINDS = ("select:no-purpose", "select:role-pending",
                "select:ref-unresolved", "select:paper-pending",
                "select:self-enclosed", "select:llm-pending",
                "select:paragraph-pending")


def purpose_of(env):
    e = (env or "").strip().lower().rstrip("*")
    if e in EXACT:
        return EXACT[e]
    if e in DROP:
        return e
    return None


def prefix(a, b):
    return list(a or []) == list(b or [])[:len(a or [])]


def strip_label(text):
    return LABEL_RE.sub("", text or "", 1)


def qid(kind, paper, unit, sid, question, extra=""):
    """Identity of one question.

    ``extra`` carries whatever else tells two questions of the same kind apart:
    the sentence text, so that re-splitting invalidates a stale answer even when
    the ids did not move, and the later statement's id for a restated pair.
    """
    raw = "|".join([kind, paper, unit or "", sid or "", question, extra])
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


MARKER_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                           "data", "selection_markers.json")
_MARKERS = None


def role_markers():
    """The certain role markers from data/selection_markers.json, compiled."""
    global _MARKERS
    if _MARKERS is None:
        order = {"definition": 0, "conclusion": 1, "continuation": 2,
                 "premise": 3}
        out = []
        try:
            table = json.load(open(MARKER_PATH, encoding="utf-8"))
        except OSError:
            table = []
        for m in table:
            if m.get("certainty") != "certain":
                continue
            if m.get("kind") not in order:
                continue
            out.append((order[m["kind"]], m["kind"], m.get("position", "initial"),
                        re.compile(m["regex"], re.I)))
        out.sort(key=lambda x: x[0])
        _MARKERS = out
    return _MARKERS


def certain_role(sent, purpose_name, nxt_is_item, is_first):
    """Rule 4: structural facts, then the certain markers of the table.

    The table is data/selection_markers.json; only certainty:certain role markers
    are used, and their conditions are applied here (a definition only in a
    definition unit, a continuation not first, a conclusion not directly before
    the items it would announce, a premise without if/then/unless/whenever).
    """
    kind = sent.get("content_kind")
    if kind == "formula_only":
        return "formula", None
    if kind == "reference_only":
        return "reference", None
    text = strip_label(sent.get("text") or "")
    low = text.lower()
    if nxt_is_item and (re.fullmatch(r"then[:.]?", low)
                        or (low.startswith("then") and "the following" in low
                            and low.rstrip().endswith(":"))):
        return "leadin", None
    for _order, mkind, position, rx in role_markers():
        if mkind == "definition":
            if purpose_name != "definition":
                continue
        else:
            if purpose_name == "definition":
                continue
        if mkind == "continuation" and is_first:
            continue
        if mkind == "conclusion" and nxt_is_item:
            # the table's condition: "后面不是紧跟条目"; an announcement ending
            # in a colon was already taken as a leadin above, anything else is
            # ambiguous and becomes a question
            continue
        if mkind == "premise" and re.search(
                r"\b(if|then|unless|whenever)\b", low):
            continue
        target = text if position == "whole" else low
        if rx.search(target):
            return mkind, None
    return None, "no certain marker"


def load_run(out):
    def read(name, default):
        path = os.path.join(out, name)
        if not os.path.exists(path):
            return default
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)

    sents = []
    path = os.path.join(out, "sentences.jsonl")
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            if line.strip():
                sents.append(json.loads(line))
    doc = read("formulas.json", {"formulas": []})
    forms = doc["formulas"] if isinstance(doc, dict) else doc
    return sents, forms, read("content_blocks.json", []), read("split_status.json", {})


def load_answers(path):
    if not path or not os.path.exists(path):
        return {}
    doc = json.load(open(path, encoding="utf-8"))
    ans = doc.get("answers") or {}
    return {k: v for k, v in ans.items() if v and v != "abstain"}


def _question(kind, paper, unit, sid, question, options, evidence, answers,
              questions, extra=""):
    ident = qid(kind, paper, unit, sid, question, extra)
    answer = answers.get(ident)
    if answer in options:
        return answer, None
    # the same question can be reached from several item units of one base;
    # keep one copy
    if any(q["id"] == ident for q in questions):
        return None, ident
    questions.append({"id": ident, "kind": kind, "paper": paper, "unit": unit,
                      "sid": sid, "question": question, "options": options,
                      "evidence": evidence, "answer": None})
    return None, ident


def select(out, paper, answers=None):
    answers = answers or {}
    sents, forms, blocks, status = load_run(out)
    questions, issues = [], {k: [] for k in LEDGER_KINDS}
    meta = {"paper": paper, "sentences": len(sents), "formulas": len(forms),
            "propositions": 0, "purposes": {}, "items": 0, "roles": {},
            "roles_pending": 0, "context_candidates": 0, "context_needed": 0,
            "conventions": 0, "convention_scope_pending": 0,
            "nested": 0, "restated_candidates": 0, "carried": {},
            "unresolved_refs": 0, "cites": 0, "footnotes": 0,
            "pending_blocks": 0, "questions": {}, "skipped": None,
            "prose_candidates": 0, "prose_pending": 0,
            "prose_kept": 0, "prose_dropped": 0}

    whole_pending = any(b.get("kind") == "tex_execution"
                        and b.get("status") == "pending" for b in blocks)
    if len(sents) < 10 or whole_pending:
        meta["skipped"] = "paper-pending"
        issues["select:paper-pending"].append({"paper": paper,
                                               "sentences": len(sents)})
        return [], issues, meta, questions

    order = {s["sid"]: i for i, s in enumerate(sents)}
    by_sid = {s["sid"]: s for s in sents}
    by_unit = OrderedDict()
    for s in sents:
        by_unit.setdefault(s.get("unit") or "", []).append(s)

    # ---- rule 2: purpose, exact names only ----------------------------
    # Item units rarely have a base unit of their own: the splitter emits
    # "mthm.1/item1" for every item, with the environment name on the item.
    # Ask once per base (or per unit when it is not an item) and give every
    # item of that base the same answer, instead of asking once per item.
    unit_purpose = OrderedDict()
    dropped_units = set()
    for unit, ss in by_unit.items():
        env = ss[0].get("env")
        pu = purpose_of(env)
        if pu is None:
            m = ITEM_RE.match(unit)
            ask_unit = m.group(1) if m else unit
            ans, ident = _question(
                "purpose", paper, ask_unit, None,
                "What is this environment? (%s)" % (ask_unit,), PURPOSE_OPTIONS,
                {"env": env, "unit": ask_unit,
                 "first_sentences": [x["sid"] for x in ss[:3]]}, answers,
                questions,
                extra="%s|%s" % (env, ask_unit))
            if ans in (None, "drop", "abstain"):
                if ans is None:
                    issues["select:no-purpose"].append(
                        {"paper": paper, "unit": unit, "env": env,
                         "sids": [x["sid"] for x in ss]})
                dropped_units.add(unit)
            else:
                pu = ans
        if pu in DROP:
            dropped_units.add(unit)
        unit_purpose[unit] = pu

    # ---- rule 1: propositions, items merged ---------------------------
    props = OrderedDict()
    for unit, ss in by_unit.items():
        pu = unit_purpose.get(unit)
        m = ITEM_RE.match(unit)
        if m and pu in KEEP:
            base = m.group(1)
            prop = props.get(base)
            if prop is None:
                prop = props[base] = _new_prop(paper, base, ss[0], pu)
                prop["_order"] = order[ss[0]["sid"]]
            # The splitter numbers every piece of a list "/itemN", including the
            # lead-in that comes before "(a)": a piece with no item label is the
            # statement's own text -- a premise, or the "Then" that announces the
            # items -- and must go through the role rules, not be swallowed.
            marked = [x for x in ss if LABEL_RE.match(x["text"] or "")]
            # /item1 may hold the lead-in ("The action satisfies the
            # following:"), which is statement text; /item2 and later are the
            # items themselves even when latex2nl stripped their (a)/(i)
            # labels -- the unit name is the structural evidence.
            items = list(ss) if int(m.group(2)) >= 2 else marked
            item_ids = {x["sid"] for x in items}
            for x in ss:
                if x["sid"] in item_ids:
                    continue
                prop["sentences"].append({"sid": x["sid"]})
            if items:
                prop["items"].append({"unit": unit,
                                      "sids": [x["sid"] for x in items]})
                for x in items:
                    prop["sentences"].append({"sid": x["sid"], "role": "item"})
                meta["items"] += 1
            continue
        if pu in KEEP:
            prop = props.get(unit)
            if prop is None:
                prop = props[unit] = _new_prop(paper, unit, ss[0], pu)
                prop["_order"] = order[ss[0]["sid"]]
            for s in ss:
                prop["sentences"].append({"sid": s["sid"]})
            continue

    props = OrderedDict(sorted(props.items(), key=lambda kv: kv[1]["_order"]))
    for p in props.values():
        p["asserted"] = p["purpose"] != "open"
        meta["purposes"][p["purpose"]] = meta["purposes"].get(p["purpose"], 0) + 1
    meta["propositions"] = len(props)

    # ---- rule 1.4: nested units are questions, not merges -------------
    for s in sents:
        enc = list(s.get("enclosing_units") or [])
        if not enc:
            continue
        own = s.get("unit") or ""
        if own in enc:
            issues["select:self-enclosed"].append({"paper": paper, "unit": own,
                                                   "sid": s["sid"]})
            continue
        outer = next((u for u in enc if u in props), None)
        if outer is None:
            continue
        if own in props:
            ans, _ = _question(
                "nested", paper, own, s["sid"],
                "Is this inner unit part of the outer statement?",
                NESTED_OPTIONS, {"inner": own, "outer": outer}, answers,
                questions)
            meta["nested"] += 1
            if ans == "merge":
                props[outer]["sentences"].append({"sid": s["sid"],
                                                  "nested": True,
                                                  "by": "model"})
                inner = props.get(own)
                if inner is not None:
                    inner["sentences"] = [r for r in inner["sentences"]
                                          if r["sid"] != s["sid"]]
            continue
        if s["sid"] not in props[outer]["owned_by"]:
            props[outer]["owned_by"].append(s["sid"])

    # ---- rule 4: roles, questions where the wording is not enough -----
    for p in props.values():
        first = None
        for i, rec in enumerate(p["sentences"]):
            if first is None:
                first = rec["sid"]
            text = by_sid[rec["sid"]].get("text") or ""
            if rec.get("role") == "item":
                meta["roles"]["item"] = meta["roles"].get("item", 0) + 1
                continue
            nxt = p["sentences"][i + 1] if i + 1 < len(p["sentences"]) else None
            nxt_item = bool(nxt and nxt.get("role") == "item")
            got, why = certain_role(by_sid[rec["sid"]], p["purpose"],
                                    nxt_item, i == 0)
            if got:
                rec["role"] = got
                rec["role_by"] = "rule"
                meta["roles"][got] = meta["roles"].get(got, 0) + 1
                continue
            ans, _ = _question(
                "role", paper, p["id"], rec["sid"],
                "What part does this sentence play in the statement?",
                ROLE_OPTIONS,
                {"proposition": [x["sid"] for x in p["sentences"]],
                 "item_sids": [sid for it in p["items"] for sid in it["sids"]],
                 "purpose": p["purpose"], "why": why}, answers, questions,
                extra=text)
            meta["roles_pending"] += 1
            issues["select:role-pending"].append({"paper": paper,
                                                  "sid": rec["sid"],
                                                  "unit": p["id"]})
            if ans:
                rec["role"] = ans
                rec["role_by"] = "model"
                meta["roles"][ans] = meta["roles"].get(ans, 0) + 1
                meta["roles_pending"] -= 1

    # item units keep only the sentences that really are items
    for p in props.values():
        keep = [rec for rec in p["sentences"] if rec.get("role") != "item"]
        p["sentences"] = keep
        p["items"] = [it for it in p["items"] if it["sids"]]

    # ---- rule 5: context candidates, every one a question -------------
    prose = [s for s in sents if purpose_of(s.get("env")) == "prose"]
    for p in props.values():
        first = order[p["sentences"][0]["sid"]] if p["sentences"] else 0
        scope = p.get("section_scope") or []
        for s in prose:
            if order[s["sid"]] >= first:
                continue
            if not prefix(s.get("section_scope") or [], scope):
                continue
            low = s.get("text") or ""
            if not CTX_RE.search(low):
                continue
            why = ("convention" if CONV_RE.search(low)
                   else "definition" if DEF_RE.search(low)
                   else "fix" if re.match(r"^fix\b", low, re.I)
                   else "notation-introduction")
            p["context_candidates"].append({"sid": s["sid"], "why": why})
            meta["context_candidates"] += 1
            ans, _ = _question(
                "context", paper, p["id"], s["sid"],
                "Does understanding this statement need that sentence?",
                CONTEXT_OPTIONS,
                {"proposition": [x["sid"] for x in p["sentences"]],
                 "candidate": s["sid"]}, answers, questions, extra=low)
            if ans == "need":
                p["context"].append({"sid": s["sid"], "why": why,
                                     "by": "model"})
                meta["context_needed"] += 1

    # ---- rule 6: conventions, scope only when stated ------------------
    convs = []
    for s in prose:
        low = s.get("text") or ""
        if not CONV_RE.search(low):
            continue
        meta["conventions"] += 1
        scope, by, from_here = None, None, False
        if re.search(r"\b(?:in|throughout|for)\s+(?:this|the)\s+"
                     r"(?:paper|article|note|thesis|monograph)\b", low, re.I):
            scope, by = [], "rule"
        elif re.search(r"\b(?:in|throughout|for)\s+(?:this|the)\s+"
                       r"(?:section|subsection|chapter|paragraph)\b", low,
                       re.I):
            scope, by = s.get("section_scope") or [], "rule"
        else:
            ans, _ = _question(
                "convention_scope", paper, s.get("unit") or "", s["sid"],
                "How far does this convention apply? from-here means the rest of "
                "this section, not the whole paper.", SCOPE_OPTIONS,
                {"sentence": s["sid"]}, answers, questions, extra=low)
            meta["convention_scope_pending"] += 1
            # the answer comes back from _question: looking it up again by a
            # rebuilt id does not work, because the id was computed from the
            # longer question above plus the sentence text
            if ans == "paper":
                scope, by = [], "model"
            elif ans == "section":
                scope, by = s.get("section_scope") or [], "model"
            elif ans == "from-here":
                scope, by = s.get("section_scope") or [], "model"
                from_here = True
        convs.append({"sid": s["sid"], "scope": scope, "by": by,
                      "from_here": from_here})
    for p in props.values():
        scope = p.get("section_scope") or []
        first = order[p["sentences"][0]["sid"]] if p["sentences"] else 0
        for c in convs:
            if c["scope"] is None:
                continue
            if not prefix(c["scope"], scope):
                continue
            if c["from_here"] and first <= order[c["sid"]]:
                continue
            p["conventions"].append({"sid": c["sid"], "scope": c["scope"],
                                     "by": c["by"]})

    # ---- rule 7 and 10: references, footnotes -------------------------
    fid_form = {f.get("id"): f for f in forms}
    label_fid, resolved = {}, {}
    for f in forms:
        if f.get("label"):
            label_fid[f["label"]] = f
        for r in f.get("resolved_references") or []:
            if isinstance(r, dict) and r.get("label") and r.get("formula"):
                resolved.setdefault(r["label"], r["formula"])
    item_map = {it["unit"]: it["sids"] for p in props.values()
                for it in p["items"]}
    block_by_ref = {b.get("anchor_ref"): b for b in blocks}
    unit_sids = {}
    for s in sents:
        unit_sids.setdefault(s.get("unit") or "", []).append(s["sid"])
    sent_formulas = {}
    for s in sents:
        for fid in s.get("formulas") or []:
            sent_formulas.setdefault(fid, []).append(s["sid"])

    for p in props.values():
        for sid in [x["sid"] for x in p["sentences"]] + \
                [sid for it in p["items"] for sid in it["sids"]]:
            for fid in by_sid[sid].get("formulas") or []:
                f = fid_form.get(fid)
                if not f:
                    continue
                kind = f.get("ref_kind")
                if kind == "content":
                    b = block_by_ref.get(fid)
                    if b and b.get("kind") in ("footnote", "footnotetext",
                                               "symbolfootnote") \
                            and b.get("status") == "parsed":
                        p["footnotes"].append({"ref": fid, "block": b.get("id")})
                        meta["footnotes"] += 1
                    else:
                        meta["pending_blocks"] += 1
                    continue
                if kind == "cite":
                    p["cites"].append(f.get("ref_target") or "")
                    meta["cites"] += 1
                    continue
                if kind != "ref":
                    continue
                for target in (f.get("ref_target") or "").split(","):
                    target = target.strip()
                    if not target:
                        continue
                    got = _carry(target, props, item_map, label_fid, resolved,
                                 sent_formulas, unit_sids)
                    if got is None:
                        p["unresolved_refs"].append(target)
                        meta["unresolved_refs"] += 1
                        issues["select:ref-unresolved"].append(
                            {"paper": paper, "ref": fid, "target": target})
                    else:
                        got["ref"] = fid
                        p["carried"].append(got)
                        meta["carried"][got["kind"]] = \
                            meta["carried"].get(got["kind"], 0) + 1

    # ---- rule 8: postfix definitions ----------------------------------
    for p in props.values():
        for rec in p["sentences"]:
            text = by_sid[rec["sid"]].get("text") or ""
            parts = re.split(r",\s*where\b", text, maxsplit=1)
            if len(parts) == 2 and re.search(r"(?:MATH|REF)\d+", parts[1]):
                rec["has_where"] = True

    # ---- rule 9: introduction, restatement candidates -----------------
    def words_of(p):
        text = " ".join((by_sid[r["sid"]].get("text") or "")
                        for r in p["sentences"])
        return set(w.lower() for w in re.findall(
            r"[A-Za-z]+", re.sub(r"(?:MATH|REF)\d+", " ", text)))

    intro = [p for p in props.values()
             if "introduction" in (p.get("section") or "").lower()]
    later = [p for p in props.values() if p not in intro]
    for p in props.values():
        p["flags"] = {"in_introduction": p in intro, "restated_by": None,
                      "quoted": None}
    for a in intro:
        wa = words_of(a)
        for b in later:
            wb = words_of(b)
            if not wa or not wb:
                continue
            j = len(wa & wb) / float(len(wa | wb))
            if j < 0.5:
                continue
            meta["restated_candidates"] += 1
            ans, _ = _question(
                "restated", paper, a["id"], None,
                "Are these two statements the same one?", RESTATED_OPTIONS,
                {"statement": a["id"], "later": b["id"], "overlap": round(j, 2)},
                answers, questions, extra=b["id"])
            if ans == "same" and a["flags"]["restated_by"] is None:
                a["flags"]["restated_by"] = b["id"]
                a["flags"]["restated_by_by"] = "model"

    # ---- rule 11: prose paragraphs selection never touches -------------
    touched = set()
    for p in props.values():
        touched.update(x["sid"] for x in p["sentences"])
        touched.update(sid for it in p["items"] for sid in it["sids"])
        touched.update(c["sid"] for c in p.get("context_candidates") or [])
        touched.update(c["sid"] for c in p.get("conventions") or [])
        touched.update(sid for c in p.get("carried") or []
                       for sid in (c.get("sids") or []))
    para_units = OrderedDict()
    for s in sents:
        if (s.get("env") or "").lower() in ("prose", "item"):
            para_units.setdefault(s.get("unit") or "", []).append(s)
    prose = []
    dropped = []
    for unit, ss in para_units.items():
        if any(x["sid"] in touched for x in ss):
            continue
        if all(x.get("content_kind") in ("formula_only", "reference_only")
               for x in ss):
            continue
        text = " ".join(x.get("text") or "" for x in ss)
        ident = qid("paragraph", paper, unit, None, PARAGRAPH_Q, text[:400])
        meta["prose_candidates"] += 1
        # 2026-12-02: no prose paragraph is dropped any more.  The old rules
        # still run, but only to record "would_drop" as a node attribute.
        mech = mechanical_drop(ss)
        would = mech
        ans = answers.get(ident)
        kind = keep = confident = None
        if isinstance(ans, dict) and ans.get("kind") in PARAGRAPH_KINDS:
            kind = ans["kind"]
            keep = ans.get("keep") if ans.get("keep") in ("yes", "no") else None
            confident = ans.get("confident") if ans.get("confident") in (
                "yes", "no") else None
        low = text.lower()
        if (kind in ("navigation", "argument") and keep == "no"
                and confident == "yes" and not CLAIM.search(low)
                and "MATH" not in text):
            would = would or ("model-%s" % kind)
        prose.append({"paper": paper, "unit": unit, "origin": "prose",
                      "node": "prose:" + unit, "kind": kind,
                      "keep": keep, "confident": confident,
                      "would_drop": would,
                      "sids": [x["sid"] for x in ss],
                      "section": ss[0].get("section") or "",
                      "by": "model" if kind else None})
        meta["prose_kept"] += 1
        if kind in ("definition", "setup"):
            pscope = list(ss[0].get("section_scope") or [])
            for p in props.values():
                if not prefix(pscope, p.get("section_scope") or []):
                    continue
                if any(c.get("sid") == ss[0]["sid"]
                       for c in p["context_candidates"]):
                    continue
                p["context_candidates"].append(
                    {"sid": ss[0]["sid"], "why": "paragraph-%s" % kind,
                     "by": "model"})
                ans2, _ = _question(
                    "context", paper, p["id"], ss[0]["sid"],
                    "Does understanding this statement need that sentence?",
                    CONTEXT_OPTIONS,
                    {"proposition": [x["sid"] for x in p["sentences"]],
                     "candidate": ss[0]["sid"],
                     "why": "paragraph-%s" % kind},
                    answers, questions)
                if ans2 == "need":
                    p["context"].append({"sid": ss[0]["sid"],
                                         "why": "paragraph-%s" % kind,
                                         "by": "model"})
                    meta["context_needed"] += 1
        if not kind and not any(q["id"] == ident for q in questions):
            meta["prose_pending"] += 1
            questions.append({"id": ident, "kind": "paragraph", "paper": paper,
                              "unit": unit, "sid": None, "question": PARAGRAPH_Q,
                              "options": list(PARAGRAPH_KINDS) + ["yes", "no",
                                                                 "abstain"],
                              "evidence": {"sids": [x["sid"] for x in ss],
                                           "section": ss[0].get("section") or "",
                                           "n_sentences": len(ss)},
                              "answer": None})
    meta["prose"] = prose
    meta["prose_dropped_list"] = dropped
    if meta["prose_pending"]:
        issues["select:paragraph-pending"].append(
            {"paper": paper, "questions": meta["prose_pending"]})

    meta["questions"] = {}
    for q in questions:
        meta["questions"][q["kind"]] = meta["questions"].get(q["kind"], 0) + 1
    if questions:
        issues["select:llm-pending"].append({"paper": paper,
                                             "questions": len(questions)})
    return [_clean(p) for p in props.values()], issues, meta, questions


def _new_prop(paper, unit, sent, pu):
    return {"paper": paper, "id": unit, "env": sent.get("env"), "purpose": pu,
            "asserted": True, "title": sent.get("title"),
            "section": sent.get("section"),
            "section_scope": sent.get("section_scope") or [],
            "sentences": [], "items": [], "context_candidates": [],
            "context": [], "conventions": [], "carried": [],
            "unresolved_refs": [], "cites": [], "footnotes": [],
            "owned_by": [], "flags": {}}


def _carry(target, props, item_map, label_fid, resolved, sent_formulas,
           unit_sids=None):
    if target in props:
        prop = props[target]
        own = [x["sid"] for x in prop["sentences"]]
        item_sids = [sid for it in prop["items"] for sid in it["sids"]]
        if not own:
            # the statement was split into items only; the reference points at
            # those items, and a unit with no sentences would break the closure
            return {"target": target, "kind": "item", "unit": target,
                    "sids": item_sids}
        # a statement can be a lead-in plus items: carrying only its own
        # sentences would drop the items the reference is really about
        return {"target": target, "kind": "unit", "sids": own + item_sids}
    if target in item_map:
        return {"target": target, "kind": "item", "unit": target,
                "sids": list(item_map[target])}
    if unit_sids and target in unit_sids:
        # a unit of this paper that is not a kept statement (a remark, an
        # example): rule 7 brings its sentences along instead of calling the
        # reference unresolved
        return {"target": target, "kind": "unit", "sids": list(unit_sids[target])}
    for p in props.values():
        for it in p["items"]:
            if it["unit"].startswith(target + "/"):
                return {"target": target, "kind": "item", "unit": it["unit"],
                        "sids": list(it["sids"])}
    if target in label_fid:
        f = label_fid[target]
        return {"target": target, "kind": "formula", "formula": f.get("id"),
                "sids": sent_formulas.get(f.get("id"), [])}
    if target in resolved:
        fid = resolved[target]
        return {"target": target, "kind": "formula", "formula": fid,
                "sids": sent_formulas.get(fid, [])}
    return None


def _clean(p):
    out = {k: p[k] for k in ("paper", "id", "env", "purpose", "asserted",
                             "title", "section", "section_scope", "sentences",
                             "items", "context_candidates", "context",
                             "conventions", "carried", "unresolved_refs",
                             "cites", "footnotes", "owned_by", "flags")}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--run", required=True)
    ap.add_argument("--paper", default=None)
    ap.add_argument("--answers", default=None)
    a = ap.parse_args(argv)
    out = a.run
    paper = a.paper or os.path.basename(os.path.normpath(out))
    lines, issues, meta, questions = select(out, paper, load_answers(a.answers))
    with open(os.path.join(out, "selection.jsonl"), "w", encoding="utf-8") as fh:
        for rec in lines:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    with open(os.path.join(out, "selection_todo.json"), "w", encoding="utf-8") as fh:
        json.dump({"items": issues["select:no-purpose"]}, fh,
                  ensure_ascii=False, indent=1)
    with open(os.path.join(out, "selection_llm_todo.json"), "w",
              encoding="utf-8") as fh:
        json.dump({"items": questions}, fh, ensure_ascii=False, indent=1)
    prose = meta.pop("prose", [])
    dropped = meta.pop("prose_dropped_list", [])
    with open(os.path.join(out, "selection_prose.jsonl"), "w",
              encoding="utf-8") as fh:
        for rec in prose:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    meta["ledger"] = {k: len(v) for k, v in issues.items()}
    meta["llm_pending"] = len(questions)
    with open(os.path.join(out, "selection.meta.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=1)
    print(json.dumps({k: meta.get(k) for k in
                      ("paper", "sentences", "propositions", "items",
                       "roles_pending", "llm_pending", "skipped")},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
