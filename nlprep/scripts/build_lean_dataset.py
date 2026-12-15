import json
import os
import re

ROOT = os.path.expanduser("~/formal-overlap")
PAPERS = os.path.expanduser("~/gted/newarticle")
OUT = os.path.expanduser("~/gted/nlprep/out/lean-dataset")
ENVS = ("theorem", "theor", "thm", "lemma", "lem", "claim", "proposition",
        "prop", "corollary", "cor", "conjecture")
IDS = ["1904.12262", "1912.13253", "2104.02692", "2204.10309",
       "2205.12921", "2206.07804", "2304.12839"]

os.makedirs(OUT, exist_ok=True)

def parse_table(pid):
    year = 2000 + int(pid[:2])
    p = os.path.join(ROOT, "formal-papers-%d" % year, "arxiv", pid, "README.md")
    text = open(p, encoding="utf-8").read()
    m = re.search(r"##+\s*[^\n]*Correspondence[^\n]*", text)
    if not m:
        return []
    rest = text[m.end():]
    rows, started = [], False
    for line in rest.splitlines():
        if not line.strip().startswith("|"):
            if started:
                break
            continue
        if re.match(r"^\|\s*:?-{3,}", line.strip()):
            started = True
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 2:
            # tables differ: the declaration column is whichever holds the
            # most backticked identifiers (some tables end with "Axiom profile")
            def n_declish(c):
                # a declaration name is snake_case (has "_" or is all lower);
                # a module name is CamelCase (e.g. LowerBoundBridge)
                names = re.findall(r"`([A-Za-z_][A-Za-z0-9_\\.']*)`", c)
                n = 0
                for x in names:
                    short = x.rsplit(".", 1)[-1]
                    if "_" in short or short.islower():
                        n += 1
                return n
            rest = cells[1:]
            decl_cell = max(rest, key=n_declish) if rest else ""
            rows.append((cells[0], decl_cell))
            started = True
    return rows[1:] if rows else []

LINE = re.compile(r"(?:l\.|L|line(?:s)?)\s*(\d+)")

ENV_CANON = {
    "theorem": "theorem", "theor": "theorem", "thm": "theorem",
    "lemma": "lemma", "lem": "lemma",
    "corollary": "corollary", "cor": "corollary",
    "proposition": "proposition", "prop": "proposition",
    "claim": "claim", "conjecture": "conjecture",
    "definition": "definition",
}
ROW_ENV = re.compile(
    r"(theorem|theor|lemma|lem|corollary|cor|proposition|prop|claim|"
    r"conjecture|definition)", re.I)


def row_env(src):
    m = ROW_ENV.search(src)
    return ENV_CANON.get(m.group(1).lower()) if m else None


def paper_envs(pid):
    d = os.path.join(PAPERS, pid)
    texs = [f for f in os.listdir(d) if f.endswith(".tex")]
    p = os.path.join(d, "main.tex" if "main.tex" in texs else texs[0])
    lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
    out = []
    pat = re.compile(r"\\begin\{(%s)\}" % "|".join(ENVS))
    for i, line in enumerate(lines):
        m = pat.search(line)
        if not m:
            continue
        label = ""
        for j in range(i, min(i + 3, len(lines))):
            lm = re.search(r"\\label\{([^}]+)\}", lines[j])
            if lm:
                label = lm.group(1)
                break
        out.append((i + 1, m.group(1), label))
    return out

DECL_RE = re.compile(
    r"(?:^|\n)\s*(?:(?:private|protected|noncomputable|scoped|local)\s+)*"
    r"(?:@\[[^\]]*\]\s+)?(theorem|lemma|def|abbrev|structure|inductive|"
    r"instance|class)\s+([A-Za-z_][A-Za-z0-9_\.']*)")


def real_decls(pid):
    """Declaration names that actually exist in the paper's Lean files."""
    year = 2000 + int(pid[:2])
    base = os.path.join(ROOT, "formal-papers-%d" % year, "arxiv", pid, "Papers")
    if not os.path.isdir(base):
        return set()
    subs = [d for d in os.listdir(base) if os.path.isdir(os.path.join(base, d))]
    if not subs:
        return set()
    d = os.path.join(base, subs[0])
    names = set()
    for f in os.listdir(d):
        if not f.endswith(".lean"):
            continue
        text = open(os.path.join(d, f), encoding="utf-8").read()
        for m in DECL_RE.finditer(text):
            names.add(m.group(2).split(".")[-1])
    return names


