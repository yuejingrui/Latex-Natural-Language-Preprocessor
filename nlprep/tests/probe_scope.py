#!/usr/bin/env python3
"""Probe ask_scope.py's parsing, no API call."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import ask_scope as A  # noqa: E402

FAILED = []


def check(label, ok, detail=""):
    print("%-58s %s" % (label, "green" if ok else "RED"))
    if not ok:
        FAILED.append(label)
        if detail:
            print("   ", detail)


def main():
    items = [{"id": "p::s1", "paper": "p", "sid": "s1",
              "text": "Throughout, we fix a prime."},
             {"id": "p::s2", "paper": "p", "sid": "s2",
              "text": "Let X be a group."}]
    reply = ('{"answers":[{"id":"p::s1","scope":"paper"},'
             '{"id":"p::s2","scope":"local"},'
             '{"id":"p::s3","scope":"bogus"}]}')
    got = A.parse(reply, items)
    check("valid scopes kept", got == {"p::s1": "paper", "p::s2": "local"},
          str(got))
    check("unknown scope dropped", "p::s3" not in got, str(got))
    prompt = A.prompt_for(items)
    check("prompt names the five scopes",
          all(s in prompt for s in A.SCOPES))
    if FAILED:
        print("RED:", FAILED)
        return 1
    print("probe_scope: all green")
    return 0


if __name__ == "__main__":
    sys.exit(main())
