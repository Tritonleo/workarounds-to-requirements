"""Mandatory kernel sandbox for executing archived or historical subject code.

The replay scripts intentionally execute code from lower-trust repositories.  Keep
all such execution behind this module so a missing sandbox is an error rather than
an implicit fallback to the researcher's account.
"""

from __future__ import annotations

import errno
import json
import os
from pathlib import Path
import platform
import pwd
import resource
import shutil
import signal
import stat
import struct
import subprocess
import sys
from typing import Iterable, Mapping, Sequence


REPOSITORY = Path(__file__).resolve().parents[1]
_MARKER = "WORKAROUNDS_SUBJECT_SANDBOX"
_SAFE_ENV = {
    "CGO_ENABLED",
    "DART_SUPPRESS_ANALYTICS",
    "GOCACHE",
    "GOMAXPROCS",
    "GOPATH",
    "GOPROXY",
    "GOSUMDB",
    "GOTOOLCHAIN",
    "LANG",
    "LC_ALL",
    "NODE_PATH",
    "TZ",
}
_SYSTEM_PATHS = (
    "/usr",
    "/bin",
    "/sbin",
    "/lib",
    "/lib64",
    "/etc/alternatives",
    "/etc/fonts",
    "/etc/X11",
    "/etc/ld.so.cache",
    "/etc/ld.so.conf",
    "/etc/ld.so.conf.d",
    "/etc/localtime",
)
_SYSTEM_RUNTIME_ROOTS = tuple(
    Path(item) for item in ("/usr", "/bin", "/sbin", "/usr/local")
)
_BROAD_RUNTIME_ROOTS = tuple(
    Path(item)
    for item in (
        "/",
        "/dev",
        "/home",
        "/media",
        "/mnt",
        "/opt",
        "/proc",
        "/root",
        "/run",
        "/srv",
        "/sys",
        "/tmp",
        "/var",
        "/var/tmp",
    )
) + (REPOSITORY.parent,)
_HOME_CONTAINERS = (Path("/home"), Path("/Users"))
_CREDENTIAL_DIRECTORIES = (
    (".ssh",),
    (".aws",),
    (".azure",),
    (".config", "gcloud"),
    (".docker",),
    (".gnupg",),
    (".kube",),
)
_CREDENTIAL_DIRECTORY_NAMES = frozenset(
    parts[0] for parts in _CREDENTIAL_DIRECTORIES
)

# Syscalls that are unnecessary for the replay adapters and disproportionately
# useful for escaping or inspecting another process.  Network access is denied by
# a separate network namespace; ordinary threading and local IPC remain available.
_DENIED_SYSCALLS = {
    "x86_64": (
        101,  # ptrace
        155,  # pivot_root
        165,  # mount
        166,  # umount2
        175,  # init_module
        176,  # delete_module
        246,  # kexec_load
        248,  # add_key
        249,  # request_key
        250,  # keyctl
        272,  # unshare
        298,  # perf_event_open
        304,  # open_by_handle_at
        308,  # setns
        310,  # process_vm_readv
        311,  # process_vm_writev
        313,  # finit_module
        321,  # bpf
        323,  # userfaultfd
    ),
    "aarch64": (
        39,  # umount2
        40,  # mount
        41,  # pivot_root
        97,  # unshare
        104,  # kexec_load
        105,  # init_module
        106,  # delete_module
        117,  # ptrace
        217,  # add_key
        218,  # request_key
        219,  # keyctl
        241,  # perf_event_open
        265,  # open_by_handle_at
        268,  # setns
        270,  # process_vm_readv
        271,  # process_vm_writev
        273,  # finit_module
        280,  # bpf
        282,  # userfaultfd
    ),
}
_AUDIT_ARCH = {"x86_64": 0xC000003E, "aarch64": 0xC00000B7}


class SandboxUnavailable(RuntimeError):
    """The mandatory containment boundary could not be established."""


def _trusted_bwrap() -> Path:
    for name in ("/usr/bin/bwrap", "/bin/bwrap", "/usr/local/bin/bwrap"):
        candidate = Path(name)
        if not candidate.is_file():
            continue
        info = candidate.stat()
        if info.st_uid == 0 and not info.st_mode & (stat.S_IWGRP | stat.S_IWOTH):
            return candidate
    raise SandboxUnavailable(
        "subject replay requires a root-owned, non-writable Bubblewrap executable"
    )


