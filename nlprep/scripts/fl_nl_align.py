import json
import gzip
import os
import re

PID = "2106.08119"
GRAPH = os.path.expanduser("~/nlprep-data/graphall/%s/graph.jsonl" % PID)
SENTS = os.path.expanduser("~/nlprep-data/symruns/%s/sentences.jsonl.gz" % PID)
LEAN_DIR = (os.path.expanduser("~/formal-overlap/formal-papers-2021/arxiv/%s"
            "/Papers/arxiv_2106_08119") % PID)

# our graph
nodes, edges = {}, []
for line in open(GRAPH, encoding="utf-8"):
    if not line.strip():
        continue
    r = json.loads(line)
    if r.get("type") == "node":
        nodes[r["node"]] = r
    else:
        edges.append(r)
sents = {}
with gzip.open(SENTS, "rt", encoding="utf-8") as fh:
    for line in fh:
        if line.strip():
            s = json.loads(line)
            sents[s["sid"]] = s.get("text") or ""

def ntext(n):
    i = nodes.get(n)
    if not i:
        return ""
    sids = i.get("sids") or i.get("items") or []
    return " ".join(sents.get(s, "") for s in sids if s in sents)[:60]

# Lean decls
DECL = re.compile(
    r"(?:^|\n)\s*(?:(?:private|protected|noncomputable|scoped|local)\s+)*"
    r"(?:@\[[^\]]*\]\s+)?"
    r"(theorem|lemma|def|abbrev|structure|inductive|class|instance)\s+"
    r"([A-Za-z_][A-Za-z0-9_\.']*)")
decls = []
for fname in sorted(os.listdir(LEAN_DIR)):
    if not fname.endswith(".lean"):
        continue
    file = fname.replace(".lean", "")
    text = open(os.path.join(LEAN_DIR, fname), encoding="utf-8").read()
    ms = list(DECL.finditer(text))
    for i, m in enumerate(ms):
        end = ms[i + 1].start() if i + 1 < len(ms) else len(text)
        decls.append((file, m.group(2), text[m.end():end]))

def short(n):
    return n.rsplit(".", 1)[-1]
byname = {short(d[1]): (d[0], d[2]) for d in decls}

ELEM = re.compile(r"quadEval|matrixCombo|_iff$|_def$|_congr|_conj|_transpose|_smul|_neg|_sub|_add|_zero|_one$|isFrobeniusOrthonormal$|span_eq")
def paper_level(file, name):
    return file != "Defs" and not ELEM.search(short(name))

def lean_refs(dname, depth=2):
    seen = set()
    q = [(dname, 0)]
    while q:
        n, d = q.pop(0)
        if n in seen or d > depth:
            continue
        seen.add(n)
        file, body = byname.get(n, (None, ""))
        if body:
            for r in sorted(set(short(x[1]) for x in decls)):
                if r != n and r in byname and re.search(r"\b%s\b" % re.escape(r), body):
                    if paper_level(*byname[r][:1], r):
                        q.append((r, d + 1))
    return sorted(seen)

MAIN = {
    "th1.3": "hasQuadSolution_trace_of_exists_orthonormalBasis_le",
    "th1.5": "hasNonzeroQuadSolution_of_exists_orthonormalBasis_le",
    "th2.1": "hasQuadSolution_of_fourier_integral_ne_zero",
    "th2.4": "hasNonzeroQuadSolution_of_fourier_integral_ne_zero",
}

for prop, dname in MAIN.items():
    print("=" * 70)
    print("### %s  <->  Lean %s" % (prop, dname))
    print("  Lean paper-level deps (depth 2):")
    for r in lean_refs(dname, 2):
        file, _ = byname.get(r, ("", ""))
        print("     - %-45s (%s)" % (r, file))
    print("  OUR graph edges:")
    outs = [e for e in edges if e.get("from") == "prop:" + prop]
    ins = [e for e in edges if e.get("to") == "prop:" + prop]
    for e in outs:
        print("     out -> %-20s %-9s %s" % (e.get("to"), e.get("kind"),
                                             ntext(e.get("to"))))
    for e in ins:
        print("     in  <- %-20s %-9s %s" % (e.get("from"), e.get("kind"),
                                             ntext(e.get("from"))))
    print()
