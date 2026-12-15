import gzip
import json
import os
import re

IDS = ["1904.12262", "1912.13253", "2104.02692", "2106.08119", "2202.07772",
       "2203.07696", "2204.10309", "2205.12921", "2206.07804", "2301.12110",
       "2303.17134", "2304.12839", "2305.00246"]
REPO_ROOT = os.path.expanduser("~/formal-overlap")

DECL = re.compile(
    r"(?:^|\n)\s*(?:(?:private|protected|noncomputable|scoped|local)\s+)*"
    r"(?:@\[[^\]]*\]\s+)?"
    r"(theorem|lemma|def|abbrev|structure|inductive|class|instance)\s+"
    r"([A-Za-z_][A-Za-z0-9_\.']*)")
ELEM = re.compile(r"quadEval|matrixCombo|_iff$|_def$|_congr|_conj|_transpose|"
                  r"_smul|_neg|_sub|_add|_zero|_one$|span_eq|_pos$|_le$|_lt$")
STOP = set("""the a an of for and or to in on with by is are be as at from that this
these those we our it its if then so such there exists forall some any all which
where when let given have has been can not no one two three each other also""".split())

def tokens(text):
    text = re.sub(r"MATH\d+|REF\d+", " ", text or "")
    text = re.sub(r"\\[a-zA-Z]+", " ", text)
    out = []
    for w in re.findall(r"[A-Za-z][A-Za-z0-9]{2,}", text):
        w = w.lower()
        if w not in STOP:
            out.append(w)
    return set(out)

def lean_decls(pid):
    year = 2000 + int(pid[:2])
    repo = os.path.join(REPO_ROOT, "formal-papers-%d" % year)
    lean_dir = os.path.join(repo, "arxiv", pid, "Papers", "arxiv_%s" % pid.replace(".", "_"))
    if not os.path.isdir(lean_dir):
        base = os.path.join(repo, "arxiv", pid, "Papers")
        subs = [d for d in os.listdir(base) if os.path.isdir(os.path.join(base, d))]
        lean_dir = os.path.join(base, subs[0]) if subs else None
    if not lean_dir or not os.path.isdir(lean_dir):
        return []
    out = []
    for fname in sorted(os.listdir(lean_dir)):
        if not fname.endswith(".lean"):
            continue
        file = fname.replace(".lean", "")
        text = open(os.path.join(lean_dir, fname), encoding="utf-8").read()
        ms = list(DECL.finditer(text))
        for i, m in enumerate(ms):
            end = ms[i + 1].start() if i + 1 < len(ms) else len(text)
            body = text[m.end():end]
            if file == "Defs" or ELEM.search(m.group(2).rsplit(".", 1)[-1]):
                continue
            out.append((file, m.group(2), body))
    return out

def prop_statements(pid):
    run = "/tmp/align13/%s" % pid
    sents = {}
    for line in open(os.path.join(run, "sentences.jsonl"), encoding="utf-8"):
        if line.strip():
            s = json.loads(line)
            sents[s["sid"]] = s.get("text") or ""
    props = []
    for line in open(os.path.join(run, "selection.jsonl"), encoding="utf-8"):
        if not line.strip():
            continue
        p = json.loads(line)
        sids = [x["sid"] for x in p.get("sentences") or []]
        for it in p.get("items") or []:
            sids.extend(it.get("sids") or [])
        text = " ".join(sents.get(s, "") for s in sids if s in sents)
        props.append((p["id"], text))
    return props

print("%-12s %5s %6s %6s %6s %6s" % ("paper", "props", "leanPL", "match", "recall", "deps"))
tot_lean = tot_ours = tot_hit = 0
for pid in IDS:
    props = prop_statements(pid)
    decls = lean_decls(pid)
    # our proof-ref deps
    G = "/tmp/align13/%s.graph.jsonl" % pid
    pr = set()
    for line in open(G, encoding="utf-8"):
        if not line.strip():
            continue
        e = json.loads(line)
        if e.get("type") == "edge" and e.get("kind") == "proof-ref" \
                and e.get("from", "").startswith("prop:") and e.get("to", "").startswith("prop:"):
            pr.add((e["from"][5:], e["to"][5:]))
    # match props to decls by token overlap
    dtok = [(file, name, tokens(body)) for file, name, body in decls]
    ptok = [(pid2, tokens(text)) for pid2, text in props]
    match = {}
    for pname, pt in ptok:
        best, score = None, 0.0
        for file, dname, dt in dtok:
            if not pt or not dt:
                continue
            inter = len(pt & dt)
            sc = inter / max(1, min(len(pt), len(dt)))
            if sc > score:
                best, score = dname, sc
        if best and score >= 0.34:
            match[pname] = best
    # lean deps among matched decls
    matched = set(match.values())
    hits = 0
    total = 0
    # build decl body map
    dbody = {name: body for file, name, body in decls}
    for pname, dname in match.items():
        body = dbody.get(dname, "")
        lean_deps = set()
        for other_p, other_d in match.items():
            if other_d == dname:
                continue
            if re.search(r"\b%s\b" % re.escape(other_d.rsplit(".", 1)[-1]), body):
                lean_deps.add(other_p)
        if not lean_deps:
            continue
        ours = {t for s, t in pr if s == pname}
        total += len(lean_deps)
        hits += len(lean_deps & ours)
        tot_lean += len(lean_deps)
        tot_hit += len(lean_deps & ours)
    print("%-12s %5d %6d %6d %6s %6d" % (pid, len(props), len(decls), len(match),
                                         ("%d/%d" % (hits, total)) if total else "-",
                                         total))
print("\nOVERALL: %d/%d = %.1f%%" % (tot_hit, tot_lean,
                                     100.0 * tot_hit / tot_lean if tot_lean else 0))
