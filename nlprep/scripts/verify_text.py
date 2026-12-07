#!/usr/bin/env python3
"""Check the output itself: did any prose disappear, and what is left?

Every command that is dropped by name alone is a site: the words in the group
after it must still be in the output, in order and next to each other.  A
command whose argument is dropped on purpose (\\footnote, \\thanks) is checked
only for the text after the argument, and the dropped words are counted apart.

The word filter drops control words first: ``\\bf{P\\arabic*}`` used to report
"arabic" as a lost word of the paper.

usage: verify_text.py [--step 14]
"""
import multiprocessing
import os
import re
import sys

GTED = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(GTED, "nlprep", "scripts"))
import latex2nl as L  # noqa: E402
import normalize as N  # noqa: E402

CORPUS = os.path.join(GTED, "newarticle")
STEP = 14          # replaced by main() once the arguments are parsed

#: commands that lose only their name: the text after them must stay
DROP_NAMES = sorted(set(N.Normalizer.BARE_DROP) | set(N.Normalizer.NO_ARG_DROP))
DROP_SITE = re.compile(r"\\(?:" + "|".join(
    re.escape(n) for n in DROP_NAMES) + r")(?![A-Za-z@])"
                       r"\s*(\{[^{}]{4,80}\}|\[[^\[\]]{4,80}\])")

#: commands that lose their argument too: the argument is dropped on purpose,
#: only the text after it has to survive
#: front matter: the names after these are authors, not prose that has to
#: survive in the body (a paper's author line is dropped with the title block)
FRONT_MATTER = {"thanks", "author", "title", "date", "affil", "orcid",
                "email", "address", "dedicatory"}
ONE_NAMES = sorted(set(N.Normalizer.BARE_ONE) - FRONT_MATTER)
ONE_SITE = re.compile(r"\\(?:" + "|".join(
    re.escape(n) for n in ONE_NAMES) + r")(?![A-Za-z@])\*?"
                      r"\s*(?:\[[^\]]{0,40}\]\s*)?(\{[^{}]{0,120}\})")

WORD = re.compile(r"[A-Za-z]{4,}")
#: a control word inside the site text is LaTeX, not a word of the paper
CONTROL = re.compile(r"\\[A-Za-z@]+")
STOP = {"begin", "end", "item", "label", "text", "frac", "left", "right",
        "mathrm", "textbf", "emph", "quad", "qquad", "displaystyle", "limits",
        "operatorname", "mathbb", "mathcal", "hline", "nonumber", "proof"}


def words_of(text):
    return [w for w in WORD.findall(CONTROL.sub(" ", text))
            if w.lower() not in STOP]


def blank_dropped(body):
    """Blank every block that the normaliser drops on purpose.

    A comment, a verbatim block, a float: the text inside is not expected in the
    output, so a site there is not a lost one.  (#38 was a phrase inside
    \begin{comment}: the check reported it, the normaliser was right.)
    """
    for env in L.DROP_ENVS:
        pat = re.compile(r"\\begin\{" + re.escape(env) + r"\}")
        pos = 0
        while True:
            m = pat.search(body, pos)
            if not m:
                break
            end = L.find_env_end(body, m.end(), env)
            if end is None:
                break
            body = body[:m.start()] + " " * (end.end() - m.start()) + body[end.end():]
            pos = m.start()
    return body


def appears_in_order(words, out_words):
    """Are the words present, in this order and next to each other?"""
    if not words:
        return True
    n = len(words)
    first = words[0]
    for i, w in enumerate(out_words):
        if w != first:
            continue
        if out_words[i:i + n] == words:
            return True
    return False


