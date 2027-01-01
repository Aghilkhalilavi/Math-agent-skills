#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mode="${1:-full}"; profile="${2:-digital}"; sides="${3:-oneside}"
case "$mode" in full|practice|bank|answers|tips|review|formula) ;; *) echo 'Invalid mode' >&2; exit 2;; esac
[[ "$profile" != print ]] || profile=mono
case "$profile" in digital|ink|mono) ;; *) echo 'Invalid profile' >&2; exit 2;; esac
case "$sides" in oneside|twoside) ;; *) echo 'Invalid sides' >&2; exit 2;; esac
command -v xelatex >/dev/null
mkdir -p build
job="math-${mode}-${profile}-${sides}"
stage="$(mktemp -d "build/.${job}.XXXXXXXX")"
# Output only moves into the published path following a clean, validated build.
for pass in 1 2 3; do
  if ! xelatex -no-shell-escape -halt-on-error -interaction=nonstopmode -output-directory="$stage" -jobname="$job" "\\def\\MathMode{$mode}\\def\\MathPrint{$profile}\\def\\MathSides{$sides}\\input{main.tex}" >"$stage/pass$pass.txt" 2>&1; then
    echo "Compile failed; see $stage/pass$pass.txt. Previous output, if any, is NOT current." >&2; exit 1
  fi
done
log="$stage/$job.log"
grep -q 'MATHBOOK-TEMPLATE-ID: math-education-template@2.5.0' "$log"
grep -q 'MATHBOOK PERSIAN FONT: XB Niloofar (required)' "$log"
if grep -E '^!|Missing character|Overfull|LaTeX Warning: (Reference|Hyper reference|There were undefined|Label\(s\) may have changed)|Package rerunfilecheck Warning' "$log"; then echo 'Critical build diagnostics; not publishing PDF.' >&2; exit 1; fi
if command -v pdffonts >/dev/null; then
  pdffonts "$stage/$job.pdf" >"$stage/fonts.txt"
  grep -Ei 'XBNiloofar[[:space:]].*yes[[:space:]]+yes' "$stage/fonts.txt" >/dev/null
  grep -Ei 'XBNiloofar-Bold[[:space:]].*yes[[:space:]]+yes' "$stage/fonts.txt" >/dev/null
else
  echo 'pdffonts unavailable: embedding gate must be verified before delivery.' >&2
fi
test -s "$stage/$job.pdf"
for ext in pdf log aux out; do cp "$stage/$job.$ext" "build/$job.$ext"; done
if [[ -f "$stage/fonts.txt" ]]; then cp "$stage/fonts.txt" "build/$job-fonts.txt"; fi
printf 'Built and checked: build/%s.pdf\n' "$job"
