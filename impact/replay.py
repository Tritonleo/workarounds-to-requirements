"""Execute the frozen inputs, then re-run LG on demand without access to other results."""

from pathlib import Path
import tempfile
import sys
from versions import build, invoke, load, save
from selectors_four import Trial, visible


def sign(y, a, b):
    if a == y:
        return "=" if b == y else "-"
    return "+" if b == y else ("x" if a == b else "~")


def replay(work, out):
    results, live = {}, {}
    histories = load("external")
    with tempfile.TemporaryDirectory(dir=work) as directory:
        for c, t in load("tasks").items():
            app = t["project"]
            versions = [
                build(work, Path(directory), app, k) for k in histories[c]["shas"]
            ]
            rows = t["rows"]

            def request(k):
                return [rows[k]["spec"], rows[k]["x"], t["options"]]

            # Only the chosen ids from O/B, in separate processes.
            trace = []

            def observe(k):
                a, b = [invoke(d, app, [request(k)])[0] for d in versions[:2]]
                trace.append([k, a, b])
                return sign(rows[k]["want"], a, b)

            Trial(visible(t)).run("LG", observe)
            live[c] = trace
            inputs = list(map(request, rows))
            columns = [invoke(d, app, inputs) for d in versions]
            results[c] = dict(zip(rows, zip(*columns, strict=True), strict=True))
            print(c, len(inputs), trace, flush=True)
    save(out / "observations.json", results)
    save(out / "live.json", live)


if __name__ == "__main__":
    replay(Path(sys.argv[1]).resolve(), Path(sys.argv[2]))
