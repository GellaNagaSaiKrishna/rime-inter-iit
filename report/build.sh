#!/usr/bin/env bash
# Build the Track 1 report with LuaLaTeX. Installs LaTeX on first run.
# Usage: ./build.sh [file.tex]   (default: track1_report.tex)
set -euo pipefail

cd "$(dirname "$0")"
TEX="${1:-track1_report.tex}"

if ! command -v lualatex >/dev/null 2>&1; then
  echo "lualatex not found, installing TeX Live (one time)..."
  SUDO=""
  [ "$(id -u)" -ne 0 ] && SUDO="sudo"
  $SUDO apt-get update
  DEBIAN_FRONTEND=noninteractive $SUDO apt-get install -y --no-install-recommends \
    texlive-luatex texlive-latex-recommended texlive-latex-extra \
    texlive-fonts-recommended lmodern fonts-noto-core
fi

# lualatex, bibtex, then lualatex twice so citations settle. Aux files go in build/.
mkdir -p build
NAME="${TEX%.tex}"
run_latex() {
  lualatex -interaction=nonstopmode -halt-on-error -output-directory=build "$TEX" >/dev/null \
    || { echo "Build failed. See build/$NAME.log"; exit 1; }
}
run_latex
if grep -q '\\bibdata' "build/$NAME.aux"; then
  BIBINPUTS=".:" bibtex "build/$NAME" >/dev/null \
    || { echo "BibTeX failed. See build/$NAME.blg"; exit 1; }
fi
run_latex
run_latex

cp "build/$NAME.pdf" .
echo "Done: $(pwd)/$NAME.pdf"
