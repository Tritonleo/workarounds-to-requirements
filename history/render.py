"""Mistune public test entry points. No third-party test discovery."""

import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from subject_sandbox import require_active

require_active()

sys.path.insert(0, str(Path.cwd() / "src"))
import mistune

assert Path.cwd() in Path(mistune.__file__).resolve().parents


def run(x):
    try:
        if sys.argv[1] == "mistune-main":
            return mistune.html(x)
        md = mistune.create_markdown(
            renderer=mistune.HTMLRenderer(escape=False, allow_harmful_protocols=True)
        )
        return md(x)
    except Exception:
        return None


print(json.dumps([run(x) for x in json.load(sys.stdin)]))
