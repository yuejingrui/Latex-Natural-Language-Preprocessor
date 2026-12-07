#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""plot_format_growth.py -- draw the table survey_formats.py writes

Reads ``growth.tsv`` and writes a two-panel PNG:

    left   names keep growing      (environment names, commands)
    right  functions saturate      (classes, spellings, commands outside lexicon)

Usage
-----
    python3 plot_format_growth.py articles/format_survey/growth.tsv
    python3 plot_format_growth.py growth.tsv -o growth.png

Needs matplotlib; the rest of the pipeline does not.
"""

import argparse
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402


def read_tsv(path):
    with open(path, encoding="utf-8") as fh:
        head = fh.readline().rstrip("\n").split("\t")
        rows = [dict(zip(head, line.rstrip("\n").split("\t"))) for line in fh]
    return [{k: (int(v) if v.isdigit() else v) for k, v in r.items()} for r in rows]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    ap.add_argument("tsv", help="growth.tsv from survey_formats.py")
    ap.add_argument("-o", "--out", help="output PNG (default beside the tsv)")
    args = ap.parse_args(argv)

    rows = read_tsv(args.tsv)
    if not rows:
        print("%s has no rows" % args.tsv)
        return 1
    need = ["idx", "cum_env", "cum_class", "cum_cmd", "cum_math",
            "cum_off", "cum_display", "cum_list"]
    missing = [k for k in need if k not in rows[0]]
    if missing:
        print("%s lacks %s" % (args.tsv, ", ".join(missing)))
        return 1
    x = [r["idx"] for r in rows]
    series = {k: [r[k] for r in rows] for k in
              ("cum_env", "cum_class", "cum_cmd", "cum_math", "cum_off",
               "cum_display", "cum_list")}

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.2))
    ax1.plot(x, series["cum_env"], "o-", lw=2,
             label="environment names (%d)" % series["cum_env"][-1])
    ax1.plot(x, series["cum_cmd"], "o-", lw=1.2, alpha=.6,
             label="all command names (%d)" % series["cum_cmd"][-1])
    ax1.plot(x, series["cum_math"], "s-", lw=2,
             label="commands used in math (%d)" % series["cum_math"][-1])
    ax1.set_title("Name-level vocabulary: does not saturate")
    ax1.set_xlabel("papers accumulated")
    ax1.set_ylabel("cumulative distinct")
    ax1.grid(alpha=.25)
    ax1.legend(loc="lower right", fontsize=9)

    ax2.plot(x, series["cum_list"], "v-", lw=2,
             label="list spellings (%d)" % series["cum_list"][-1])
    ax2.plot(x, series["cum_off"], "d-", lw=2,
             label="math cmds outside lexicon (%d)" % series["cum_off"][-1])
    ax2.plot(x, series["cum_display"], "^-", lw=2,
             label="display-math spellings (%d)" % series["cum_display"][-1])
    ax2.plot(x, series["cum_class"], "o-", lw=2,
             label="environment function classes (%d)" % series["cum_class"][-1])
    ax2.set_title("Function-level vocabulary: saturates early")
    ax2.set_xlabel("papers accumulated")
    ax2.set_ylabel("cumulative distinct")
    ax2.grid(alpha=.25)
    ax2.legend(loc="upper left", fontsize=9)

    fig.suptitle("Format variety: names grow, functions do not", fontsize=13,
                 y=0.99)
    fig.tight_layout()
    out = args.out or os.path.join(os.path.dirname(os.path.abspath(args.tsv)),
                                   "growth.png")
    fig.savefig(out, dpi=160)
    print("wrote " + out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