def _seccomp_filter() -> int:
    machine = platform.machine().lower()
    machine = "aarch64" if machine in {"arm64", "aarch64"} else machine
    if machine not in _DENIED_SYSCALLS:
        raise SandboxUnavailable(f"no subject seccomp policy for architecture {machine!r}")
    if not hasattr(os, "memfd_create"):
        raise SandboxUnavailable("memfd_create is required for the subject seccomp policy")

    # Linux classic BPF over struct seccomp_data.  A wrong architecture is killed;
    # listed syscalls receive EPERM; every other syscall continues to be constrained
    # by namespaces, mounts, capabilities, no-new-privileges, and rlimits.
    load_word = 0x20
    jump_equal = 0x15
    return_value = 0x06
    kill_process = 0x80000000
    errno_result = 0x00050000 | errno.EPERM
    allow = 0x7FFF0000
    instructions = [
        (load_word, 0, 0, 4),
        (jump_equal, 1, 0, _AUDIT_ARCH[machine]),
        (return_value, 0, 0, kill_process),
        (load_word, 0, 0, 0),
    ]
    for number in _DENIED_SYSCALLS[machine]:
        instructions.extend(
            ((jump_equal, 0, 1, number), (return_value, 0, 0, errno_result))
        )
    instructions.append((return_value, 0, 0, allow))
    fd = os.memfd_create("subject-seccomp", os.MFD_CLOEXEC)
    os.write(fd, b"".join(struct.pack("=HBBI", *item) for item in instructions))
    os.lseek(fd, 0, os.SEEK_SET)
    return fd


def _resolved(paths: Iterable[os.PathLike[str] | str]) -> list[Path]:
    result = []
    for raw in paths:
        path = Path(raw).resolve(strict=True)
        if path not in result:
            result.append(path)
    return result


def _parents(paths: Iterable[Path]) -> list[Path]:
    result = set()
    for path in paths:
        parent = path if path.is_dir() else path.parent
        while parent != parent.parent:
            result.add(parent)
            parent = parent.parent
    return sorted(result, key=lambda item: (len(item.parts), str(item)))


def _environment(extra: Mapping[str, str] | None) -> dict[str, str]:
    clean = {
        "HOME": "/tmp/home",
        "PATH": "/usr/local/bin:/usr/bin:/bin",
        "TMPDIR": "/tmp",
        "TZ": "UTC",
        "LANG": "C.UTF-8",
        _MARKER: "1",
    }
    for key, value in (extra or {}).items():
        if key in _SAFE_ENV:
            clean[key] = str(value)
    return clean


def _host_homes() -> tuple[Path, ...]:
    raw_homes = [os.environ.get("HOME")]
    try:
        raw_homes.append(pwd.getpwuid(os.getuid()).pw_dir)
    except KeyError:
        pass
    homes = []
    for raw in raw_homes:
        if not raw:
            continue
        home = Path(raw).resolve()
        if home not in homes:
            homes.append(home)
    return tuple(homes)


def _runtime_mount(path: os.PathLike[str] | str, source: str) -> Path | None:
    root = Path(path).resolve(strict=True)
    if any(
        root == system or root.is_relative_to(system)
        for system in _SYSTEM_RUNTIME_ROOTS
    ):
        return None

    unsafe = (
        root in _BROAD_RUNTIME_ROOTS
        or root.parent in _HOME_CONTAINERS
        or any(part in _CREDENTIAL_DIRECTORY_NAMES for part in root.parts)
    )
    for home in _host_homes():
        unsafe = unsafe or root == home or home.is_relative_to(root)
        for parts in _CREDENTIAL_DIRECTORIES:
            credential = home.joinpath(*parts)
            unsafe = unsafe or any(
                (
                    root == credential,
                    root.is_relative_to(credential),
                    credential.is_relative_to(root),
                )
            )
    if unsafe:
        raise SandboxUnavailable(
            f"{source} would expose a broad or credential-bearing host path: {root}"
        )
    return root


