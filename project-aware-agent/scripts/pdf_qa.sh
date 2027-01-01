#!/usr/bin/env bash
set -euo pipefail

PDF_INPUT="${1:-main.pdf}"
DPI_INPUT="${DPI:-120}"
if [[ ! -f "$PDF_INPUT" ]]; then
  echo "ERROR: PDF not found: $PDF_INPUT" >&2
  exit 2
fi

if ! [[ "$DPI_INPUT" =~ ^[0-9]+$ ]]; then
  echo "ERROR: DPI must be an integer between 36 and 600 (received: $DPI_INPUT)." >&2
  exit 4
fi
# Force decimal interpretation so values such as 090 do not trigger Bash octal errors.
DPI_NORMALIZED="${DPI_INPUT#"${DPI_INPUT%%[!0]*}"}"
DPI_NORMALIZED="${DPI_NORMALIZED:-0}"
if (( ${#DPI_NORMALIZED} > 3 )); then
  echo "ERROR: DPI must be between 36 and 600." >&2
  exit 4
fi
DPI_NUM=$((10#$DPI_NORMALIZED))
if (( DPI_NUM < 36 || DPI_NUM > 600 )); then
  echo "ERROR: DPI must be an integer between 36 and 600 (received: $DPI_INPUT)." >&2
  exit 4
fi

for tool in pdfinfo pdffonts pdftotext pdftoppm; do
  if ! command -v "$tool" >/dev/null 2>&1; then
    echo "ERROR: required QA tool not installed: $tool" >&2
    exit 3
  fi
done

# Normalize the path so files beginning with '-' and paths containing spaces work safely.
PDF_DIR="$(cd "$(dirname "$PDF_INPUT")" && pwd)"
PDF="$PDF_DIR/$(basename "$PDF_INPUT")"
PDF_BASE="${PDF%.pdf}"

# Keep all QA artifacts in a fresh directory. Never overwrite or delete user files.
QA_DIR="$(mktemp -d "${PDF_BASE}.qa.XXXXXX")"
INFO_FILE="$QA_DIR/pdfinfo.txt"
FONT_FILE="$QA_DIR/pdffonts.txt"
TEXT_FILE="$QA_DIR/extracted.txt"
RENDER_DIR="$QA_DIR/rendered"
mkdir -p "$RENDER_DIR"

pdfinfo "$PDF" > "$INFO_FILE"
pdffonts "$PDF" > "$FONT_FILE"
pdftotext -layout "$PDF" "$TEXT_FILE"
pdftoppm -png -r "$DPI_NUM" "$PDF" "$RENDER_DIR/page"

EXPECTED_PAGES="$(awk '/^Pages:/ {print $2; exit}' "$INFO_FILE")"
ACTUAL_PAGES="$(find "$RENDER_DIR" -maxdepth 1 -type f -name 'page-*.png' | wc -l | tr -d ' ')"

if [[ -z "$EXPECTED_PAGES" || "$EXPECTED_PAGES" != "$ACTUAL_PAGES" ]]; then
  echo "ERROR: rendered page count mismatch: PDF=$EXPECTED_PAGES, images=$ACTUAL_PAGES" >&2
  exit 5
fi

echo "===== PDF INFO ====="
cat "$INFO_FILE"
echo "===== FONTS ====="
cat "$FONT_FILE"
echo "===== EXTRACTED TEXT ====="
echo "Extracted text: $TEXT_FILE"
echo "QA output directory: $QA_DIR/"
echo "Rendered pages: $ACTUAL_PAGES at ${DPI_NUM} DPI in $RENDER_DIR/"
echo "NOTE: A unique QA directory is used; existing files are never overwritten or deleted. This script checks metadata, font listing, text extraction and page rendering; a human or independent Reviewer must still inspect the pages and scientific content."
