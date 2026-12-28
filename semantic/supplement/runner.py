"""Mistune snapshots with html() as the common core rendering entry point."""

import json
from pathlib import Path
import sys
from contextlib import redirect_stdout

folder, deps, app = sys.argv[1:]
assert app == "mistune"
sys.path[:] = [folder, deps] + sys.path
import mistune

assert Path(folder) in Path(mistune.__file__).resolve().parents


def render(x):
    try:
        y = mistune.html(x)
        return y if isinstance(y, str) else None
    except Exception:
        return None


with redirect_stdout(sys.stderr):
    results = [render(x) for x in json.load(sys.stdin)]
print(json.dumps(results))
