"""Prepare a clean, offline review bundle. Inspect manually before depositing."""

import subprocess
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent.parent
folders = ["slack", "replay-lab", "info-bound", "shared-cost"]
files = subprocess.check_output(["git", "ls-files", "-z", "--", *folders], cwd=ROOT)
entries = [ROOT / f for f in files.decode().split("\0") if f and not f.endswith(".md")]
paper = ROOT / "paper"
entries.extend([paper / f for f in ("reproduce.sh", "review_checks.py", "validate.py")])
entries.extend(sorted((paper / "evidence").glob("*.csv")))
with ZipFile("replication.zip", "w", compression=ZIP_DEFLATED) as z:
    z.write(paper / "REPLICATION.md", "README.md")
    for path in entries:
        z.write(path, path.relative_to(ROOT))
print("Packed", len(entries), "files plus README")
