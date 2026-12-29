"""Re-render Markdown, parse again with the same version, then compare HTML."""

import sys
from contextlib import redirect_stdout
from pathlib import Path
import json
import signal

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from subject_sandbox import require_active

require_active()
root = Path.cwd()
sys.path[:0] = [str(root / "src"), str(root), sys.argv[2]]
if sys.argv[1] == "typographer":
    import markdown_it as impl

    def md(x):
        return x

    parser = impl.MarkdownIt().enable("replacements")
    parser.options["typographer"] = True
    html = parser.render
elif sys.argv[1] == "marko":
    import marko as impl
    from marko.md_renderer import MarkdownRenderer

    md = impl.Markdown(renderer=MarkdownRenderer).convert
    html = impl.Markdown().convert
else:
    import mistune as impl
    from mistune.renderers.markdown import MarkdownRenderer

    md = impl.create_markdown(renderer=MarkdownRenderer())
    html = impl.html
assert root in Path(impl.__file__).resolve().parents


def timeout(signum, frame):
    raise TimeoutError


def entry(x):
    try:
        signal.setitimer(signal.ITIMER_PROF, 0.15)
        return html(md(x))
    except Exception:
        return None
    finally:
        signal.setitimer(signal.ITIMER_PROF, 0)


signal.signal(signal.SIGPROF, timeout)
with redirect_stdout(sys.stderr):
    results = [entry(x) for x in json.load(sys.stdin)]
print(json.dumps(results))
