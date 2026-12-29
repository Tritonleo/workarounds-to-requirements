"""Run the selected input versions under the shared mandatory sandbox."""

import json
import sys
import io
import tempfile
import tarfile
from paths_scope import HERE
from core import git
import sweep
from subject_sandbox import check_output


def run(work, g, s, rt, docs):
    if g != "markdown":
        return sweep.run(work, g, s, rt, docs)
    assert rt == g
    with tempfile.TemporaryDirectory(dir=work) as d:
        with tarfile.open(fileobj=io.BytesIO(git(work / g, "archive", s, g))) as ar:
            for f in ar:
                if f.isfile() and f.name.endswith((".py", ".json", ".txt")):
                    ar.extract(f, d, filter="data")
        return json.loads(
            check_output(
                [
                    sys.executable,
                    "-I",
                    "-B",
                    "-S",
                    HERE / "markdown_engine.py",
                    work / "deps",
                ],
                input=json.dumps(docs).encode(),
                cwd=d,
                readable=[d, work / "deps"],
                timeout=65,
            )
        )
