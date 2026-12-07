#!/usr/bin/env python3
"""Probe llm_direct.py's parsing, no API call."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import llm_direct as L  # noqa: E402

FAILED = []


def check(label, ok, detail=""):
    print("%-58s %s" % (label, "green" if ok else "RED"))
    if not ok:
        FAILED.append(label)
        if detail:
            print("   ", detail)


def main():
    items = [{"id": "p::s1", "paper": "p", "sid": "s1", "section": "2",
              "text": "Throughout, we fix a prime."},
             {"id": "p::s2", "paper": "p", "sid": "s2", "section": "2",
              "text": "Let dz(G) be the set."}]
    reply = ('{"answers":['
             '{"id":"p::s1","what":"assumption","scope":"paper","confidence":"high"},'
             '{"id":"p::s2","what":"notation","scope":"none","confidence":"low"},'
             '{"id":"p::s3","what":"bogus","scope":"none","confidence":"high"}]}')
    got = L.parse(reply, items)
    check("valid kept with what/scope/conf",
          got == {"p::s1": {"what": "assumption", "scope": "paper",
                            "confidence": "high"},
                  "p::s2": {"what": "notation", "scope": "none",
                            "confidence": "low"}}, str(got))
    check("unknown what dropped", "p::s3" not in got)
    prompt = L.prompt_for(items)
    check("prompt names all whats and scopes",
          all(w in prompt for w in L.WHATS) and all(s in prompt
                                                    for s in L.SCOPES))
    if FAILED:
        print("RED:", FAILED)
        return 1
    print("probe_llmdirect: all green")
    return 0


if __name__ == "__main__":
    sys.exit(main())
