"""Offline deterministic verification, with optional source-engine reproduction."""

import hashlib
import subprocess
import sys
from pathlib import Path


def snapshot():
    return {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in Path("results").glob("*")
        if p.is_file()
    }


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions must be enabled")
    if sys.argv[1:] not in ([], ["--engines"]):
        raise SystemExit("python3 verify.py [--engines]")
    before = snapshot()
    if "--engines" in sys.argv:
        for mod in ["replay.mjs", "relative.mjs"]:
            subprocess.run(["node", mod], check=True)
    for script in ["grid.py", "products.py", "boxes.py", "relative.py", "evidence.py"]:
        subprocess.run([sys.executable, script], check=True)
    after = snapshot()
    changed = [p for p in set(before) | set(after) if before.get(p) != after.get(p)]
    if changed:
        raise RuntimeError(f"changed outputs: {changed}")
    print(
        len(after),
        "result files unchanged; bench.json is archived input; wall times not rerun",
    )
