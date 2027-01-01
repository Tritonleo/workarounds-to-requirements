"""Audit all test outcomes. Planning and replay use separate files."""

import json
import os
import platform
import subprocess
import sys
from importlib.metadata import version

from sources import HISTORY, ROOT, STAGES, check


def collect():
    obs, ns = {}, {}
    for k, history in HISTORY.items():
        obs[k], ns[k] = {}, {}
        for stage in STAGES:
            check(k, stage)
            out = subprocess.check_output(
                [sys.executable, "-B", str(ROOT / "probes.py"), k, stage],
                env={
                    "PATH": os.environ["PATH"],
                    "LANG": "C.UTF-8",
                    "TZ": "UTC",
                    "PYTHONHASHSEED": "0",
                    "PYTHONNOUSERSITE": "1",
                },
                timeout=45,
            )
            record = json.loads(out)
            ns[k][stage] = record.pop("ns")
            obs[k][stage] = dict(sha=history[stage], **record)
            print(k, stage, record["raw"], record["extra"], flush=True)
    return obs, {
        "python": platform.python_version(),
        "system": platform.system(),
        "babel": version("Babel"),
        "markupsafe": version("MarkupSafe"),
        "ns": ns,
    }


if __name__ == "__main__":
    obs, times = collect()
    target = ROOT / "data"
    if "--record" in sys.argv:
        for name, obj in (("raw", obs), ("times", times)):
            (target / f"{name}.json").write_text(json.dumps(obj, indent=2) + "\n")
    elif obs != json.loads((target / "raw.json").read_text()):
        raise ValueError("Raw observations differ")
    else:
        print("All raw observations match. Local timing samples discarded.")
