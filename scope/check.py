"""Recompute the screen, policy choices, budgets and scores from inert stored records."""

from hashlib import sha256
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def main():
    if not __debug__:
        raise RuntimeError("enable assertions")
    for d in (
        "scope",
        "placement",
        "triggers",
        "rules",
        "history",
        "semantic",
        "combinations",
    ):
        root = HERE.parent / d
        for line in (root / "evidence.sha256").read_text().splitlines():
            digest, name = line.split(maxsplit=1)
            if sha256((root / name).read_bytes()).hexdigest() != digest:
                raise ValueError(f"Evidence changed: {d}/{name}")
    for script in ["test_scope.py", "score_scope.py"]:
        args = [] if script.startswith("test_") else ["results", "--check"]
        subprocess.run(
            [sys.executable, "-E", "-B", script, *args], check=True, cwd=HERE
        )
    print("Reproduced support, chapters, structures, budgets and stage outcomes.")


if __name__ == "__main__":
    main()
