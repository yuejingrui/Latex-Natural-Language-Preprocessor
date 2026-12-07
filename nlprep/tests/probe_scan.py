#!/usr/bin/env python3
"""Probe scan_window.py's parsing, no API call."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import scan_window as S  # noqa: E402

FAILED = []


def check(label, ok, detail=""):
    print("%-58s %s" % (label, "green" if ok else "RED"))
    if not ok:
        FAILED.append(label)
        if detail:
            print("   ", detail)


def main():
    w = {"paper": "t", "prop": "prop:p", "a_text": "Every smooth morphism is flat.",
         "items": [{"node": "n0", "kind": "convention", "sid": "s1",
                    "text": "All schemes are noetherian."},
                   {"node": "n1", "kind": "term", "sid": "s2",
                    "text": "A morphism is smooth if ..."}]}
    reply = ('{"answers":['
             '{"index":0,"decision":"premise","quote_a":"morphism",'
             '"quote_b":"noetherian","reason":"r"},'
             '{"index":1,"decision":"unrelated","quote_a":null,"quote_b":null,'
             '"reason":"r"},'
             '{"index":0,"decision":"premise","quote_a":"nope",'
             '"quote_b":"nope","reason":"bad"}]}')
    got = S.parse(reply, w)
    check("premise with valid quotes kept", len(got) == 2, str(got))
    check("unrelated kept without quotes",
          any(g["node"] == "n1" and g["decision"] == "unrelated" for g in got))
    check("bad quote dropped (only two answers survive)",
          all(g["node"] != "n0" or g["quote_a"] != "nope" for g in got))
    prompt = S.prompt_for(w)
    check("prompt lists A and the candidates",
          "morphism is flat" in prompt and "noetherian" in prompt)
    if FAILED:
        print("RED:", FAILED)
        return 1
    print("probe_scan: all green")
    return 0


if __name__ == "__main__":
    sys.exit(main())
