"""Extract a paper's real dependency graph from the compiled Lean proof terms.

For each seed declaration it runs `#print`, parses the elaborated proof term for
`Papers.<paper>.<name>` constants, and walks the closure.  Requires a built Lake
project (see FL-NL-ALIGN.md for the setup).

Usage:
    python3 lean_print_deps.py --paper 2106.08119 --year 2021 --seed name1 --seed name2
"""

import argparse
import os
import re
import subprocess

NS_TMPL = "Papers.arxiv_{paper}."


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--paper", required=True)
    ap.add_argument("--year", required=True)
    ap.add_argument("--repo-root", default=os.path.expanduser("~/formal-overlap"))
    ap.add_argument("--seed", action="append", default=[],
                    help="seed declaration name (without namespace)")
    ap.add_argument("--import", dest="imp", default=None,
                    help="module to import (default: main results module)")
    ap.add_argument("--max-decls", type=int, default=400)
    a = ap.parse_args(argv)

    pid = a.paper
    ns = NS_TMPL.format(paper=pid.replace(".", "_"))
    paper_dir = os.path.join(a.repo_root, "formal-papers-%s" % a.year,
                             "arxiv", pid)
    if a.imp:
        imp = a.imp
    else:
        # import every module of the paper so every seed resolves
        mods = []
        papers = os.path.join(paper_dir, "Papers")
        for root, dirs, files in os.walk(papers):
            for f in files:
                if not f.endswith(".lean"):
                    continue
                rel = os.path.relpath(os.path.join(root, f), papers)
                mod = "Papers." + rel[:-5].replace(os.sep, ".")
                mods.append("import " + mod)
        imp = "\n".join(sorted(mods))

    def print_batch(names):
        src = [imp] + ["#print " + n for n in names]
        open("/tmp/batch.lean", "w", encoding="utf-8").write("\n".join(src) + "\n")
        r = subprocess.run(["lake", "env", "lean", "/tmp/batch.lean"],
                           cwd=paper_dir, capture_output=True, text=True,
                           timeout=1200)
        return r.stdout + r.stderr

    DECL_START = re.compile(
        r"^(?:theorem|def|abbrev|lemma|instance|structure|inductive) "
        + re.escape(ns) + r"([A-Za-z0-9_\.']+)", re.M)

    def clean(n):
        # a declaration may print as `foo.{u_1, u_2}`; keep the bare name
        n = n.split("{")[0]
        return n.rstrip(".")

    def parse(out):
        # split the batch output on declaration headers
        starts = list(DECL_START.finditer(out))
        res = {}
        for i, m in enumerate(starts):
            end = starts[i + 1].start() if i + 1 < len(starts) else len(out)
            ch = out[m.start():end]
            name = ns + clean(m.group(1))
            refs = {ns + clean(x) for x in
                    re.findall(re.escape(ns) + r"([A-Za-z0-9_\.']+)", ch)}
            refs.discard(name)
            res[name] = refs
        return res

    seeds = [ns + s for s in a.seed]
    deps = {}
    queue = list(seeds)
    while queue and len(deps) < a.max_decls:
        batch = [n for n in queue if n not in deps][:30]
        queue = [n for n in queue if n not in deps][30:]
        if not batch:
            break
        out = print_batch(batch)
        got = parse(out)
        for n in batch:
            deps[n] = got.get(n, set())
            for r in deps[n]:
                if r.startswith(ns) and r not in deps:
                    queue.append(r)
        queue = list(dict.fromkeys(queue))

    print("decls:", len(deps))
    for n, rs in deps.items():
        print("%s -> %d" % (n.replace(ns, ""), len(rs)))
    # dump edges
    out_path = os.path.join("/tmp", "lean-deps-%s.jsonl" % pid)
    import json
    with open(out_path, "w", encoding="utf-8") as fh:
        for n, rs in deps.items():
            fh.write(json.dumps({"paper": pid, "from": n.replace(ns, ""),
                                 "to": sorted(x.replace(ns, "") for x in rs)}) + "\n")
    print("written:", out_path)


if __name__ == "__main__":
    main()
