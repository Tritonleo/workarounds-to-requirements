"""Re-execute pinned compatibility slices. See README before running."""

import argparse
import ast
import csv
import hashlib
import itertools
import os
import re
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / ".sources"
RESULTS = ROOT / "results"


def fetch(row, reload):
    dest = CACHE / row["name"]
    if reload or not dest.exists():
        url = "https://raw.githubusercontent.com/{repo}/{commit}/{path}".format(**row)
        data = subprocess.check_output(
            ["curl", "-fsSL", "--retry", "2", "--max-time", "40", url]
        )
    else:
        data = dest.read_bytes()
    if hashlib.sha256(data).hexdigest() != row["sha256"]:
        raise ValueError(f"hash mismatch: {dest}")
    dest.write_bytes(data)


def load(name):
    return (CACHE / name).read_text()


def save(name, header, rows):
    with (RESULTS / f"{name}.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header.split())
        w.writerows(rows)


def moby(go):
    rows = []
    for i, label in enumerate(["prior", "raise", "restore"]):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            def put(sub, txt):
                p = root / sub
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(txt)

            cfg, gate, cmp = [load(f"m{i}_{j}") for j in (0, 1, 3)]
            constants = dict(re.findall(r'^\s*(\w*APIVersion) = "(1\.\d+)"', cfg, re.MULTILINE))
            [key] = re.findall(r"^\s*MinAPIVersion:\s+(\w+),", cfg, re.MULTILINE)
            floor = constants[key]
            put("go.mod", "module github.com/moby/moby\n\ngo 1.22\n")
            put(
                "v2/daemon/config/config.go",
                f'''package config
const Default = "{floor}"
const MinAPIVersion = "{constants["MinAPIVersion"]}"
const MaxAPIVersion = "{constants["MaxAPIVersion"]}"
''',
            )
            put(
                "v2/daemon/server/httputils/key.go",
                "package httputils\ntype APIVersionKey struct{}\n",
            )
            put("v2/daemon/server/middleware/version.go", gate)
            [where] = re.findall(r'"github.com/moby/moby/([^"]+/versions)"', gate)
            put(where + "/compare.go", cmp)
            put("gate.go", (ROOT / "gate.go").read_text())
            env = dict(
                os.environ,
                GOWORK="off",
                GOPROXY="off",
                GOTOOLCHAIN="local",
                CGO_ENABLED="0",
            )
            out = subprocess.check_output(
                [go, "run", "gate.go"], cwd=root, env=env, text=True
            )
            for default, low, high, client, passed in csv.reader(out.splitlines()):
                c, a, b = [int(x.split(".")[1]) for x in (client, low, high)]
                assert (a <= c <= b) == (passed == "true")
                rows.append(
                    (label, int(default == "true"), a, b, c, int(passed == "true"))
                )
    # Separate endpoint-level guard. No inference about a full Docker deployment.
    assert '"VirtualSize": images[i].Size' not in load("mii")
    assert re.search(
        r'if versions.LessThan\(version, "1.44"\) \{[^}]*"VirtualSize": images\[i\].Size',
        load("mi"),
    )
    save("moby", "version default minimum maximum client passed", rows)
    print("Moby", len(rows))


def install(path, txt):
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(txt)
    path.chmod(0o755)


def vscode():
    # Only emulate library discovery. Execute original tests and status propagation.
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        marker = "ENTRY-STUB"
        install(base / "node", "#!/bin/sh\necho ENTRY-STUB\n")
        install(base / "bin" / "ldd", '#!/bin/sh\necho "ldd (GNU libc)"\n')
        (base / "os-release").write_text("ID=ubuntu\n")
        for rel, wrap, helper in [
            ("1.85.2", "vold", None),
            ("1.86.0", "vv1", "v1"),
            ("1.86.1", "vv2", "v2"),
        ]:

            def redirect(txt):
                for orig, mock in [
                    ("/tmp/vscode-skip-server-requirements-check", "absent"),
                    ("/etc/os-release", "os-release"),
                    ("/sbin/ldconfig", "ldconfig"),
                    ("/usr/lib64/", "absent/"),
                    ("/usr/lib/", "absent/"),
                ]:
                    txt = txt.replace(orig, tmp + "/" + mock)
                return txt

            install(base / "bin" / "code", redirect(load(wrap)))
            if helper:
                install(
                    base / "bin" / "helpers" / "check-requirements.sh",
                    redirect(load(helper)),
                )
            for g, x in itertools.product(
                (17, 23, 27, 28, 31, 35), (19, 22, 24, 25, 26, 30)
            ):
                libc = base / "libc.so.6"
                libc.write_text(f"GNU C Library stable release version 2.{g}.\n")
                libcpp = base / f"libstdc++.so.6.0.{x}"
                libcpp.write_text(f"GLIBCXX_3.4.{x}\n")
                install(
                    base / "ldconfig",
                    f"#!/bin/sh\necho 'libc.so.6 => {libc}'\n"
                    f"echo 'libstdc++.so.6 => {libcpp}'\n",
                )
                out = subprocess.run(
                    [str(base / "bin" / "code")],
                    capture_output=True,
                    text=True,
                    env={"PATH": tmp + "/bin:/usr/bin:/bin", "LC_ALL": "C"},
                )
                passed = marker in out.stdout.splitlines()
                diagnostic = "Missing required dependencies" in out.stdout
                expected = g < 28 or x < 25
                assert diagnostic == (helper is not None and expected), out
                assert passed == (helper != "v1" or not expected), out
                assert out.returncode == (0 if passed else 99), out
                rows.append((rel, g, x, out.returncode, int(passed), int(diagnostic)))
    save(
        "vscode",
        "release glibc_minor libstdcxx_file_patch exit reached_stub diagnostic",
        rows,
    )
    print("VS Code", len(rows))


def table(code, name):
    [node] = [
        n
        for n in ast.parse(code).body
        if isinstance(n, ast.AnnAssign)
        and isinstance(n.target, ast.Name)
        and n.target.id == name
    ]
    return ast.literal_eval(node.value)


def pytorch():
    rows = []
    for name, tag in [
        ("p2", "before"),
        ("p3", "restore"),
        ("p4", "2.8"),
        ("p6", "2.11"),
    ]:
        src = load(name)
        # Execute only architecture dispatch. No compilation or upload.
        start = "remove_archs() {" if name == "p6" else "case ${CUDA_VERSION} in"
        stop = 'echo "${TORCH_CUDA_ARCH_LIST}"'
        segment = src[src.index(start) : src.index(stop, src.index(start)) + len(stop)]
        for cuda, package in itertools.product(
            ["12.6", "12.8", "12.9"], ["manywheel", "libtorch"]
        ):
            env = {
                "PATH": "/usr/bin:/bin",
                "CUDA_VERSION": cuda,
                "PACKAGE_TYPE": package,
                "ARCH": "x86_64",
            }
            value = subprocess.check_output(
                ["bash", "-eu", "-c", segment], env=env, text=True
            )
            rows.append(
                [tag, cuda, "x86_64", package, value.strip().splitlines()[-1], ""]
            )
    for i, label in enumerate(("missing", "add", "extend")):
        build = load(f"c{i}_0")
        matrix = table(build, "TORCH_CUDA_ARCH_LIST_TABLE")
        assert matrix == table(load(f"c{i}_1"), "PYTORCH_RELEASES_CODE_CC")
        fn = next(
            n
            for n in ast.parse(build).body
            if isinstance(n, ast.FunctionDef) and n.name == "torch_cuda_arch_list"
        )
        env = {
            "TORCH_CUDA_ARCH_LIST_TABLE": matrix,
            "_PTX_ARCHES": table(build, "_PTX_ARCHES"),
        }
        exec(compile(ast.Module(body=[fn], type_ignores=[]), label, "exec"), env)
        workflow = load(f"c{i}_3")
        block = workflow.split("\n  manywheel-cuda-cu129-build:\n")[1].split("\n\n")[0]
        minutes = int(re.search(r"timeout-minutes: (\d+)", block)[1])
        assert minutes == [280, 280, 400][i]
        for cuda, arch in itertools.product(
            ["12.6", "12.9", "13.0", "13.2"], ["x86_64", "aarch64"]
        ):
            try:
                value = env["torch_cuda_arch_list"](cuda, arch)
            except SystemExit as e:
                assert i == 0 and str(e) == "unknown cuda version 12.9"
                value = "UNKNOWN"
            assert (value == "UNKNOWN") == (i == 0 and cuda == "12.9")
            rows.append(
                [
                    label,
                    cuda,
                    arch,
                    "manywheel",
                    value,
                    minutes if cuda == "12.9" and arch == "x86_64" else "",
                ]
            )
    save("pytorch", "version cuda arch package targets cu129_job_minutes", rows)
    print("PyTorch", len(rows))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--refresh", action="store_true", help="download even if cached"
    )
    parser.add_argument("--go", default="go")
    args = parser.parse_args()
    CACHE.mkdir(exist_ok=True)
    RESULTS.mkdir(exist_ok=True)
    with (ROOT / "sources.csv").open() as f, ThreadPoolExecutor(5) as pool:
        hashes = list(csv.DictReader(f))
        list(pool.map(lambda row: fetch(row, args.refresh), hashes))
    print("Sources checked", len(hashes))
    moby(args.go)
    vscode()
    pytorch()
