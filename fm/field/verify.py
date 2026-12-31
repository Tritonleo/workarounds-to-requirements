"""Offline checks, fixed inputs. Never treats timings as reproducible constants."""

import csv
import hashlib
import json
import re
import tempfile
from pathlib import Path

import audit
import certify

ROOT = Path(__file__).resolve().parent
if not __debug__:
    raise RuntimeError("Assertions required")


def check():
    certify.run()
    for line in (ROOT / "SHA256SUMS").read_text().splitlines():
        digest, p = line.split("  ", 1)
        assert hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == digest, p
    for p in [*(ROOT / "data").glob("*.csv"), *(ROOT / "results").glob("*.csv")]:
        with p.open() as f:
            rows = list(csv.reader(f))
            assert len(set(map(len, rows))) == 1, p
    for p in (ROOT / "data").glob("*.json"):
        json.loads(p.read_text())
    files = list((ROOT / "proof").glob("*.lean"))
    for p in files:
        assert not re.search(r"\b(sorry|admit|axiom|unsafe)\b", p.read_text())
    q = audit.read("queries")
    assert sum(int(x["returned"]) for x in q) == 4023
    assert len(q) == 107
    expected = ROOT / "results"
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        audit.run(d)
        assert sorted(p.name for p in expected.glob("*.csv")) == sorted(
            p.name for p in d.glob("*.csv")
        )
        for p in d.glob("*.csv"):
            assert p.read_bytes() == (expected / p.name).read_bytes(), p
    print(
        "Offline tables verified. Live sources, timings and Lean are separate checks."
    )


if __name__ == "__main__":
    check()
