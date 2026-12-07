#!/usr/bin/env python3
"""Probe ask_edge.py's answer parsing and quote validation, no API call."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import ask_edge as E  # noqa: E402

FAILED = []


def check(label, ok, detail=""):
    print("%-58s %s" % (label, "green" if ok else "RED"))
    if not ok:
        FAILED.append(label)
        if detail:
            print("   ", detail)


def main():
    items = [
        {"id": "x", "a_text": "Every smooth morphism is flat.",
         "b_text": "All schemes are noetherian.", "kind": "convention",
         "evidence": {}},
        {"id": "y", "a_text": "A needs B.", "b_text": "B provides it.",
         "kind": "context", "evidence": {}},
    ]
    reply = ('{"answers":['
             '{"id":"x","decision":"premise","quote_a":"morphism",'
             '"quote_b":"noetherian","reason":"r"},'
             '{"id":"y","decision":"unrelated","quote_a":null,"quote_b":null,'
             '"reason":"r"},'
             '{"id":"z","decision":"premise","quote_a":"nope",'
             '"quote_b":"nope","reason":"bad"}]}')
    got = E.parse(reply, items)
    check("premise with valid quotes is kept",
          "x" in got and got["x"]["decision"] == "premise", str(got))
    check("unrelated is kept without quotes",
          "y" in got and got["y"]["decision"] == "unrelated", str(got))
    check("a quote not found in the text is dropped",
          "z" not in got, str(got))
    check("an unknown decision is dropped",
          E.parse('{"answers":[{"id":"x","decision":"maybe"}]}', items) == {},
          str(E.parse('{"answers":[{"id":"x","decision":"maybe"}]}', items)))
    prompt = E.prompt_for(items)
    check("the prompt names the four-plus options",
          "premise" in prompt and "abstain" in prompt and "unrelated" in prompt)
    if FAILED:
        print("RED:", FAILED)
        return 1
    print("probe_edge: all green")
    return 0


if __name__ == "__main__":
    sys.exit(main())
