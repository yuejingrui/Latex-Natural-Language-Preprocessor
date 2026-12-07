#!/usr/bin/env python3
"""Probe jev_classify.py's request shape and answer merging, no API call."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import jev_classify as J  # noqa: E402

FAILED = []


def check(label, ok, detail=""):
    print("%-58s %s" % (label, "green" if ok else "RED"))
    if not ok:
        FAILED.append(label)
        if detail:
            print("   ", detail)


def main():
    batch = [{"sid": "s1", "section": "2", "before_first_prop": True,
              "text": "Let G be a finite group."},
             {"sid": "s2", "section": "2", "before_first_prop": False,
              "text": "Throughout, l is fixed."}]
    req = J.build_request(batch, "p")
    check("model is jev-latest (resolves to 1.14.0)",
          req["model"] == "jev-latest", req["model"])
    check("two questions per sentence",
          set(req["questions"]) == {"q0_what", "q0_scope",
                                    "q1_what", "q1_scope"})
    check("state carries the batch",
          len(req["state"]["sentences"]) == 2)
    check("what criteria complete",
          set(req["questions"]["q0_what"]["criteria"])
          == set(J.WHAT_CRITERIA))
    check("scope criteria complete",
          set(req["questions"]["q0_scope"]["criteria"])
          == set(J.SCOPE_CRITERIA))
    check("parse string", J.parse_answer("premise") == "premise")
    check("parse dict", J.parse_answer({"choice": "notation"}) == "notation")
    check("parse probabilities",
          J.parse_answer({"probabilities": {"paper": 0.8, "none": 0.2}})
          == "paper")
    if FAILED:
        print("RED:", FAILED)
        return 1
    print("probe_jev_classify: all green")
    return 0


if __name__ == "__main__":
    sys.exit(main())
