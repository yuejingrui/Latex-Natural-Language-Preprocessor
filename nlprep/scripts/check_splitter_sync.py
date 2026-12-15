"""Keep the splitter layer identical in gted/nlprep and the package repository.

The boundary layer lives in one place (the package repository) and gted/nlprep
carries a copy.  Two copies drift; this compares them and names the files that
differ, so a fix made on one side cannot be forgotten on the other.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)

#: the files that make up the boundary layer
FILES = (
    "scripts/normalize.py", "scripts/latex2nl.py", "scripts/verify_output.py",
    "scripts/issues.py", "scripts/split_audit.py", "scripts/sentences_md.py",
    "scripts/conditionals.py", "scripts/preserved.py",
    "scripts/tex_execution.py", "scripts/format_names.py",
    "data/issue_kinds.json", "data/env_classes.json", "data/format_aliases.json",
    "data/latex_lexicon.json", "data/name_answers.json", "data/name_overrides.json",
    "data/slot_roles.json", "data/tex_names.json", "data/abbreviations.json",
)


def digest(path):
    try:
        with open(path, "rb") as fh:
            return hashlib.sha256(fh.read()).hexdigest()[:16]
    except OSError:
        return "-"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("package", nargs="?",
                    default=os.path.join(os.path.dirname(BASE), "fornlprep"),
                    help="the package checkout (default: the sibling fornlprep/)")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)
    if not os.path.isdir(a.package):
        print("skip: no package checkout at %s" % a.package)
        return 0
    same, differ, missing = 0, [], []
    for rel in FILES:
        mine = os.path.join(BASE, rel)
        theirs = os.path.join(a.package, rel)
        if not os.path.exists(theirs):
            missing.append(rel)
            continue
        if digest(mine) == digest(theirs):
            same += 1
        else:
            differ.append(rel)
    for rel in differ:
        print("DIFF  %s" % rel)
    for rel in missing:
        print("ABSENT in the package: %s" % rel)
    if not a.quiet or differ or missing:
        print("%d identical, %d different, %d absent (%s)"
              % (same, len(differ), len(missing), a.package))
    return 1 if differ or missing else 0


if __name__ == "__main__":
    sys.exit(main())
