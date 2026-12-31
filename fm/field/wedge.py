"""Run the retained Python 3.12/NumPy boundary against actual Astropy sources."""

import csv
import hashlib
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

with open(sys.argv[1], "x") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(
        ["revision", "numpy", "tests", "skipped", "failures", "errors", "digest"]
    )
    for v in ["2.0.0", "2.0.2", "2.1.0"]:
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "pip",
                    "install",
                    "--only-binary=:all:",
                    "--no-deps",
                    "-q",
                    "--target",
                    tmp,
                    "numpy==" + v,
                ],
                check=True,
            )
            for r in ["base", "head"]:
                src = Path("20223" + r).resolve()
                env = dict(
                    os.environ,
                    PYTHONPATH=tmp + os.pathsep + str(src),
                    OMP_NUM_THREADS="1",
                    OPENBLAS_NUM_THREADS="1",
                    PYTHONHASHSEED="0",
                )
                out = Path(tmp) / f"{r}.xml"
                code = "import numpy,astropy,pytest,sys; assert numpy.__version__==sys.argv[1] and astropy.__file__.startswith(sys.argv[2]); sys.exit(pytest.main(sys.argv[3:]))"
                args = [
                    sys.executable,
                    "-c",
                    code,
                    v,
                    str(src),
                    "-q",
                    "-c",
                    "/dev/null",
                    "--disable-warnings",
                    "--junitxml=" + str(out),
                ]
                args += [
                    "astropy/units/tests/test_" + k + ".py"
                    for k in ("aliases", "physical", "logarithmic")
                ]
                run = subprocess.run(
                    args,
                    cwd=src,
                    env=env,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                )
                if run.returncode:
                    print(run.stdout.decode()[-1100:], flush=True)
                xml = ET.parse(out)
                cases = [
                    (t.get("classname"), t.get("name"), t.find("skipped") is not None)
                    for t in xml.iter("testcase")
                ]
                assert cases
                w.writerow(
                    [
                        r,
                        v,
                        len(cases),
                        sum(t[-1] for t in cases),
                        len(list(xml.iter("failure"))),
                        len(list(xml.iter("error"))),
                        hashlib.sha256(repr(sorted(cases)).encode()).hexdigest(),
                    ]
                )
                f.flush()
