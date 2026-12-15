#!/usr/bin/env python3
"""Read complete source bodies for the fallback backend."""
import argparse
import json
from pathlib import Path

import lean_source
from lean_project import add_scope_arguments

KEYWORDS = lean_source.DEFINITIONS


def strip_comments(text):
    return lean_source.mask(text, literals=False)


def parse_file(path, rel, kinds=None):
    return lean_source.parse_file(path, rel, kinds or KEYWORDS)


def definitions(found):
    return {key: item for key, item in found.items() if item["kind"] in KEYWORDS}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--lean", required=True)
    ap.add_argument("--out", required=True, type=Path)
    add_scope_arguments(ap)
    a = ap.parse_args(argv)
    found = definitions(lean_source.collect(a.lean, a.modules_dir, a.namespace))
    a.out.write_text(json.dumps(found, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"定义 {len(found)} 条 → {a.out}")


if __name__ == "__main__":
    main()