def work(row):
    pid, root = row
    tex = os.path.join(CORPUS, pid, root)
    rec = {"pid": pid}
    try:
        src = N.read_source(tex)
        out = N.Normalizer(paper=pid).normalize(src,
                                                N.local_styles(tex, src))
    except Exception as exc:                      # noqa: BLE001
        rec["error"] = repr(exc)
        return rec
    body = blank_dropped(L.split_document(L.strip_comments(src))[1])
    out_words = words_of(out)
    lost, tested, examples = 0, 0, []
    dropped_words = 0
    # a name-only command: everything in its group has to survive, in order
    for m in DROP_SITE.finditer(body):
        words = words_of(m.group(1)[1:-1])
        if not words:
            continue
        tested += 1
        if not appears_in_order(words, out_words):
            lost += 1
            if len(examples) < 2:
                examples.append((m.group(0)[:60], " ".join(words)[:40]))
    # a command with an argument: the argument is dropped on purpose, so only
    # the words after it are checked, and the dropped ones are counted apart
    for m in ONE_SITE.finditer(body):
        dropped_words += len(words_of(m.group(1)[1:-1]))
        # the text after the argument, cut at the next command or formula: what
        # follows a \stepcounter{...} is usually more LaTeX, not prose
        after = re.split(r"[\\$]", body[m.end():], 1)[0]
        words = words_of(after)
        if len(words) < 2:
            continue
        tested += 1
        if not appears_in_order(words[:3], out_words):
            lost += 1
            if len(examples) < 2:
                examples.append((m.group(0)[:40] + "…", " ".join(words[:3])))
    rec.update(tested=tested, lost=lost, lost_examples=examples,
               dropped_words=dropped_words)
    rec["ifthenelse_left"] = out.count("\\ifthenelse")
    rec["footnote_left"] = len(re.findall(r"\\footnote(?![A-Za-z])", out))
    rec["empty_display"] = len(re.findall(
        r"\\begin\{display\}\s*\\end\{display\}", out))
    rec["empty_statement"] = len(re.findall(
        r"\\begin\{statement\}\{[^{}]*\}\s*\\end\{statement\}", out))
    rec["display"] = out.count("\\begin{display}")
    nodiag = N.Normalizer.DIAGRAM_RE.sub(" ", out)
    rec["dimen_left"] = len(re.findall(
        r"\\(?:hskip|vskip|kern|mkern|mskip)(?![A-Za-z])", nodiag))
    rec["dimval_left"] = len(re.findall(
        r"(?<![\w\\.])[\d.]+\s?(?:pt|mu|truein|truept)\b", nodiag))
    return rec


def main():
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--step", type=int, default=14)
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 4)
    a = ap.parse_args()
    global STEP
    STEP = a.step
    with open(os.path.join(CORPUS, "manifest.tsv"), encoding="utf-8") as fh:
        next(fh)
        rows = [(p[0], p[5]) for p in (l.rstrip("\n").split("\t") for l in fh)
                if len(p) >= 6][::STEP]
    with multiprocessing.Pool(a.workers) as pool:
        recs = pool.map(work, rows, chunksize=4)
    good = [r for r in recs if "error" not in r]
    print("papers=%d errors=%d" % (len(recs), len(recs) - len(good)))
    t = sum(r["tested"] for r in good)
    l = sum(r["lost"] for r in good)
    dw = sum(r.get("dropped_words", 0) for r in good)
    print("prose next to a bare command: checked %d sites, %d lost (%.2f%%)"
          % (t, l, 100.0 * l / t if t else 0))
    print("words inside an argument that is dropped on purpose: %d" % dw)
    for r in good:
        if r["lost"]:
            for site, word in r["lost_examples"][:1]:
                print("   e.g. [%s] %-50s word %r missing" % (r["pid"], site, word))
            break
    print("still in the output:")
    for key, label in (("ifthenelse_left", "\\ifthenelse"),
                       ("footnote_left", "\\footnote"),
                       ("dimen_left", "\\hskip/\\kern commands"),
                       ("dimval_left", "loose dimension values"),
                       ("empty_display", "empty display"),
                       ("empty_statement", "empty statement")):
        n = sum(r[key] for r in good)
        p = sum(1 for r in good if r[key])
        print("   %-28s %6d in %d papers" % (label, n, p))


if __name__ == "__main__":
    main()