def _prepare_command(
    command: Sequence[os.PathLike[str] | str], env: Mapping[str, str] | None
) -> tuple[list[str], list[Path]]:
    prepared = [os.fspath(part) for part in command]
    if "/" in prepared[0]:
        return prepared, []
    found = shutil.which(
        prepared[0], path=(env or {}).get("PATH", os.environ.get("PATH", ""))
    )
    if not found:
        raise SandboxUnavailable(f"subject runtime executable not found: {prepared[0]}")
    executable = Path(found).resolve(strict=True)
    prepared[0] = str(executable)
    if any(executable.is_relative_to(root) for root in _SYSTEM_RUNTIME_ROOTS):
        return prepared, []
    root = executable.parent.parent if executable.parent.name == "bin" else executable.parent
    mount = _runtime_mount(root, f"runtime for {command[0]!r}")
    return prepared, [mount] if mount is not None else []


def _sandbox_command(
    command: Sequence[os.PathLike[str] | str],
    *,
    cwd: os.PathLike[str] | str | None,
    readable: Iterable[os.PathLike[str] | str],
    writable: Iterable[os.PathLike[str] | str],
    env: Mapping[str, str] | None,
    seccomp_fd: int,
    timeout: float | None = None,
) -> list[str]:
    python_runtime = _runtime_mount(sys.prefix, "Python runtime")
    reads = _resolved(
        (REPOSITORY, *((python_runtime,) if python_runtime is not None else ()), *readable)
    )
    writes = _resolved(writable)
    location = Path(cwd).resolve(strict=True) if cwd is not None else Path("/tmp")
    if location != Path("/tmp") and not any(
        location == root or location.is_relative_to(root) for root in reads + writes
    ):
        reads.append(location)

    mounted = [Path(path) for path in _SYSTEM_PATHS if Path(path).exists()]
    mounted.extend(reads)
    mounted.extend(writes)
    args = [
        str(_trusted_bwrap()),
        "--die-with-parent",
        "--new-session",
        "--unshare-all",
        "--unshare-user",
        "--unshare-cgroup",
        "--disable-userns",
        "--cap-drop",
        "ALL",
        "--clearenv",
        "--proc",
        "/proc",
        "--dev",
        "/dev",
        "--tmpfs",
        "/tmp",
        "--chmod",
        "1777",
        "/tmp",
    ]
    for parent in _parents(mounted):
        args.extend(("--dir", str(parent)))
    for path in mounted[: len([p for p in _SYSTEM_PATHS if Path(p).exists()])]:
        args.extend(("--ro-bind", str(path), str(path)))
    for path in reads:
        args.extend(("--ro-bind", str(path), str(path)))
    metadata = REPOSITORY / ".git"
    if metadata.is_dir():
        args.extend(("--tmpfs", str(metadata)))
    elif metadata.exists():
        args.extend(("--ro-bind", "/dev/null", str(metadata)))
    for path in writes:
        args.extend(("--bind", str(path), str(path)))
    for key, value in _environment(env).items():
        args.extend(("--setenv", key, value))
    args.extend(
        (
            "--uid",
            "65534",
            "--gid",
            "65534",
            "--seccomp",
            str(seccomp_fd),
            "--chdir",
            str(location),
            "--",
            sys.executable,
            str(Path(__file__).resolve()),
            "--sandbox-child",
            str(int(timeout or 0)),
            json.dumps([os.fspath(part) for part in command]),
        )
    )
    return args


