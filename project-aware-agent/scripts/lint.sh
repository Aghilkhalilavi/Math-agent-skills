#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MAIN="${1:-main.tex}"
MAIN_DIR="$(cd -- "$(dirname -- "$MAIN")" && pwd)" || exit 2
MAIN_PATH="$MAIN_DIR/$(basename -- "$MAIN")"
OUT="${2:-$MAIN_DIR/reports/chktex.txt}"
OUT="$(realpath -m -- "$OUT")"

if ! command -v chktex >/dev/null 2>&1; then
  echo "ERROR: ChkTeX is not installed; lint status is NOT RUN." >&2
  exit 3
fi
if [[ ! -f "$MAIN_PATH" ]]; then
  echo "ERROR: source file not found: $MAIN_PATH" >&2
  exit 2
fi
if [[ "$OUT" -ef "$MAIN_PATH" || "$OUT" -ef "$ROOT/.chktexrc" ]]; then
  echo "ERROR: lint report must not overwrite source or configuration." >&2
  exit 2
fi
if [[ -e "$OUT" || -L "$OUT" ]]; then
  echo "ERROR: lint report already exists; choose a fresh report path." >&2
  exit 2
fi
mkdir -p "$(dirname "$OUT")"
set -o noclobber
set +e
(cd "$MAIN_DIR" && CHKTEXRC="${CHKTEXRC:-$ROOT}" chktex -q -l "$ROOT/.chktexrc" "$MAIN_PATH") > "$OUT" 2>&1
RC=$?
set -e
if [[ "$RC" -ne 0 ]]; then
  cat "$OUT" >&2
  echo "ChkTeX failed with exit code $RC; see $OUT" >&2
  exit "$RC"
fi
if [[ -s "$OUT" ]]; then
  cat "$OUT"
  echo "FAIL: ChkTeX produced diagnostics; see $OUT" >&2
  exit 1
fi
echo "PASS: ChkTeX completed with no unsuppressed warnings. Report: $OUT"
