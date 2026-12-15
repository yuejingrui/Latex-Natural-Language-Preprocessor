import gzip
import json
import os
import re

PID = "2106.08119"
LEAN_DIR = (os.path.expanduser("~/formal-overlap/formal-papers-2021/arxiv/%s"
            "/Papers/arxiv_2106_08119") % PID)
GRAPH = os.path.expanduser("~/nlprep-data/graphall/%s/graph.jsonl" % PID)
SENTS = os.path.expanduser("~/nlprep-data/symruns/%s/sentences.jsonl.gz" % PID)

DECL = re.compile(
    r"^\s*(theorem|lemma|def|abbrev|structure|inductive|class|instance)\s+"
    r"([A-Za-z_][A-Za-z0-9_\.']*)")

def lean_decls():
    out = []
    for name in sorted(os.listdir(LEAN_DIR)):
        if not name.endswith(".lean"):
            continue
        text = open(os.path.join(LEAN_DIR, name), encoding="utf-8").read()
        for m in DECL.finditer(text):
            kw, dname = m.group(1), m.group(2)
            # statement: from end of the name to the next ':=' or 'where'
            rest = text[m.end():]
            stmt = re.split(r":=|where", rest, maxsplit=1)[0]
            stmt = " ".join(stmt.split())[:160]
            out.append((name, kw, dname, stmt))
    return out

# our side: nodes + sentences
sents = {}
with gzip.open(SENTS, "rt", encoding="utf-8") as fh:
    for line in fh:
        if line.strip():
            s = json.loads(line)
            sents[s["sid"]] = s.get("text") or ""

nodes = {}
for line in open(GRAPH, encoding="utf-8"):
    if not line.strip():
        continue
    r = json.loads(line)
    if r.get("type") == "node":
        nodes[r["node"]] = r

props = []
for n, i in sorted(nodes.items()):
    if i.get("origin") != "prop":
        continue
    sids = i.get("sids") or []
    text = " ".join(sents.get(s, "") for s in sids if s in sents)
    props.append((n, " ".join(text.split())[:160]))

print("=" * 70)
print("LEAN declarations (%d files)" % len(set(d[0] for d in lean_decls())))
print("=" * 70)
for f, kw, dname, stmt in lean_decls():
    print("%-10s %-6s %-55s %s" % (f.replace(".lean", ""), kw, dname, stmt))

print()
print("=" * 70)
print("OUR propositions (%d)" % len(props))
print("=" * 70)
for n, text in props:
    print("%-12s %s" % (n, text))
