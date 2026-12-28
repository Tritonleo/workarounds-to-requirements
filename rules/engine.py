"""Render plain Markdown from one historical checkout, with no feedback to the policy."""

from pathlib import Path
import json
import signal
import sys
from contextlib import redirect_stdout

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from subject_sandbox import require_active

require_active()
root = Path.cwd()
sys.path[:0] = [str(root / "src"), str(root), sys.argv[2]]
mode = sys.argv[1]
if mode == "mistletoe":
    import mistletoe as impl

    import inspect

    cls = getattr(impl, "HtmlRenderer", None) or impl.HTMLRenderer
    quotes = "html_escape_double_quotes" in inspect.signature(cls).parameters

    def render(x):
        lines = x.splitlines(keepends=True)
        if quotes:
            with cls(html_escape_double_quotes=True) as renderer:
                return renderer.render(impl.Document(lines))
        return impl.markdown(lines)
elif mode == "markdown":
    import importlib.util  # noqa: F401
    import markdown as impl

    render = impl.markdown
elif mode == "marko":
    import marko as impl

    md = impl.Markdown()
    render = md.convert
elif mode == "markdown-it-py":
    import markdown_it as impl

    render = impl.MarkdownIt("commonmark").render
else:
    import mistune as impl

    if mode == "mistune-core":
        render = impl.create_markdown(
            renderer=impl.HTMLRenderer(escape=False, allow_harmful_protocols=True)
        )
    else:
        render = impl.html
assert root in Path(impl.__file__).resolve().parents


def expired(signum, frame):
    raise TimeoutError()


signal.signal(signal.SIGPROF, expired)


def attempt(x):
    try:
        if mode in ("marko", "mistletoe"):
            signal.setitimer(signal.ITIMER_PROF, 0.10)
        y = render(x)
        return y if isinstance(y, str) else None
    except Exception:
        return None
    finally:
        if mode in ("marko", "mistletoe"):
            signal.setitimer(signal.ITIMER_PROF, 0)


with redirect_stdout(sys.stderr):
    results = [attempt(x) for x in json.load(sys.stdin)]
print(json.dumps(results))
