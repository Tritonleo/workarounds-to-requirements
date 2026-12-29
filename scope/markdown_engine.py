"""The default Python-Markdown entry, with the same per-document clock as Marko."""

from pathlib import Path
import sys
import signal
import json
from contextlib import redirect_stdout

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from subject_sandbox import require_active  # noqa:E402

require_active()
root = Path.cwd()
sys.path[:0] = [str(root), sys.argv[1]]
import importlib.util  # noqa:E402,F401
import markdown  # noqa:E402

assert root in Path(markdown.__file__).resolve().parents


def expired(signum, frame):
    raise TimeoutError


signal.signal(signal.SIGPROF, expired)


def run(x):
    try:
        signal.setitimer(signal.ITIMER_PROF, 0.10)
        return markdown.markdown(x)
    except Exception:
        return None
    finally:
        signal.setitimer(signal.ITIMER_PROF, 0)


with redirect_stdout(sys.stderr):
    values = [run(x) for x in json.load(sys.stdin)]
print(json.dumps(values))
