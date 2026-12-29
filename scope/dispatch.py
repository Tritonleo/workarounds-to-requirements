"""Isolated reference queries; no subject snapshots or outcomes are passed."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths_scope import HERE
from reference import reference, require_active, check_output
from policy_scope import policies


def request(work, obj):
    lib = (work / "build/src/libcmark.so").resolve()
    return json.loads(
        check_output(
            [sys.executable, "-I", "-B", HERE / "dispatch.py", lib],
            input=json.dumps(obj).encode(),
            readable=[lib],
            timeout=150,
        )
    )


if __name__ == "__main__":
    require_active()
    args = json.load(sys.stdin)
    z, sets, caps = policies(**args, lookup=reference(sys.argv[1]))
    print(json.dumps(z))
