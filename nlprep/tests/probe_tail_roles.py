#!/usr/bin/env python3
"""Probes for the roles tail: stipulation lists, duplicate sids, group context."""
import json
import os
import shutil
import subprocess
import sys
import tempfile

GTED = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(GTED, "nlprep", "scripts"))
import roles as R  # noqa: E402

RESULTS = []


def check(label, ok, detail=""):
    RESULTS.append((label, ok))
    print("  %-58s %s%s" % (label, "green" if ok else "RED",
                            ("  " + detail) if not ok else ""))


# ---- 二.5: Oxford comma, "and", "with" ----------------------------------
cases = [
    ("We put MATH1.", {"MATH1"}),
    ("We put MATH1, MATH2.", {"MATH1", "MATH2"}),
    ("We put MATH1, MATH2, and MATH3.", {"MATH1", "MATH2", "MATH3"}),
    ("We put MATH1, and MATH2.", {"MATH1", "MATH2"}),
    ("Define MATH1 and MATH2, with MATH3.", {"MATH1", "MATH2", "MATH3"}),
    ("Set MATH4.", {"MATH4"}),
    ("We write MATH5.", {"MATH5"}),
    ("Let MATH6.", set()),                      # an assumption, not a definition
    ("Then MATH7 holds.", set()),
]
for text, want in cases:
    got = R.defined_here(text)
    check("5. %-42s -> %s" % (text, sorted(want)), got == want, str(sorted(got)))

# ---- 二.7: a duplicated sid must keep the right window -------------------
sentences = [
    {"sid": "s1", "text": "Note MATH3.", "unit": "u1",
     "speech_act": "definition", "formulas": []},
    {"sid": "s1", "text": "Then MATH3 holds.", "unit": "u1",
     "speech_act": "definition", "formulas": ["MATH3"]},
]
formulas = [{"id": "MATH3", "expanded": "a>0", "role": "proposition",
             "top_relation": {"symbol": ">"}, "flags": []}]
items = R.build_todo(formulas, sentences)
check("7. the target sentence is in its own window, marked",
      items and any("Then <<MATH3>> holds." == w for w in items[0]["window"]),
      str(items[0]["window"] if items else None))

# ---- 二.12: two sentences that share the tail and the relation differ ----
f2 = [{"id": "MATH5", "expanded": "a=b", "role": "proposition",
       "top_relation": {"symbol": "="}, "flags": []},
      {"id": "MATH6", "expanded": "c=d", "role": "proposition",
       "top_relation": {"symbol": "="}, "flags": []}]
s2 = [{"sid": "a", "text": "Choose x with MATH5.", "unit": "u",
       "speech_act": "definition", "formulas": ["MATH5"]},
      {"sid": "b", "text": "Choose y that MATH6.", "unit": "u",
       "speech_act": "definition", "formulas": ["MATH6"]}]
items2 = R.build_todo(f2, s2)
check("12. different sentences do not share a group",
      items2[0]["group"] != items2[1]["group"],
      "%r / %r" % (items2[0]["group"], items2[1]["group"]))

bad = [x for x in RESULTS if not x[1]]
print("\n%d green, %d red" % (len(RESULTS) - len(bad), len(bad)))
sys.exit(1 if bad else 0)
