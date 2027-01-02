"""Rebuild unmodified published consumers using the specified pure Python backends.

No pip installation or dependency resolution. Run in a disposable environment.
Stages S and D include the check on the artifact they produce. W is a hidden
prerequisite for R and M. A fresh subprocess is used for every backend call.
"""

import argparse
import hashlib
import json
import os
import random
import subprocess
import sys
import tarfile
import tempfile
import tomllib
import urllib.request
import zipfile
from email.parser import BytesParser
from pathlib import Path
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parent
CASES = json.loads((ROOT / "inputs.json").read_text())
ACTIONS = "SRMDF"
JOBS = "SWRMDF"
NEED = ("S", "SWR", "SWM", "D", "DF")


def acquire(d, entry):
    f = d / entry["file"]
    if not f.exists():
        with urllib.request.urlopen(entry["url"], timeout=90) as req:
            f.write_bytes(req.read())
    if hashlib.sha256(f.read_bytes()).hexdigest() != entry["sha256"]:
        raise ValueError(f)
    return f


def unpack(f, d):
    with tarfile.open(f) as z:
        z.extractall(d, filter="data")
    (src,) = list(d.iterdir())
    return src


def build(env, src, out, kind, hook):
    out.mkdir()
    script = """
import importlib,sys
sys.path.insert(0,sys.argv[1])
backend=importlib.import_module(sys.argv[2])
getattr(backend, 'build_'+sys.argv[3])(sys.argv[4])
"""
    p = subprocess.run(
        [
            sys.executable,
            "-I",
            "-S",
            "-B",
            "-c",
            script,
            str(env),
            hook,
            kind,
            str(out),
        ],
        check=False,
        cwd=src,
        env={
            "PATH": os.environ["PATH"],
            "HOME": str(env.parent),
            "SOURCE_DATE_EPOCH": "1700000000",
            "LANG": "C.UTF-8",
            "TZ": "UTC",
        },
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=60,
    )
    if p.returncode:
        raise RuntimeError(p.stdout.decode(errors="replace")[-1800:])
    (f,) = list(out.iterdir())
    return f


class Pipeline:
    def __init__(self, here, pkg, env, consumer):
        self.here, self.pkg, self.env = here, pkg, env
        self.name, self.version = consumer.split("@")
        self.times = {}
        self.details = {}
        self.results = {}

    def run(self, job):
        w = self.here
        start = perf_counter_ns()
        if job in "SD":
            src = unpack(self.pkg, w / ("src-" + job))
            conf = tomllib.loads((src / "pyproject.toml").read_text())
            self.hook = conf["build-system"]["build-backend"]
            self.legal = {
                p.name: p.read_bytes()
                for p in sorted(src.glob("LICENSE*"))
                if p.is_file()
            }
            assert self.legal
            f = build(
                self.env,
                src,
                w / ("out-" + job),
                "sdist" if job == "S" else "wheel",
                self.hook,
            )
            if job == "S":
                self.source = f
                with tarfile.open(f) as z:
                    items = {
                        p.name.split("/", 1)[1]: p
                        for p in z
                        if "/" in p.name and p.isfile()
                    }
                    ok = all(
                        k in items and z.extractfile(items[k]).read() == v
                        for k, v in self.legal.items()
                    )
                    self.details["source"] = [k for k in self.legal if k in items]
            else:
                self.direct = f
                with zipfile.ZipFile(f) as z:
                    (key,) = [
                        k for k in z.namelist() if k.endswith(".dist-info/METADATA")
                    ]
                    md = BytesParser().parsebytes(z.read(key))
                    self.details["direct"] = [
                        md["Name"],
                        md["Version"],
                        md["Metadata-Version"],
                    ]
                    ok = (
                        md["Name"].lower() == self.name
                        and md["Version"] == self.version
                        and self.name + "/__init__.py" in z.namelist()
                    )
        elif job == "W":
            src = unpack(self.source, w / "again")
            self.wheel = build(self.env, src, w / "out-W", "wheel", self.hook)
        elif job == "M":
            with zipfile.ZipFile(self.wheel) as z:
                (key,) = [k for k in z.namelist() if k.endswith(".dist-info/METADATA")]
                md = BytesParser().parsebytes(z.read(key))
                files = sorted(md.get_all("License-File", []))
                self.details["metadata"] = [md["Metadata-Version"], files]
                ok = tuple(map(int, md["Metadata-Version"].split("."))) >= (
                    2,
                    4,
                ) and files == sorted(self.legal)
        elif job in "RF":
            with zipfile.ZipFile(self.wheel if job == "R" else self.direct) as z:
                (info,) = [
                    k.rsplit("/", 1)[0]
                    for k in z.namelist()
                    if k.endswith(".dist-info/METADATA")
                ]
                prefix = info + ("/licenses/" if job == "R" else "/")
                self.details[job] = sorted(
                    k[len(info) + 1 :]
                    for k in z.namelist()
                    if k.startswith(info + "/") and "LICENSE" in k
                )
                ok = all(
                    prefix + k in z.namelist() and z.read(prefix + k) == v
                    for k, v in self.legal.items()
                )
        else:
            raise ValueError(job)
        self.times[job] = (perf_counter_ns() - start + 999) // 1000
        if job != "W":
            self.results[job] = int(ok)

    def observe(self, j):
        for task in NEED[j]:
            if task not in self.times:
                self.run(task)
        return self.results[ACTIONS[j]]

    def record(self):
        return {
            "us": self.times,
            "bits": "".join(str(self.results.get(j, "-")) for j in ACTIONS),
            "details": self.details,
        }


def once(d, pkg, env, consumer, actions):
    with tempfile.TemporaryDirectory(dir=d) as tmp:
        tasks = Pipeline(Path(tmp), pkg, env, consumer)
        for i in actions:
            tasks.observe(i)
        return tasks.record()


def bench(d, rounds):
    rng = random.Random(639)
    out = []
    for case in CASES:
        pkg = acquire(d, case["package"])
        for v, wheel in zip(case["versions"], case["backends"], strict=True):
            f = acquire(d, wheel)
            with tempfile.TemporaryDirectory(dir=d) as tmp:
                env = Path(tmp) / "env"
                with zipfile.ZipFile(f) as z:
                    z.extractall(env)
                for r in range(1, rounds + 1):
                    runs = list("J" + ACTIONS)
                    rng.shuffle(runs)
                    for key in runs:
                        actions = (
                            ([0, 1, 2, 3, 4] if r % 2 else [3, 4, 0, 2, 1])
                            if key == "J"
                            else [ACTIONS.index(key)]
                        )
                        rec = once(d, pkg, env, case["consumer"], actions)
                        out.append(
                            dict(
                                project=case["project"],
                                version=v,
                                round=r,
                                mode=key,
                                **rec,
                            )
                        )
                    j = next(row for row in out[-6:] if row["mode"] == "J")
                    print(
                        case["project"],
                        v,
                        r,
                        j["bits"],
                        sum(j["us"].values()),
                        flush=True,
                    )
                    if r == 1:
                        print(j["details"], flush=True)
    return out


if __name__ == "__main__":
    arg = argparse.ArgumentParser()
    arg.add_argument("cache", type=Path)
    arg.add_argument("out", type=Path)
    arg.add_argument("--rounds", type=int, default=5)
    args = arg.parse_args()
    folder = args.cache.resolve()
    folder.mkdir(exist_ok=True, parents=True)
    results = bench(folder, args.rounds)
    args.out.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in results))
