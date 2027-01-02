#!/usr/bin/env bash
# Use a fresh directory so that a stale .aux file cannot mask page overruns.
set -euo pipefail
cd "$(dirname "$0")"
out=$(mktemp -d)
trap 'python3 -c "import shutil,sys; shutil.rmtree(sys.argv[1])" "$out"' EXIT
latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir="$out" main.tex
python3 - "$out" <<'PY'
from pathlib import Path
import re
import sys
out = Path(sys.argv[1])
log = (out / "main.log").read_text(errors="replace")
aux = (out / "main.aux").read_text()
marker = re.search(r"\\newlabel\{mainend\}\{\{[^}]*\}\{(\d+)\}", aux)
if not marker or int(marker[1]) > 15:
    raise SystemExit("Missing page marker or main text exceeds 15 pages")
if any(msg in log for msg in ["undefined references", "undefined citations",
                              "Overfull", "multiply defined", "Missing character:"]):
    raise SystemExit("Check LaTeX warnings in the build transcript")
print(f"Main text, including disclosure, ends on page {marker[1]}")
PY
cp "$out/main.pdf" paper.pdf
