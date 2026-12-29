"""One isolated historical source tree per interpreter. No installers or extensions."""

import sys
import importlib.util  # noqa: F401 (needed by historical Python-Markdown under -S)
from contextlib import redirect_stdout
from pathlib import Path
from importlib import import_module
import json

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from subject_sandbox import require_active

require_active()

folder, deps, app = sys.argv[1:]
sys.path[:] = [folder, deps] + sys.path
name = {
    "markdown-it-py": "markdown_it",
    "commonmark.py": "CommonMark"
    if (Path(folder) / "CommonMark").is_dir()
    else "commonmark",
}.get(app, app)
m = import_module(name)
assert Path(folder) in Path(m.__file__).resolve().parents
if app == "markdown-it-py":

    def render(s):
        return m.MarkdownIt().render(s)
elif app == "commonmark.py":
    render = m.commonmark
elif app == "marko":
    if hasattr(m, "Markdown"):

        def render(s):
            return m.Markdown().convert(s)
    else:
        render = m.markdown
else:
    render = m.markdown


def run(x):
    try:
        y = render(x)
        return y if isinstance(y, str) else None
    except Exception:
        return None


with redirect_stdout(sys.stderr):
    outputs = [run(x) for x in json.load(sys.stdin)]
print(json.dumps(outputs))
