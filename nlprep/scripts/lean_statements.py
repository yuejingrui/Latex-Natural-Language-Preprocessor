#!/usr/bin/env python3
"""Extract named Lean signatures without requiring a compiled environment."""
import argparse
import json
from pathlib import Path
import re

from lean_project import add_scope_arguments
from lean_source import collect, statement_of


def strip_ns(full):
    """Drop the module namespace (Papers.arxiv_XXXX_YYYY.)."""
    m = re.match(r"(?:Papers\.)?arxiv_\d+_\d+\.", full)
    return full[m.end():] if m else full


def statements(found):
    out = []
    for full, d in sorted(found.items()):
        try:
            signature = statement_of(d["body"])
        except ValueError as exc:
            raise ValueError(f"{d['file']}:{d['line']}: {exc}") from exc
        out.append({
            "name": strip_ns(d["user_name"]),
            "full_name": full,
            "kind": d["kind"],
            "file": d["file"],
            "line": d["line"],
            "private": d["private"],
            "anonymous": d["anonymous"],
            "statement": signature,
        })
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--lean", required=True)
    ap.add_argument("--out", required=True, type=Path)
    add_scope_arguments(ap)
    a = ap.parse_args(argv)
    out = statements(collect(a.lean, a.modules_dir, a.namespace))
    a.out.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"声明 {len(out)} 条 → {a.out}")


if __name__ == "__main__":
    main()
