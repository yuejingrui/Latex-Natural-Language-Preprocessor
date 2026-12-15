#!/usr/bin/env python3
"""Build the dependency graph's candidate edges for one run (TREE-PLAN 6.8).

    python3 doc_graph.py --run OUT --out OUT/graph.jsonl

Nodes are propositions, prose paragraphs, abstracts, notes and (when the run has
them) tables, figures, proofs and external citations.  Edges are all candidates:
the seven original kinds plus the ten known kinds from EDGE-SURVEY.md §5.1.  A
candidate edge may be wrong; precision only sets its later ranking weight.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

PLACEHOLDER = re.compile(r"(?:MATH|REF)\d+")
MATH_ONLY = re.compile(r"MATH\d+")
SYMBOL = re.compile(
    r"^(?:[A-Za-z]|\\[A-Za-z]+|\\math(?:cal|bb|frak|sf|rm|bf|it)\{[A-Za-z]{1,3}\})"
    r"(?:[\^_]\{?[0-9A-Za-z+\-]{1,6}\}?)*'{0,2}$")
# A bare one-letter Latin variable ("A", "n", "x") appears in almost every
# statement, so linking on it produces noise, not dependency.  Keep it out of
# the symbol edges; named/subscripted symbols still qualify.
TRIVIAL_SYMBOL = re.compile(r"^[A-Za-z]$")


def informative_symbol(exp):
    return bool(exp) and not TRIVIAL_SYMBOL.match(exp)


ANAPHORA = re.compile(
    r"\b(as above|as before|as in the (previous|above)|by the above|"
    r"in this case|in that case|in the same (way|sense)|"
    r"under these assumptions|the previous (section|result|lemma|theorem|"
    r"proposition|definition|construction|argument)|"
    r"the above|the (morphism|action|map|family|object|space|construction|"
    r"notation|argument) above|"
    r"this (action|map|family|object|space|morphism|construction)|"
    r"these (maps|groups|objects|spaces|constructions)|"
    r"such a (family|map|group|space|object|construction)|"
    r"the same (map|group|object|space|element|construction|argument|notation)|"
    r"the (latter|former)|recall that|see also|cf\.|"
    r"this (section|paper))\b", re.I)
HANDNUM = re.compile(
    r"\b(Lemma|Theorem|Proposition|Corollary|Definition|Remark|Example|"
    r"Equation|Section)\s+(\d+(?:\.\d+)*)", re.I)
ASSUME = re.compile(r"\((H\d+|[★*])\)")
INSEC = re.compile(r"\bin this section\b[^.]{0,40}\blet\b", re.I)
TABLE = re.compile(r"\b(Table|Figure)\s+(\d+)")
EXT = re.compile(r"(?:in the sense of|as defined in|following)\s+\[([A-Za-z0-9]+)\]")
SECREF = re.compile(r"\b(?:see|in|from|by|of)\s+Section\s+(\d+)")
DEF_CUE = (
    re.compile(r"\b(?:is|are)\s+called\s+(?:the\s+|a\s+|an\s+)?([A-Za-z][A-Za-z\- ]{1,30}?)(?=\s+(?:if|when|for|such|with|and|or|that|where|which|of|in|on|to|by)\b|[,.;:]|$|MATH|REF)", re.I),
    re.compile(r"\bwe\s+(?:call|say\s+that)\s+(?:the\s+|a\s+|an\s+)?([A-Za-z][A-Za-z\- ]{1,30}?)(?=\s+(?:if|when|for|such|with|and|or|that|where|which|of|in|on|to|by)\b|[,.;:]|$|MATH|REF)", re.I),
    re.compile(r"\b(?:is|are)\s+said\s+to\s+be\s+(?:the\s+|a\s+|an\s+)?([A-Za-z][A-Za-z\- ]{1,30}?)(?=\s+(?:if|when|for|such|with|and|or|that|where|which|of|in|on|to|by)\b|[,.;:]|$|MATH|REF)", re.I),
    re.compile(r"\bwe\s+define\s+(?:the\s+)?([A-Za-z][A-Za-z\- ]{1,30}?)(?=\s+(?:as|to\s+be|if|when|for|of|with|and|or|that|where|which|in|on|to|by)\b|[,.;:]|$|MATH|REF)", re.I),
    re.compile(r"\b([A-Za-z][A-Za-z\- ]{1,30}?)\s+(?:is|are)\s+called\b", re.I),
    re.compile(r"\bcall\s+(?:the\s+|a\s+|an\s+)?([A-Za-z][A-Za-z\- ]{1,30}?)(?=\s+(?:if|when|for|such|with|and|or|that|where|which|of|in|on|to|by)\b|[,.;:]|$|MATH|REF)", re.I),
    re.compile(r"\blet\s+[A-Za-z][A-Za-z0-9_\-]*\s+be\s+(?:a|an|the)\s+([A-Za-z][A-Za-z\- ]{2,40}?)(?=\s+(?:if|when|for|such|with|and|or|that|where|which|of|in|on|to|by|in)\b|[,.;:]|$|MATH|REF)", re.I),
    re.compile(r"\b[A-Za-z][A-Za-z0-9_\-]*\s+is\s+(?:a|an|the)\s+([A-Za-z][A-Za-z\- ]{2,40}?)(?=\s+(?:if|when|for|such|with|and|or|that|where|which|of|in|on|to|by)\b|[,.;:]|$|MATH|REF)", re.I),
    re.compile(r"^\s*(?:A|An|The)\s+([A-Za-z][A-Za-z\- ]{2,50}?)\s+(?:is|are)\s+(?:a|an|the)\b", re.I),
    re.compile(r"\b([A-Za-z][A-Za-z\- ]{2,40}?)\s+(?:is|are)\s+defined\s+(?:by|as)\b", re.I),
    re.compile(r"\bwe\s+(?:will\s+)?denote\s+(?:the\s+)?([A-Za-z][A-Za-z\- ]{2,40}?)(?=\s+by\b|\s*[,.;:])", re.I),
    re.compile(r"\b([A-Za-z][A-Za-z\- ]{2,40}?)\s+means\s+", re.I),
    re.compile(r"\b([A-Za-z][A-Za-z\- ]{2,40}?)\s+will\s+be\s+called\b", re.I),
    re.compile(r"\bby\s+(?:a|an|the)?\s*([A-Za-z][A-Za-z\- ]{2,40}?),?\s+we\s+(?:will\s+)?mean\b", re.I),
    re.compile(r"\brecall\s+that\s+(?:a|an|the)?\s*([A-Za-z][A-Za-z\- ]{2,40}?)\s+(?:is|are)\b", re.I),
    re.compile(r"\b([A-Za-z][A-Za-z\- ]{2,40}?)\s+(?:is|are)\s+denoted\b", re.I),
    re.compile(r"^\s*(?:A|An|The)?\s*([A-Za-z][A-Za-z\- ]{2,50}?)\s+(?:is|are)\s+called\b", re.I),
    re.compile(r"\bwe\s+say\s+(?:a|an|the)?\s*([A-Za-z][A-Za-z\- ]{2,40}?)\s+is\b", re.I),
    re.compile(r"\b([A-Za-z][A-Za-z\- ]{2,40}?)\s+denotes\b", re.I),
    re.compile(r"\b([A-Za-z][A-Za-z\- ]{2,40}?)\s+stands\s+for\b", re.I),
    re.compile(r"\bwe\s+write\s+(?:the\s+)?([A-Za-z][A-Za-z\- ]{2,40}?)(?=\s+for\b)", re.I),
    re.compile(r"\bthe\s+definition\s+of\s+([A-Za-z][A-Za-z\- ]{2,40}?)\b", re.I),
)
LENIENT = {6, 7}
SETTING = re.compile(
    r"\b(?:in this section|in this paper|throughout (?:this|the) (?:section|paper)|"
    r"through out (?:this|the)? ?(?:paper|section)?|from now on|"
    r"unless otherwise stated|will be assumed to be|assumed to be|"
    r"we will in this paper work with|we always assume|we fix|"
    r"now assume .* throughout this section|throughout)\b",
    re.I)

ARTICLE = re.compile(r"^(?:the|a|an|some|any)\s+", re.I)


def detect_scope(text):
    """paper / section / from-here for a standing assumption sentence."""
    t = (text or "").lower()
    if ("throughout this paper" in t or "in this paper" in t
            or "through out this paper" in t or "we will in this paper" in t):
        return "paper"
    if ("throughout this section" in t or "in this section" in t
            or "through out this section" in t):
        return "section"
    if "from now on" in t or "will be assumed" in t or "assumed to be" in t:
        return "from-here"
    if "in this paper" in t or "in this section" in t or "throughout" in t:
        return "paper" if "paper" in t else "section"
    return "local"

TERM_STOP = re.compile(r"\b(?:the|a|an|this|that|these|those|of|for|with|and|or|to|in|on|by|"
                       r"is|are|be|such|which|where|when|if|then|its|their|his|her)\b", re.I)

KINDS = ("ref", "convention", "context", "restates", "symbol", "anaphora",
         "position", "handnum", "assume-label", "in-section", "proof-notation",
         "symbol-near", "table", "external", "section-ref", "title", "term", "setting",
         "proof-ref")


def load_jsonl(path):
    if not os.path.exists(path):
        return []
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


def load_json(path, default):
    if not os.path.exists(path):
        return default
    return json.load(open(path, encoding="utf-8"))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--run", required=True)
    ap.add_argument("--out", default=None)
    ap.add_argument("--paper", default=None)
    ap.add_argument("--scope-answers", default=None,
                    help="ask_scope.py output; scope of setting sentences")
    a = ap.parse_args(argv)
    run = a.run
    paper = a.paper or os.path.basename(os.path.normpath(run))
    props = load_jsonl(os.path.join(run, "selection.jsonl"))
    prose = load_jsonl(os.path.join(run, "selection_prose.jsonl"))
    sents = {s["sid"]: s for s in load_jsonl(os.path.join(run, "sentences.jsonl"))}
    fmap = {}
    for f in load_json(os.path.join(run, "formulas.json"), []):
        if isinstance(f, dict) and f.get("id"):
            fmap[f["id"]] = f
    scope_answers = {}
    if a.scope_answers and os.path.exists(a.scope_answers):
        for line in open(a.scope_answers, encoding="utf-8"):
            if not line.strip():
                continue
            r = json.loads(line)
            if r.get("paper") == paper and r.get("scope") != "not-setting":
                scope_answers[r["sid"]] = r["scope"]

    nodes, sid_node, order = {}, {}, []

    def add_node(node, sids, section, origin, text=None):
        nodes[node] = {"node": node, "origin": origin, "section": section,
                       "sids": list(dict.fromkeys(sids))}
        order.append(node)
        for sid in sids:
            sid_node.setdefault(sid, node)

    def norm_label(text):
        text = (text or "").strip().lower()
        text = re.sub(r"^(?:thm|lem|prop|cor|def|sec|eq|tab|fig|rem|ex)[:.\-]",
                      "", text)
        return text

    def node_text(node):
        return " ".join(sents[s].get("text") or "" for s in nodes[node]["sids"]
                        if s in sents)

    for p in props:
        sids = [x["sid"] for x in p.get("sentences") or []]
        for it in p.get("items") or []:
            sids.extend(it.get("sids") or [])
        add_node("prop:" + p["id"], sids, p.get("section") or "", "prop")
    for r in prose:
        origin = "abstract" if not (r.get("section") or "") else "prose"
        add_node(r.get("node") or ("prose:" + r["unit"]), r.get("sids") or [],
                 r.get("section") or "", origin)
    covered = {sid for n in nodes.values() for sid in n["sids"]}
    extra = collections.OrderedDict()
    for sid, s in sents.items():
        if sid in covered:
            continue
        env = (s.get("env") or "").lower()
        if env in ("remark", "example", "note", "footnote", "proof", "table",
                   "figure", "prose", "item"):
            extra.setdefault((env, s.get("unit") or sid), []).append(sid)
    for (env, unit), sids in extra.items():
        origin = {"proof": "proof", "table": "table", "figure": "figure",
                  "prose": "prose", "item": "prose"}.get(env, "note")
        add_node("unit:" + unit, sids, (sents[sids[0]].get("section") or ""),
                 origin)

    edges = []

    def edge(frm, to, kind, evidence):
        if frm == to or frm not in nodes or to not in nodes:
            return
        edges.append({"from": frm, "to": to, "kind": kind,
                      "status": "candidate", "evidence": evidence})

    # --- original seven -----------------------------------------------------
    ref_target = {}
    for p in props:
        for c in p.get("carried") or []:
            ref = c.get("ref")
            target = "prop:" + (c.get("target") or "")
            if ref and target in nodes:
                ref_target[ref] = target
    for p in props:
        for c in p.get("carried") or []:
            target = "prop:" + (c.get("target") or "")
            if target in nodes:
                edge("prop:" + p["id"], target, "ref",
                     {"ref": c.get("ref"), "sids": c.get("sids")})
    for node, info in nodes.items():
        if info["origin"] not in ("prose", "abstract", "note", "proof"):
            continue
        text = node_text(node)
        for m in PLACEHOLDER.finditer(text):
            if m.group(0) in ref_target:
                edge(node, ref_target[m.group(0)], "ref", {"ref": m.group(0)})
    for p in props:
        for c in p.get("conventions") or []:
            target = sid_node.get(c.get("sid"))
            if target:
                scope = detect_scope((sents.get(c.get("sid")) or {}).get("text") or "")
                edge("prop:" + p["id"], target, "convention",
                     {"sid": c.get("sid"), "why": c.get("why"), "scope": scope})
        for c in (p.get("context") or []) + (p.get("context_candidates") or []):
            target = sid_node.get(c.get("sid"))
            if target:
                edge("prop:" + p["id"], target, "context",
                     {"sid": c.get("sid"), "why": c.get("why")})
    for p in props:
        target = (p.get("flags") or {}).get("restated_by")
        if target:
            edge("prop:" + p["id"], "prop:" + target, "restates",
                 {"restated_by": target})

    # --- ten known kinds from EDGE-SURVEY 5.1 -------------------------------
    # 1. printed numbers without \ref: map "Lemma 3.1" to a node whose id or
    #    title carries 3.1; unmapped numbers are left to the caller.
    number_node = {}
    for node, info in nodes.items():
        if info["origin"] != "prop":
            continue
        for token in re.findall(r"\d+(?:\.\d+)*", node):
            number_node.setdefault(token, node)
    for node in order:
        for m in HANDNUM.finditer(node_text(node)):
            target = number_node.get(m.group(2))
            if target and target != node:
                edge(node, target, "handnum", {"printed": m.group(0)})

    # 2. assumption labels (H1), (★)
    label_def = {}
    for node in order:
        for m in ASSUME.finditer(node_text(node)):
            label_def.setdefault(m.group(1), node)
    for node in order:
        for m in ASSUME.finditer(node_text(node)):
            target = label_def.get(m.group(1))
            if target and target != node:
                edge(node, target, "assume-label", {"label": m.group(1)})

    # 3. In this section, let ...
    for node in order:
        m = INSEC.search(node_text(node))
        if not m:
            continue
        section = nodes[node]["section"]
        for other in order:
            if other != node and nodes[other]["section"] == section and \
                    nodes[other]["origin"] in ("prop", "note") and \
                    order.index(other) > order.index(node):
                edge(other, node, "in-section", {"phrase": "In this section"})

    # 4. notation introduced in a proof, used later
    proof_nodes = [n for n, i in nodes.items() if i["origin"] == "proof"]
    if proof_nodes:
        first_symbol = {}
        for pn in proof_nodes:
            for sid in nodes[pn]["sids"]:
                for fid in (sents.get(sid) or {}).get("formulas") or []:
                    f = fmap.get(fid)
                    if not f:
                        continue
                    exp = (f.get("expanded") or "").strip()
                    if (SYMBOL.match(exp) and informative_symbol(exp)
                            and exp not in first_symbol):
                        first_symbol[exp] = pn
        for node in order:
            if nodes[node]["origin"] != "prop":
                continue
            seen = set()
            for sid in nodes[node]["sids"]:
                for fid in (sents.get(sid) or {}).get("formulas") or []:
                    f = fmap.get(fid)
                    if not f:
                        continue
                    exp = (f.get("expanded") or "").strip()
                    if (SYMBOL.match(exp) and informative_symbol(exp)
                            and exp in first_symbol):
                        seen.add((exp, first_symbol[exp]))
            for exp, target in sorted(seen):
                edge(node, target, "proof-notation", {"symbol": exp})

    # 5. symbol: first and nearest earlier occurrence (both kept)
    first, prev = {}, {}
    for node in order:
        symbols = set()
        for sid in nodes[node]["sids"]:
            for fid in (sents.get(sid) or {}).get("formulas") or []:
                f = fmap.get(fid)
                exp = (f.get("expanded") or "").strip() if f else ""
                if exp and SYMBOL.match(exp) and informative_symbol(exp):
                    symbols.add(exp)
        for exp in sorted(symbols):
            if exp in first and first[exp] != node:
                edge(node, first[exp], "symbol", {"symbol": exp})
            if exp in prev and prev[exp] not in (node, first.get(exp)):
                edge(node, prev[exp], "symbol-near", {"symbol": exp})
            first.setdefault(exp, node)
            prev[exp] = node

    # 6. anaphora: extended phrase list, same-section previous two nodes
    by_section = collections.defaultdict(list)
    for node in order:
        by_section[nodes[node]["section"]].append(node)
    for section, seq in by_section.items():
        for i, node in enumerate(seq):
            if i:
                edge(node, seq[i - 1], "position", {"section": section})
            m = ANAPHORA.search(node_text(node))
            if m and i:
                for prior in seq[max(0, i - 2):i]:
                    edge(node, prior, "anaphora", {"phrase": m.group(1),
                                                   "section": section})

    # 7. tables and figures: nodes are the table/figure units
    tables = {}
    for node, info in nodes.items():
        if info["origin"] in ("table", "figure"):
            digits = re.findall(r"\d+", node)
            if digits:
                tables.setdefault(digits[-1], node)
    for node in order:
        for m in TABLE.finditer(node_text(node)):
            target = tables.get(m.group(2))
            if target and target != node:
                edge(node, target, "table", {"ref": m.group(0)})

    # 8. external definitions: [BD], [12] -> cite:<key>
    cites = collections.OrderedDict()
    for node in order:
        for m in EXT.finditer(node_text(node)):
            key = m.group(1)
            cites.setdefault("cite:" + key, []).append(node)
    for cnode in cites:
        add_node(cnode, [], "", "cite")
    for cnode, users in cites.items():
        for user in users:
            edge(user, cnode, "external", {"cite": cnode[5:]})

    # 9. printed section references: "see Section 5"
    sec_node = {}
    for node in order:
        m = re.match(r"\s*(\d+)\b", nodes[node]["section"] or "")
        if m and nodes[node]["origin"] in ("prose", "abstract"):
            sec_node.setdefault(m.group(1), node)
    for node in order:
        for m in SECREF.finditer(node_text(node)):
            target = sec_node.get(m.group(1))
            if target and target != node:
                edge(node, target, "section-ref", {"section": m.group(1)})

    # 10. assumption in an environment title
    by_prop = {"prop:" + p["id"]: p for p in props}
    for node, p in by_prop.items():
        title = (p.get("title") or "").strip()
        if not title:
            continue
        tnode = "title:" + node
        add_node(tnode, [], nodes[node]["section"], "title")
        nodes[tnode]["text"] = title
        edge(node, tnode, "title", {"title": title})

    # ref by label: every REFn in any node, resolved through formulas.json
    label_node = {}
    for node, info in nodes.items():
        if info["origin"] != "prop":
            continue
        pid = node[5:]
        label_node.setdefault(norm_label(pid), node)
        label_node.setdefault(norm_label(info.get("id") or ""), node)
    # labels attached to formulas: a referenced equation/theorem label resolves
    # to the node that holds the formula carrying that label
    for node in order:
        for sid in nodes[node]["sids"]:
            for fid in (sents.get(sid) or {}).get("formulas") or []:
                f = fmap.get(fid)
                label = (f or {}).get("label")
                if label:
                    label_node.setdefault(norm_label(label), node)

    for node in order:
        if nodes[node]["origin"] not in ("prop", "prose", "abstract",
                                         "note", "proof"):
            continue
        text = node_text(node)
        for m in PLACEHOLDER.finditer(text):
            f = fmap.get(m.group(0))
            if not f:
                continue
            target = f.get("ref_target")
            if not target:
                continue
            dst = label_node.get(norm_label(target))
            if dst and dst != node:
                edge(node, dst, "ref", {"ref": m.group(0), "label": target})

    # fold the refs inside a proof back to the proposition it proves, so the
    # dependency is a prop -> prop candidate (FL->NL alignment wants that).
    prop_by_label = {p["id"]: "prop:" + p["id"] for p in props}
    proved = {}
    for node in order:
        if nodes[node]["origin"] != "proof":
            continue
        section = nodes[node]["section"] or ""
        m = re.search(
            r"proofs? of (?:theorems?|lemmas?|propositions?|corollaries?)\s+"
            r"((?:th|le|prop|cor)[\w.]+)"
            r"(?:\s+and\s+((?:th|le|prop|cor)[\w.]+))?",
            section, re.I)
        owners = []
        if m:
            for label in (m.group(1).lower(), (m.group(2) or "").lower()):
                if label in prop_by_label:
                    owners.append(prop_by_label[label])
        if not owners and nodes[node]["sids"]:
            first = nodes[node]["sids"][0]
            m2 = re.match(r"s(\d+)$", first)
            if m2:
                want = "s%d" % (int(m2.group(1)) - 1)
                for p in props:
                    sids = [x["sid"] for x in p.get("sentences") or []]
                    for it in p.get("items") or []:
                        sids.extend(it.get("sids") or [])
                    if sids and sids[-1] == want:
                        owners.append("prop:" + p["id"])
        if not owners and nodes[node]["sids"]:
            # fallback: the nearest preceding proposition
            m3 = re.match(r"s(\d+)$", nodes[node]["sids"][0])
            if m3:
                first_num = int(m3.group(1))
                best, best_num = None, -1
                section = nodes[node].get("section") or ""
                for p in props:
                    # only a proposition in the same section can own this proof
                    if (p.get("section") or "") != section:
                        continue
                    sids = [x["sid"] for x in p.get("sentences") or []]
                    for it in p.get("items") or []:
                        sids.extend(it.get("sids") or [])
                    nums = [int(re.match(r"s(\d+)", x).group(1)) for x in sids
                            if re.match(r"s(\d+)", x)]
                    if nums and max(nums) < first_num and max(nums) > best_num:
                        best_num = max(nums)
                        best = "prop:" + p["id"]
                if best:
                    owners.append(best)
        if owners:
            proved[node] = owners
    for node, owners in proved.items():
        for e in list(edges):
            if e["from"] == node and e["kind"] == "ref":
                for owner in owners:
                    edge(owner, e["to"], "proof-ref",
                         {"proof": node, "ref": (e.get("evidence") or {}).get("ref")})

    # definitions/notation: a term or symbol is defined once and used everywhere,
    # so it is a table entry, not a pairwise edge (EDGE-SURVEY 2.4).
    NOTATION_CUE = re.compile(
        r"\b(?:denote[sd]?|write[s]?|written|stand[s]? for|abbreviate[sd]?)\b",
        re.I)

    def expanded(text):
        return MATH_ONLY.sub(
            lambda m: (fmap.get(m.group(0)) or {}).get("expanded") or m.group(0),
            text)

    # (a) English terms from definition cues (raw text, word-based)
    term_node = {}
    term_text = {}
    for node in order:
        text = node_text(node)
        for i, pat in enumerate(DEF_CUE):
            for m in pat.finditer(text):
                raw = m.group(1).strip()
                raw = re.sub(r"\s+", " ", raw).strip(" ,.;:")
                raw = ARTICLE.sub("", raw)
                if len(raw) < 3 or len(raw.split()) > 4:
                    continue
                if i in LENIENT and len(raw.split()) < 2 and "-" not in raw:
                    continue
                key = raw.lower()
                term_node.setdefault(key, [])
                if node not in term_node[key]:
                    term_node[key].append(node)
                term_text.setdefault(key, text)
    use_nodes = collections.defaultdict(list)
    for node in order:
        text = node_text(node).lower()
        for term in term_node:
            if re.search(r"\b" + re.escape(term) + r"\b", text):
                use_nodes[term].append(node)

    # (b) notation symbols: broad capture -- every MATH formula in a sentence that
    # defines notation.  This is deliberately dirty (recall first); precision is for a
    # downstream check, so each entry carries a weight for ranking.
    sym_node = {}
    sym_text = {}
    for node in order:
        text = node_text(node)
        if not NOTATION_CUE.search(text):
            continue
        for m in MATH_ONLY.finditer(text):
            exp = (fmap.get(m.group(0)) or {}).get("expanded")
            if not exp:
                continue
            sym_node.setdefault(exp, [])
            if node not in sym_node[exp]:
                sym_node[exp].append(node)
            sym_text.setdefault(exp, expanded(text))
    sym_use = collections.defaultdict(list)
    for node in order:
        etxt = expanded(node_text(node))
        for sym, dsts in sym_node.items():
            if sym in etxt:
                sym_use[sym].append(node)

    definitions = (
        [{"paper": paper, "type": "term", "term": term,
          "definition_nodes": term_node[term],
          "definition_text": term_text.get(term, "")[:500],
          "use_nodes": use_nodes.get(term, [])}
         for term in sorted(term_node)]
        + [{"paper": paper, "type": "notation", "term": sym,
            "definition_nodes": sym_node[sym],
            "definition_text": sym_text.get(sym, "")[:500],
            "use_nodes": sym_use.get(sym, []),
            "weight": (len(sym_use.get(sym, [])), len(sym))}
           for sym in sorted(sym_node)]
    )

    def link_setting(node, scope, phrase):
        sec = nodes[node]["section"]
        start_i = order.index(node)
        for other in prop_order:
            if other == node:
                continue
            if scope == "local":
                if order.index(other) < start_i:
                    continue
                edge(other, node, "setting",
                     {"phrase": phrase[:60], "scope": scope})
                break
            if scope == "from-here":
                if order.index(other) < start_i or nodes[other]["section"] != sec:
                    continue
            elif scope == "section":
                if nodes[other]["section"] != sec:
                    continue
            edge(other, node, "setting",
                 {"phrase": phrase[:60], "scope": scope})

    prop_order = [n for n in order if nodes[n]["origin"] == "prop"]
    if scope_answers:
        for sid, scope in scope_answers.items():
            node = sid_node.get(sid)
            if node is None:
                continue
            link_setting(node, scope, (sents.get(sid) or {}).get("text") or "")
    else:
        for node in order:
            text = node_text(node)
            m = SETTING.search(text)
            if not m:
                continue
            link_setting(node, detect_scope(m.group(0)), m.group(0))

    seen = set()
    unique = []
    for e in edges:
        k = (e["from"], e["to"], e["kind"])
        if k in seen:
            continue
        seen.add(k)
        unique.append(e)

    out = a.out or os.path.join(run, "graph.jsonl")
    with open(out, "w", encoding="utf-8") as fh:
        for n in nodes.values():
            fh.write(json.dumps({"type": "node", **n}, ensure_ascii=False) + "\n")
        for e in unique:
            fh.write(json.dumps({"type": "edge", **e}, ensure_ascii=False) + "\n")
    defout = os.path.join(os.path.dirname(out), "definitions.jsonl")
    with open(defout, "w", encoding="utf-8") as fh:
        for d in definitions:
            fh.write(json.dumps(d, ensure_ascii=False) + "\n")
    counts = collections.Counter(e["kind"] for e in unique)
    print(json.dumps({"paper": paper, "nodes": len(nodes),
                      "edges": len(unique), "by_kind": dict(counts),
                      "out": out}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
