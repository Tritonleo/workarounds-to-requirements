"""Install and execute lower-trust Python dependencies behind the subject sandbox.

The download phase accepts wheels only and never imports package code.  Installation
then runs offline in the mandatory kernel sandbox.  Callers must also use ``run``
for the first interpreter or package-provided executable started from that install.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from typing import Sequence

from subject_sandbox import REPOSITORY, SandboxUnavailable, run as sandbox_run


def pip_commands(
    host_python: str,
    target_python: str,
    wheelhouse: Path,
    requirements: Sequence[Path],
    packages: Sequence[str],
    *,
    no_deps: bool,
    target: Path | None,
) -> tuple[list[str], list[str]]:
    """Return the non-executing wheel download and sandboxed offline install commands."""
    download = [
        host_python,
        "-I",
        "-m",
        "pip",
        "download",
        "--only-binary=:all:",
        "--no-cache-dir",
        "--disable-pip-version-check",
        "--dest",
        str(wheelhouse),
    ]
    install = [
        target_python,
        "-I",
        "-m",
        "pip",
        "install",
        "--no-index",
        "--find-links",
        str(wheelhouse),
        "--only-binary=:all:",
        "--no-cache-dir",
        "--disable-pip-version-check",
    ]
    if no_deps:
        download.append("--no-deps")
        install.append("--no-deps")
    for requirement in requirements:
        download.extend(("--requirement", str(requirement)))
        install.extend(("--requirement", str(requirement)))
    if target is not None:
        install.extend(("--target", str(target)))
    download.extend(packages)
    install.extend(packages)
    return download, install


def _outside_repository(path: Path) -> Path:
    resolved = path.resolve(strict=True)
    if resolved == REPOSITORY or resolved.is_relative_to(REPOSITORY):
        raise ValueError(f"sandbox writable path must be outside the repository: {resolved}")
    return resolved


def _install_root(target_python: str, target: str | None) -> tuple[Path, Path | None]:
    if target is not None:
        requested = Path(target).absolute()
        parent = requested.parent.resolve(strict=True)
        candidate = parent / requested.name
        if candidate == REPOSITORY or candidate.is_relative_to(REPOSITORY):
            raise ValueError(f"dependency target must be outside the repository: {candidate}")
        candidate.mkdir(exist_ok=True)
        resolved = _outside_repository(candidate)
        return resolved, resolved
    executable = Path(target_python)
    if executable.parent == Path("."):
        raise ValueError("a venv Python path is required when --target is omitted")
    return _outside_repository(executable.absolute().parent.parent), None


def install_dependencies(args: argparse.Namespace) -> int:
    requirements = [Path(item).resolve(strict=True) for item in args.requirement]
    if not requirements and not args.packages:
        raise ValueError("provide at least one requirement file or package")
    install_root, target = _install_root(args.python, args.target)
    with tempfile.TemporaryDirectory(prefix="dependency-wheels-") as folder:
        wheelhouse = Path(folder)
        wheelhouse.chmod(0o755)
        download, install = pip_commands(
            sys.executable,
            args.python,
            wheelhouse,
            requirements,
            args.packages,
            no_deps=args.no_deps,
            target=target,
        )
        subprocess.run(download, check=True)
        result = sandbox_run(
            install,
            cwd=REPOSITORY,
            readable=[wheelhouse, *requirements],
            writable=[install_root],
            timeout=args.timeout,
        )
    return result.returncode


def run_dependency(args: argparse.Namespace) -> int:
    command = list(args.command)
    if command[:1] == ["--"]:
        command.pop(0)
    if not command:
        raise ValueError("missing sandbox command")
    readable = [Path(item).resolve(strict=True) for item in args.readable]
    writable = [_outside_repository(Path(item)) for item in args.writable]
    if args.xvfb:
        xvfb = Path("/usr/bin/xvfb-run")
        if not xvfb.is_file():
            raise SandboxUnavailable("GUI dependency execution requires /usr/bin/xvfb-run")
        command = [str(xvfb), "-a", *command]
    result = sandbox_run(
        command,
        cwd=Path(args.cwd).resolve(strict=True),
        readable=readable,
        writable=writable,
        timeout=args.timeout,
    )
    return result.returncode


def parser() -> argparse.ArgumentParser:
    cli = argparse.ArgumentParser(description=__doc__)
    subcommands = cli.add_subparsers(dest="operation", required=True)

    install = subcommands.add_parser("install", help="stage wheels, then install offline")
    install.add_argument("--python", required=True, help="target interpreter")
    install.add_argument("--target", help="optional pip target directory")
    install.add_argument("--requirement", action="append", default=[])
    install.add_argument("--no-deps", action="store_true")
    install.add_argument("--timeout", type=float, default=1800)
    install.add_argument("packages", nargs="*")
    install.set_defaults(handler=install_dependencies)

    execute = subcommands.add_parser("run", help="execute a dependency inside the sandbox")
    execute.add_argument("--cwd", default=os.getcwd())
    execute.add_argument("--readable", action="append", default=[])
    execute.add_argument("--writable", action="append", default=[])
    execute.add_argument("--xvfb", action="store_true")
    execute.add_argument("--timeout", type=float, default=7200)
    execute.add_argument("command", nargs=argparse.REMAINDER)
    execute.set_defaults(handler=run_dependency)
    return cli


def main(argv: Sequence[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if args.timeout <= 0:
        raise ValueError("timeout must be positive")
    return args.handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
