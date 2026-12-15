#!/bin/sh
# nlprep.sh -- one entry point for everything this pipeline does.
#
#   sh nlprep/nlprep.sh paper  PAPER.tex [OUT] [--no-ask] [--no-names] [--clean]
#   sh nlprep/nlprep.sh corpus [--limit N] [--step S] [--out DIR]
#   sh nlprep/nlprep.sh check  [--quick]
#   sh nlprep/nlprep.sh status
#   sh nlprep/nlprep.sh verify OUT
#   sh nlprep/nlprep.sh clean  [OUT ...| all]
#   sh nlprep/nlprep.sh names  [--report]
#
# `paper` is the whole chain for one file; `corpus` runs the same over newarticle/;
# `check` runs every self-test and probe suite; `status` lists the runs on disk.
set -u

HERE=$(cd "$(dirname "$0")" && pwd)
SCRIPTS="$HERE/scripts"
ROOT=$(cd "$HERE/.." && pwd)
PY=python3
cd "$ROOT" || exit 1

usage() {
    awk 'NR>2 && /^#/ { sub(/^# ?/, ""); print; next } NR>2 { exit }' "$0"
    exit 2
}

cmd="${1:-help}"
[ $# -gt 0 ] && shift

case "$cmd" in
paper)
    clean=0; noask=0; nonames=0
    paper=""; out=""
    for arg in "$@"; do
        case "$arg" in
        --clean)    clean=1 ;;
        --no-ask)   noask=1 ;;
        --no-names) nonames=1 ;;
        -*)         echo "paper: unknown option $arg" >&2; exit 2 ;;
        *)          if [ -z "$paper" ]; then paper="$arg"
                    elif [ -z "$out" ]; then out="$arg"
                    else echo "paper: too many arguments: $arg" >&2; exit 2
                    fi ;;
        esac
    done
    [ -n "$paper" ] || usage
    name=$(basename "$paper" .tex)
    target=${out:-test-$name/$name}
    if [ "$clean" -eq 1 ] && [ -d "$target" ]; then
        echo "cleaning $target"
        rm -rf "$target"
    fi
    set -- "$paper"
    [ -n "$out" ] && set -- "$@" "$out"
    [ "$noask" -eq 1 ] && set -- "$@" --no-ask
    [ "$nonames" -eq 1 ] && set -- "$@" --no-names
    exec sh "$SCRIPTS/run_paper.sh" "$@"
    ;;
corpus)
    LIMIT=""
    OUT=""
    STEP=""
    while [ $# -gt 0 ]; do
        case "$1" in
        --limit) LIMIT="$2"; shift 2 ;;
        --step)  STEP="$2"; shift 2 ;;
        --out)   OUT="$2"; shift 2 ;;
        *)       echo "corpus: unknown option $1" >&2; exit 2 ;;
        esac
    done
    [ -n "$OUT" ] || OUT="runs/corpus"
    set -- --out "$OUT"
    [ -n "$LIMIT" ] && set -- "$@" --limit "$LIMIT"
    [ -n "$STEP" ] && set -- "$@" --step "$STEP"
    $PY "$SCRIPTS/run_corpus.py" "$@" --quiet || exit 1
    echo
    echo "summary: $OUT/summary.json"
    $PY - "$OUT" <<'PY'
import json, os, sys
out = sys.argv[1]
path = os.path.join(out, "summary.json")
if not os.path.exists(path):
    sys.exit(0)
d = json.load(open(path, encoding="utf-8"))
if isinstance(d, dict):
    for k, v in d.items():
        if isinstance(v, (int, float, str)):
            print("  %-14s %s" % (k, v))
PY
    ;;
check)
    QUICK=0
    [ "${1:-}" = "--quick" ] && QUICK=1
    fail=0
    for s in normalize latex2nl lexicon ask_lexicon ask_slots reclassify_names; do
        if $PY "$SCRIPTS/$s.py" --self-test >/tmp/nlprep_self_$s.log 2>&1; then
            printf '  %-12s self-test ok\n' "$s"
        else
            printf '  %-12s self-test FAILED (see /tmp/nlprep_self_%s.log)\n' "$s" "$s"
            fail=1
        fi
    done
    if $PY "$SCRIPTS/check_splitter_sync.py" --quiet >/tmp/nlprep_sync.log 2>&1; then
        printf '  %-12s splitter copy identical\n' sync
    else
        printf '  %-12s splitter copy DIFFERS (see /tmp/nlprep_sync.log)\n' sync
        fail=1
    fi
    $PY "$HERE/tests/run_all.py" 2>&1 | tail -2
    if [ "$QUICK" -eq 0 ]; then
        echo "  20-paper regression needs a corpus run: corpu --limit 20"
    fi
    exit $fail
    ;;
verify)
    OUT="${1:?usage: nlprep.sh verify OUT}"
    exec $PY "$SCRIPTS/verify_output.py" "$OUT" --strict
    ;;
status)
    found=0
    for dir in test-*/; do
        [ -d "$dir" ] || continue
        found=1
        for run in "$dir"*/; do
            [ -f "$run/sentences.jsonl" ] || continue
            $PY - "$run" <<'PY'
import json, os, sys
run = sys.argv[1]
s = sum(1 for _ in open(os.path.join(run, "sentences.jsonl"), encoding="utf-8"))
f = json.load(open(os.path.join(run, "formulas.json"), encoding="utf-8"))
recs = f["formulas"] if isinstance(f, dict) else f
lex_path = os.path.join(run, "paper_lexicon.json")
open_n = "-"
if os.path.exists(lex_path):
    cons = (json.load(open(lex_path, encoding="utf-8")).get("constructions") or {})
    open_n = sum(1 for c in cons.values() if not c.get("reading"))
todos = [n for n in ("construction_todo.json", "slot_todo.json",
                     "role_todo.json", "names_todo.json")
         if os.path.exists(os.path.join(run, n))]
print("  %-40s sentences=%-5d formulas=%-6d open=%-4s todo=%s"
      % (run, s, len(recs), open_n, ",".join(todos) or "-"))
PY
        done
    done
    [ "$found" -eq 1 ] || echo "  (no test-* runs on disk)"
    ;;
clean)
    if [ $# -eq 0 ] || [ "$1" = "all" ]; then
        set -- test-*/
        [ -e "$1" ] || { echo "  (nothing to clean)"; exit 0; }
    fi
    for target in "$@"; do
        case "$target" in
        */) : ;;
        esac
        if [ -d "$target" ]; then
            echo "  rm -rf $target"
            rm -rf "$target"
        else
            echo "  skip $target (not a directory)"
        fi
    done
    ;;
names)
    exec $PY "$SCRIPTS/pending_names.py" --report "$@"
    ;;
help|--help|-h)
    usage
    ;;
*)
    echo "unknown command: $cmd" >&2
    usage
    ;;
esac