def props(pid):
    run = "/tmp/align13/%s" % pid
    out = []
    for line in open(os.path.join(run, "selection.jsonl"), encoding="utf-8"):
        if line.strip():
            p = json.loads(line)
            out.append({"id": p["id"], "env": p.get("env")})
    return out

def lean_bodies(pid):
    year = 2000 + int(pid[:2])
    base = os.path.join(ROOT, "formal-papers-%d" % year, "arxiv", pid, "Papers")
    if not os.path.isdir(base):
        return {}
    subs = [d for d in os.listdir(base) if os.path.isdir(os.path.join(base, d))]
    if not subs:
        return {}
    d = os.path.join(base, subs[0])
    out = {}
    DECL = re.compile(
        r"(?:^|\n)\s*(?:(?:private|protected|noncomputable|scoped|local)\s+)*"
        r"(?:@\[[^\]]*\]\s+)?(theorem|lemma|def)\s+([A-Za-z_][A-Za-z0-9_\.']*)")
    for f in sorted(os.listdir(d)):
        if not f.endswith(".lean"):
            continue
        text = open(os.path.join(d, f), encoding="utf-8").read()
        ms = list(DECL.finditer(text))
        for i, m in enumerate(ms):
            end = ms[i + 1].start() if i + 1 < len(ms) else len(text)
            out[m.group(2).split(".")[-1]] = text[m.end():end]
    return out

summary = []
for pid in IDS:
    rows = parse_table(pid)
    envs = paper_envs(pid)
    ps = props(pid)
    by_line = {ln: (env, label) for ln, env, label in envs}
    # match rows to props
    pairs = []  # (row_index, prop_dict)
    used = set()
    for src, cell in rows:
        if not re.search(r"(theorem|lemma|claim|proposition|corollary|conjecture)",
                         src, re.I):
            continue
        decls = [d.split(".")[-1] for d in
                 re.findall(r"`([A-Za-z_][A-Za-z0-9_\.']*)`", cell)]
        real = real_decls(pid)
        decls = [d for d in decls if len(d) > 3 and (not real or d in real)]
        line = None
        m = LINE.search(src)
        if m:
            line = int(m.group(1))
        prop = None
        if line in by_line:
            label = by_line[line][1]
            if label:
                for p in ps:
                    if p["id"] == label:
                        prop = p
                        break
        pairs.append({"line": line, "decls": decls, "prop": prop,
                      "src": src, "env": row_env(src)})
    # order fallback for unmatched, constrained to the same environment type
    remaining = [p for p in ps if p not in [x["prop"] for x in pairs if x["prop"]]]
    for row in pairs:
        if row["prop"] is not None:
            continue
        cands = [p for p in remaining
                 if row["env"] is None
                 or ENV_CANON.get((p.get("env") or "").lower()) == row["env"]]
        if cands:
            row["prop"] = cands[0]
            remaining.remove(cands[0])
    bodies = lean_bodies(pid)
    mapping = [r for r in pairs if r["prop"]]
    # decl deps among mapped props
    edges = []
    for a in mapping:
        for da in a["decls"]:
            body = bodies.get(da, "")
            if not body:
                continue
            for b in mapping:
                if b["prop"]["id"] == a["prop"]["id"]:
                    continue
                for db in b["decls"]:
                    if db != da and db in bodies and \
                            re.search(r"\b%s\b" % re.escape(db), body):
                        edges.append({"paper": pid,
                                      "from": a["prop"]["id"],
                                      "to": b["prop"]["id"],
                                      "via": da})
    with open(os.path.join(OUT, pid + ".jsonl"), "w", encoding="utf-8") as fh:
        for r in mapping:
            fh.write(json.dumps({"paper": pid,
                                 "prop": r["prop"]["id"],
                                 "decls": r["decls"],
                                 "line": r["line"]}, ensure_ascii=False) + "\n")
        for e in edges:
            fh.write(json.dumps({"paper": pid, "type": "edge",
                                 "from": e["from"], "to": e["to"],
                                 "via": e["via"]}, ensure_ascii=False) + "\n")
    summary.append((pid, len(mapping), len(edges)))

print("%-12s %8s %6s" % ("paper", "mapped", "edges"))
for pid, n, e in summary:
    print("%-12s %8d %6d" % (pid, n, e))
print("total mapped:", sum(x[1] for x in summary),
      "total edges:", sum(x[2] for x in summary))
