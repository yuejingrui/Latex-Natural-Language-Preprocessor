import json
import os
import re

PAPERS = [("1904.12262", 2019), ("1912.13253", 2019), ("2104.02692", 2021),
          ("2106.08119", 2021), ("2204.10309", 2022), ("2205.12921", 2022),
          ("2206.07804", 2022), ("2304.12839", 2023)]
ROOT = os.path.expanduser("~/formal-overlap")
DECL = re.compile(
    r"(?:^|\n)\s*(?:(?:private|protected|noncomputable|scoped|local)\s+)*"
    r"(?:@\[[^\]]*\]\s+)?(theorem|lemma|def|abbrev|structure|inductive|instance|class)\s+"
    r"([A-Za-z_][A-Za-z0-9_\.']*)")
STATEMENT = {"theorem", "lemma"}

def load_jsonl(p):
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]

def decl_kinds(pid, year):
    base = os.path.join(ROOT, "formal-papers-%d" % year, "arxiv", pid, "Papers")
    if not os.path.isdir(base):
        return {}
    subs = [d for d in os.listdir(base) if os.path.isdir(os.path.join(base, d))]
    if not subs:
        return {}
    d = os.path.join(base, subs[0])
    kinds = {}
    for f in os.listdir(d):
        if not f.endswith(".lean"):
            continue
        for m in DECL.finditer(open(os.path.join(d, f), encoding="utf-8").read()):
            kinds.setdefault(m.group(2).split(".")[-1], m.group(1))
    return kinds

MANUAL_2106 = {
    "th1.3": ["hasQuadSolution_trace_of_exists_orthonormalBasis_le"],
    "th1.5": ["hasNonzeroQuadSolution_of_exists_orthonormalBasis_le"],
    "th2.1": ["hasQuadSolution_of_fourier_integral_ne_zero"],
    "th2.4": ["hasNonzeroQuadSolution_of_fourier_integral_ne_zero"],
}

tot_lean = tot_ours = tot_both = 0
for pid, year in PAPERS:
    deps_path = os.path.expanduser("~/gted/nlprep/out/lean-dataset/deps/lean-deps-%s.jsonl" % pid)
    graph_path = "/tmp/align13/%s.graph.jsonl" % pid
    if not os.path.exists(deps_path) or not os.path.exists(graph_path):
        continue
    if pid == "2106.08119":
        pmap = MANUAL_2106
    else:
        pmap = {}
        for r in load_jsonl(os.path.expanduser("~/gted/nlprep/out/lean-dataset/%s.jsonl" % pid)):
            if "prop" in r and r["decls"]:
                pmap[r["prop"]] = set(r["decls"])
    deps = {r["from"]: set(r["to"]) for r in load_jsonl(deps_path)}
    kinds = decl_kinds(pid, year)
    owner = {}
    for prop, ds in pmap.items():
        for d in ds:
            owner[d] = prop

    def reach(start_decls):
        seen = set(start_decls)     # exclude the start's own decls from results
        stack = list(start_decls)
        reached = set()
        while stack:
            n = stack.pop()
            if n in owner:
                reached.add(owner[n])
            kind = kinds.get(n) or kinds.get(n.rsplit(".", 1)[-1])
            if kind not in STATEMENT:
                continue
            for x in deps.get(n, ()):
                if x not in seen:
                    seen.add(x)
                    stack.append(x)
        return reached

    lean = set()
    for a, ds in pmap.items():
        for b in reach(ds):
            if b != a:
                lean.add((a, b))

    ours = set()
    for e in load_jsonl(graph_path):
        if e.get("type") == "edge" and e.get("kind") == "proof-ref":
            f, t = e.get("from", ""), e.get("to", "")
            if f.startswith("prop:") and t.startswith("prop:"):
                ours.add((f[5:], t[5:]))
    both = lean & ours
    tot_lean += len(lean)
    tot_ours += len(ours)
    tot_both += len(both)
    print("%-12s lean=%-3d ours=%-3d both=%-3d recall=%s precision=%s" % (
        pid, len(lean), len(ours), len(both),
        ("%.0f%%" % (100.0 * len(both) / len(lean))) if lean else "-",
        ("%.0f%%" % (100.0 * len(both) / len(ours))) if ours else "-"))

print("\nTOTAL lean=%d ours=%d both=%d" % (tot_lean, tot_ours, tot_both))
if tot_lean:
    print("recall: %.0f%%" % (100.0 * tot_both / tot_lean))
if tot_ours:
    print("precision: %.0f%%" % (100.0 * tot_both / tot_ours))
