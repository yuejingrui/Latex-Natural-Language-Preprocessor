#!/usr/bin/env python3
"""Conservative textual references. Use lean_env for elaborated dependency edges."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re

from lean_project import add_scope_arguments
from lean_source import NAME, collect, mask


def references(found):
    names = defaultdict(list)
    for key, d in found.items():
        if not d["anonymous"]:
            names[d["user_name"]].append(key)

    def resolve(token, source):
        ns = source["namespace"]
        if token.startswith("_root_."):
            token, ns = token[7:], ""
        while True:
            full = f"{ns}.{token}" if ns else token
            candidates = [k for k in names.get(full, ())
                          if not found[k]["private"] or found[k]["file"] == source["file"]]
            if candidates:
                return candidates[0] if len(candidates) == 1 else None
            if not ns:
                return None
            ns = ns.rpartition(".")[0]

    out = []
    for full, d in sorted(found.items()):
        body = mask(d["body"])
        # Do not infer global dependencies from shadowed binder names.
        local = set()
        for b in re.finditer(r"(?:[({⦃\[]\s*([\w'!?]+(?:\s+[\w'!?]+)*)\s*:(?!=)"
                             r"|(?:∀|∃|\bfun\b|\blet\b|\bhave\b)\s*"
                             r"([\w'!?]+(?:\s+[\w'!?]+)*)\s*(?=[:,]|=>))", body):
            local.update((b[1] or b[2]).split())
        seen = set()
        for m in NAME.finditer(body):
            token = m[0]
            if (m.start() and body[m.start()-1] == ".") or token.split(".")[0] in local:
                continue
            target = resolve(token, d)
            if not target or target == full or target in seen:
                continue
            seen.add(target)
            out.append({"from": full, "to": target, "name": token,
                        "kind": "source_candidate", "scope": "paper",
                        "file": d["file"], "line": d["line"] + body.count("\n", 0, m.start())})
    return out


def edges(lean_dir, modules_dir=None, namespace=None):
    found = collect(lean_dir, modules_dir, namespace)
    return references(found), found


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--lean", required=True)
    ap.add_argument("--out", required=True, type=Path)
    add_scope_arguments(ap)
    a = ap.parse_args(argv)
    out, found = edges(a.lean, a.modules_dir, a.namespace)
    data = {"backend": "source", "nodes": len(found), "edges": out}
    a.out.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"声明 {len(found)}，候选引用边 {len(out)} → {a.out}")


if __name__ == "__main__":
    main()
