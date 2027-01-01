#!/usr/bin/env bash
set -euo pipefail

MAIN_INPUT="${1:-main.tex}"
ENGINE="${2:-auto}"
ENGINE="$(printf '%s' "$ENGINE" | tr '[:upper:]' '[:lower:]')"
LATEX_SHELL_ESCAPE="${LATEX_SHELL_ESCAPE:-off}"

if [[ ! -f "$MAIN_INPUT" ]]; then
  echo "ERROR: main source not found: $MAIN_INPUT" >&2
  exit 2
fi

case "$ENGINE" in
  auto|xelatex|lualatex|pdflatex) ;;
  *)
    echo "ERROR: unsupported engine: $ENGINE" >&2
    echo "Supported engines: xelatex | lualatex | pdflatex | auto" >&2
    exit 5
    ;;
esac

case "$LATEX_SHELL_ESCAPE" in
  off|0|false|no) LATEX_OPTION="-no-shell-escape" ;;
  on|1|true|yes)
    LATEX_OPTION="-shell-escape"
    echo "WARNING: shell escape is ENABLED. Use only for a trusted project after explicit approval." >&2
    ;;
  *)
    echo "ERROR: LATEX_SHELL_ESCAPE must be off or on (received: $LATEX_SHELL_ESCAPE)." >&2
    exit 6
    ;;
esac

if ! command -v latexmk >/dev/null 2>&1; then
  echo "ERROR: latexmk is not installed. No automatic installation attempted." >&2
  exit 3
fi

# Resolve the main file once. The build is later run from its directory so
# relative \input, \includegraphics, \lstinputlisting, and bibliography paths
# behave the same whether the caller is in the project root or elsewhere.
MAIN_DIR="$(cd "$(dirname "$MAIN_INPUT")" && pwd)"
MAIN_BASE="$(basename "$MAIN_INPUT")"
MAIN_PATH="$MAIN_DIR/$MAIN_BASE"

# Infer only from an explicit TeX magic comment or a clear package directive
# in the preamble. Do not infer from \settextfont snippets in document bodies.
if [[ "$ENGINE" == "auto" ]]; then
  DIRECTIVE="$(
    grep -iE '^[[:space:]]*%[[:space:]]*!TEX[[:space:]]+program[[:space:]]*=[[:space:]]*(xelatex|lualatex|pdflatex)([[:space:]]|$)' "$MAIN_PATH" \
      | head -n 1 \
      | sed -E 's/.*=[[:space:]]*([[:alpha:]]+).*/\1/' \
      | tr '[:upper:]' '[:lower:]' || true
  )"

  PREAMBLE="$(sed '/\\begin{document}/,$d' "$MAIN_PATH" | sed '/^[[:space:]]*%/d')"

  if [[ -n "$DIRECTIVE" ]]; then
    ENGINE="$DIRECTIVE"
    echo "Detected engine from TeX magic comment: $ENGINE"
  elif printf '%s\n' "$PREAMBLE" | grep -Eiq '^[[:space:]]*\\(usepackage|RequirePackage)(\[[^]]*\])?\{[^}]*luatexja'; then
    ENGINE="lualatex"
    echo "Detected LuaLaTeX from an explicit LuaTeX-ja preamble directive."
  elif printf '%s\n' "$PREAMBLE" | grep -Eiq '^[[:space:]]*\\(usepackage|RequirePackage)(\[[^]]*\])?\{[^}]*xepersian'; then
    echo "ERROR: XePersian supports both XeTeX and LuaTeX; the engine is ambiguous." >&2
    echo "Add a magic comment such as '% !TeX program = xelatex'," >&2
    echo "or pass xelatex | lualatex | pdflatex as the second argument." >&2
    exit 4
  else
    echo "ERROR: cannot safely infer the engine from '$MAIN_PATH'." >&2
    echo "Add a magic comment such as '% !TeX program = xelatex'," >&2
    echo "or pass xelatex | lualatex | pdflatex as the second argument." >&2
    exit 4
  fi
fi

cd "$MAIN_DIR"
echo "Building '$MAIN_BASE' from '$MAIN_DIR' with '$ENGINE'."
case "$ENGINE" in
  xelatex)
    latexmk -xelatex "-latexoption=$LATEX_OPTION" -interaction=nonstopmode -file-line-error -halt-on-error "$MAIN_BASE"
    ;;
  lualatex)
    latexmk -lualatex "-latexoption=$LATEX_OPTION" -interaction=nonstopmode -file-line-error -halt-on-error "$MAIN_BASE"
    ;;
  pdflatex)
    latexmk -pdf "-latexoption=$LATEX_OPTION" -interaction=nonstopmode -file-line-error -halt-on-error "$MAIN_BASE"
    ;;
  *)
    echo "ERROR: unsupported engine: $ENGINE" >&2
    echo "Supported engines: xelatex | lualatex | pdflatex | auto" >&2
    exit 5
    ;;
esac