def run(
    command: Sequence[os.PathLike[str] | str],
    *,
    input=None,
    capture_output: bool = False,
    stdout=None,
    stderr=None,
    check: bool = False,
    text: bool = False,
    encoding: str | None = None,
    timeout: float | None = None,
    cwd: os.PathLike[str] | str | None = None,
    env: Mapping[str, str] | None = None,
    readable: Iterable[os.PathLike[str] | str] = (),
    writable: Iterable[os.PathLike[str] | str] = (),
) -> subprocess.CompletedProcess:
    """Run subject code with no host fallback and cgroup-like PID teardown."""
    if not command:
        raise ValueError("empty sandbox command")
    if timeout is None or timeout <= 0:
        raise ValueError("subject sandbox commands require a positive timeout")
    if capture_output:
        if stdout is not None or stderr is not None:
            raise ValueError("stdout and stderr may not be used with capture_output")
        stdout = stderr = subprocess.PIPE
    command, runtime_mounts = _prepare_command(command, env)
    seccomp_fd = _seccomp_filter()
    args = _sandbox_command(
        command,
        cwd=cwd,
        readable=(*readable, *runtime_mounts),
        writable=writable,
        env=env,
        seccomp_fd=seccomp_fd,
        timeout=timeout,
    )
    try:
        process = subprocess.Popen(
            args,
            stdin=subprocess.PIPE if input is not None else None,
            stdout=stdout,
            stderr=stderr,
            text=text,
            encoding=encoding,
            pass_fds=(seccomp_fd,),
            start_new_session=True,
        )
        try:
            out, err = process.communicate(input=input, timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            out, err = process.communicate()
            raise subprocess.TimeoutExpired(command, timeout, output=out, stderr=err)
    finally:
        os.close(seccomp_fd)
    completed = subprocess.CompletedProcess(command, process.returncode, out, err)
    if check and completed.returncode:
        raise subprocess.CalledProcessError(
            completed.returncode, command, output=out, stderr=err
        )
    return completed


def check_output(command, **kwargs):
    kwargs.update(stdout=subprocess.PIPE, check=True)
    return run(command, **kwargs).stdout


def _status() -> dict[str, str]:
    values = {}
    for line in Path("/proc/self/status").read_text().splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            values[key] = value.strip()
    return values


def active() -> bool:
    if os.environ.get(_MARKER) != "1" or os.geteuid() != 65534:
        return False
    try:
        status = _status()
        devices = Path("/proc/net/dev").read_text()
    except OSError:
        return False
    interfaces = {
        line.split(":", 1)[0].strip() for line in devices.splitlines() if ":" in line
    }
    return (
        status.get("NoNewPrivs") == "1"
        and status.get("Seccomp") == "2"
        and interfaces <= {"lo"}
        and os.environ.get("HOME") == "/tmp/home"
    )


def require_active() -> None:
    if not active():
        raise SandboxUnavailable(
            "subject code may only execute inside the mandatory repository sandbox"
        )


def isolate_current_process(
    *,
    readable: Iterable[os.PathLike[str] | str] = (),
    writable_files: Iterable[os.PathLike[str] | str] = (),
    xvfb: bool = False,
    argv: Sequence[os.PathLike[str] | str] | None = None,
) -> None:
    """Re-exec a GUI replay once, exposing only its declared output files."""
    if active():
        return
    outputs = []
    for raw in writable_files:
        path = Path(raw).resolve()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch(exist_ok=True)
        outputs.append(path)
    command = [
        sys.executable,
        str(Path(sys.argv[0]).resolve()),
        *[os.fspath(item) for item in (argv if argv is not None else sys.argv[1:])],
    ]
    if xvfb:
        xvfb_run = Path("/usr/bin/xvfb-run")
        if not xvfb_run.is_file():
            raise SandboxUnavailable("GUI subject replay requires /usr/bin/xvfb-run")
        command = [xvfb_run, "-a", *command]
    result = run(
        command,
        readable=readable,
        writable=outputs,
        timeout=7200,
    )
    raise SystemExit(result.returncode)


def _apply_limits(timeout: int) -> None:
    """Impose hard limits in the trusted launcher before exec, including on older bwrap."""
    limits = (
        (resource.RLIMIT_CORE, 0),
        (resource.RLIMIT_FSIZE, 256 * 1024 * 1024),
        (resource.RLIMIT_NOFILE, 256),
        (resource.RLIMIT_NPROC, 128),
        (resource.RLIMIT_AS, 2 * 1024 * 1024 * 1024),
    )
    if timeout is not None:
        limits += ((resource.RLIMIT_CPU, max(2, int(timeout) + 1)),)
    for limit, value in limits:
        soft, hard = resource.getrlimit(limit)
        cap = min([value] + [v for v in (soft, hard) if v != resource.RLIM_INFINITY])
        resource.setrlimit(limit, (cap, cap))


def _child(encoded: str, timeout: int) -> None:
    _apply_limits(timeout)
    Path("/tmp/home").mkdir(mode=0o700, exist_ok=True)
    require_active()
    command = json.loads(encoded)
    if not isinstance(command, list) or not command or not all(
        isinstance(part, str) for part in command
    ):
        raise SandboxUnavailable("invalid sandbox child command")
    os.execvpe(command[0], command, os.environ)


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--sandbox-child":
        _child(sys.argv[3], int(sys.argv[2]))
    raise SystemExit("subject_sandbox.py is an internal launcher")
