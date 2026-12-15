#!/usr/bin/env bash
# Jev version of the single-paper pipeline, using TypeSafe Jev 1.14.
# The chat-based pipeline (llm_direct.py + scan_window.py) is untouched; this
# script is a parallel path that swaps the two model steps for typed decisions.
#
#   export TYPESAFE_API_KEY=...      # fill this in first
#   ./jev_pipeline.sh /tmp/one.txt ~/nlprep-data/one/2103.00377
set -euo pipefail
cd "$(dirname "$0")"

PAPERS="${1:?usage: jev_pipeline.sh PAPERS RUN}"
RUN="${2:?usage: jev_pipeline.sh PAPERS RUN}"
if [ -z "${JEVMODEL_API_KEY:-}${TYPESAFE_API_KEY:-}" ] && ! grep -qs '^\(JEVMODEL_API_KEY\|TYPESAFE_API_KEY\)=' "$HOME/.config/nlprep/env"; then
  echo "JEVMODEL_API_KEY is not set (shell or ~/.config/nlprep/env)" >&2
  exit 1
fi

WORK="${WORK:-/tmp/jev}"
mkdir -p "$WORK"

echo "[1/5] classify sentences with jev-1.14.0"
python3 jev_classify.py --papers "$PAPERS" --answer \
  --sents-root "$HOME/symruns" --formulas-root "$HOME/symruns" \
  --selection-root "$HOME/one" --out "$WORK/classes.jsonl"

echo "[2/5] assemble definitions and candidate edges (mechanical, unchanged)"
python3 llm_direct.py --run "$RUN" --assemble \
  --classes "$WORK/classes.jsonl" \
  --out-def "$WORK/definitions.jsonl" --out-edge "$WORK/edges.jsonl"

echo "[3/5] build check windows"
python3 build_windows.py --edges "$WORK/edges.jsonl" \
  --definitions "$WORK/definitions.jsonl" --run "$RUN" \
  --out "$WORK/context_windows.jsonl"

echo "[4/5] judge candidates with jev-1.14.0"
python3 jev_check.py --windows "$WORK/context_windows.jsonl" --answer \
  --out "$WORK/answers.jsonl"

echo "[5/5] measure against the human ground truth"
python3 edge_metrics.py --answers "$WORK/answers.jsonl" \
  --classes "$WORK/classes.jsonl" --keep premise+notation
