import json
import os
import re

IDS = ["1904.12262", "1912.13253", "2104.02692", "2204.10309",
       "2205.12921", "2206.07804", "2304.12839"]
ROOT = os.path.expanduser("~/formal-overlap")

DECL = re.compile(
    r"(?:^|\n)\s*(?:(?:private|protected|noncomputable|scoped|local)\s+)*"
    r"(?:@\[[^\]]*\]\s+)?"
    r"(theorem|lemma|def|abbrev|structure)\s+([A-Za-z_][A-Za-z0-9_\.']*)")

def readme(pid):
    year = 2000 + int(pid[:2])
    return os.path.join(ROOT, "formal-papers-%d" % year, "arxiv", pid, "README.md")

def parse_table(pid):
    text = open(readme(pid), encoding="utf-8").read()
    m = re.search(r"##+\s*[^\n]*Correspondence[^\n]*", text)
    if not m:
        return []
    rest = text[m.end():]
    rows = []
    started = False
    for line in rest.splitlines():
        if not line.strip().startswith("|"):
            if started:
                break
            continue
        if re.match(r"^\|\s*:?-{3,}", line.strip()):
            started = True
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2:
            continue
        rows.append((cells[0], cells[-1]))
        started = True
    return rows[1:] if rows else rows  # drop header

def decl_names(cell):
    names = re.findall(r"`([A-Za-z_][A-Za-z0-9_\.']*)`", cell)
    out = []
    for n in names:
        n = n.split(".")[-1]
        if len(n) > 3 and not n.lower().endswith(".lean"):
            out.append(n)
    return out

def lean_bodies(pid):
    year = 2000 + int(pid[:2])
    base = os.path.join(ROOT, "formal-papers-%d" % year, "arxiv", pid, "Papers")
    if not os.path.isdir(base):
        return {}
    sub = [d for d in os.listdir(base) if os.path.isdir(os.path.join(base, d))]
    d = os.path.join(base, sub[0]) if sub else None
    if not d:
        return {}
    out = {}
    for f in sorted(os.listdir(d)):
        if not f.endswith(".lean"):
            continue
        text = open(os.path.join(d, f), encoding="utf-8").read()
        ms = list(DECL.finditer(text))
        for i, m in enumerate(ms):
            end = ms[i + 1].start() if i + 1 < len(ms) else len(text)
            out[m.group(2).split(".")[-1]] = text[m.end():end]
    return out

def props_of(pid):
    run = "/tmp/align13/%s" % pid
    props = []
    for line in open(os.path.join(run, "selection.jsonl"), encoding="utf-8"):
        if line.strip():
            props.append(json.loads(line)["id"])
    return props

def our_pr_deps(pid):
    G = "/tmp/align13/%s.graph.jsonl" % pid
    pr = set()
    for line in open(G, encoding="utf-8"):
        if not line.strip():
            continue
        e = json.loads(line)
        if e.get("type") == "edge" and e.get("kind") == "proof-ref":
            if e.get("from", "").startswith("prop:") and e.get("to", "").startswith("prop:"):
                pr.add((e["from"][5:], e["to"][5:]))
    return pr

STAT = re.compile(r"(theorem|lemma|claim|proposition|corollary)", re.I)

total_lean = total_hit = 0
for pid in IDS:
    rows = parse_table(pid)
    stmt_rows = [r for r in rows if STAT.search(r[0])]
    props = props_of(pid)
    bodies = lean_bodies(pid)
    pr = our_pr_deps(pid)
    # align by order
    n = min(len(stmt_rows), len(props))
    mapping = list(zip(props[:n], stmt_rows[:n]))
    # lean deps among mapped decls
    hits = total = 0
    for pname, (src, cell) in mapping:
        decls = [d for d in decl_names(cell) if d in bodies]
        if not decls:
            continue
        deps = set()
        for d in decls:
            body = bodies.get(d, "")
            for other_p, (osrc, ocell) in mapping:
                if other_p == pname:
                    continue
                for od in decl_names(ocell):
                    if od != d and od in bodies and re.search(
                            r"\b%s\b" % re.escape(od), body):
                        deps.add(other_p)
        if not deps:
            continue
        ours = {t for s, t in pr if s == pname}
        total += len(deps)
        hits += len(deps & ours)
        total_lean += len(deps)
        total_hit += len(deps & ours)
    print("%-12s rows=%-3d stmt=%-3d props=%-3d aligned=%-3d recall=%s" %
          (pid, len(rows), len(stmt_rows), len(props), n,
           ("%d/%d" % (hits, total)) if total else "-"))

print("\nOVERALL: %d/%d = %.1f%%" % (total_hit, total_lean,
                                     100.0 * total_hit / max(1, total_lean)))
