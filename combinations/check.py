"""Offline verification, including locked resources and both independent reporting units."""

from hashlib import sha256
import subprocess
import sys
from builds import ROOT, DATA, REPOS
from evaluate import evaluate

if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    for line in (ROOT / "evidence.sha256").read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        if sha256((ROOT / name).read_bytes()).hexdigest() != digest:
            raise ValueError("Changed evidence: " + name)
    subprocess.run(
        [sys.executable, "-E", "-B", ROOT / "test_combinations.py"], check=True
    )
    evaluate(DATA, list(REPOS), True)
    evaluate(DATA / "releases", [a for a in REPOS if a != "gomarkdown"], True)
