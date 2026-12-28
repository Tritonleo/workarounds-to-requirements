"""Rebuild temporal membership, decisions, scores and all diagnostic tables offline."""

from hashlib import sha256
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    for root in (
        HERE,
        HERE.parent / "rules",
        HERE.parent / "history",
        HERE.parent / "semantic",
        HERE.parent / "combinations",
    ):
        for line in (root / "evidence.sha256").read_text().splitlines():
            digest, name = line.split(maxsplit=1)
            if sha256((root / name).read_bytes()).hexdigest() != digest:
                raise ValueError("Modified evidence " + name)
    for script, args in [
        ("test_triggers.py", []),
        ("score.py", ["results", "--check"]),
        ("corroborate.py", ["results", "--check"]),
        ("effects.py", ["results", "--check"]),
    ]:
        subprocess.run(
            [sys.executable, "-E", "-B", script, *args], cwd=HERE, check=True
        )
    print(
        "Pre-change evidence, trigger extraction evidence, paired selection and diagnostics reproduced."
    )
