#!/usr/bin/env python3
"""Probe jev_check.py's request shape and answer parsing, no API call."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import jev_check as J  # noqa: E402

FAILED = []


def check(label, ok, detail=""):
    print("%-58s %s" % (label, "green" if ok else "RED"))
    if not ok:
        FAILED.append(label)
        if detail:
            print("   ", detail)


def main():
    w = {"paper": "p", "prop": "prop:x", "a_text": "A text",
         "items": [{"node": "sent:s1", "sid": "s1", "kind": "convention:section",
                    "text": "Let G be a group."},
                   {"node": "sent:s2", "sid": "s2", "kind": "assumption:paper",
                    "text": "Throughout, l is fixed."}]}
    req = J.build_request(w, "jev-latest")
    check("request has model/state/questions",
          set(req) == {"model", "state", "questions"})
    check("one question per candidate",
          set(req["questions"]) == {"c0", "c1"})
    check("choice criteria carry all decisions",
          set(req["questions"]["c0"]["criteria"]) == set(J.DECISIONS))
    check("state carries both candidates",
          len(req["state"]["candidates"]) == 2)
    check("parse string answer", J.parse_answer("premise") == "premise")
    check("parse dict choice", J.parse_answer({"choice": "notation"}) == "notation")
    check("parse probabilities",
          J.parse_answer({"probabilities": {"premise": 0.1, "unrelated": 0.9}})
          == "unrelated")
    check("unknown dropped", J.parse_answer({"choice": "bogus"}) is None)
    if FAILED:
        print("RED:", FAILED)
        return 1
    print("probe_jev: all green")
    return 0


if __name__ == "__main__":
    sys.exit(main())
