"""Source-level contract tests for the mandatory subject launcher."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import subject_sandbox as sandbox


class SandboxCommandTests(unittest.TestCase):
    @staticmethod
    def executable(path):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("#!/bin/sh\n")
        path.chmod(0o755)
        return path

    def test_command_enforces_kernel_boundaries(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(
            sandbox, "_trusted_bwrap", return_value=Path("/usr/bin/bwrap")
        ):
            root = Path(folder)
            command = sandbox._sandbox_command(
                ["python3", "worker.py"],
                cwd=root,
                readable=(),
                writable=(root,),
                env={"AWS_SECRET_ACCESS_KEY": "secret", "TZ": "UTC"},
                seccomp_fd=9,
                timeout=10,
            )
        joined = " ".join(command)
        self.assertIn("--unshare-all", command)
        self.assertIn("--unshare-user", command)
        self.assertIn("--unshare-cgroup", command)
        self.assertIn("--disable-userns", command)
        self.assertIn("--seccomp 9", joined)
        self.assertIn("--cap-drop ALL", joined)
        self.assertIn("--clearenv", command)
        self.assertIn("--sandbox-child 10", joined)
        self.assertNotIn("AWS_SECRET_ACCESS_KEY", joined)

    def test_limits_apply_before_execution(self):
        import resource
        with patch.object(resource, "getrlimit", return_value=(-1, -1)), patch.object(resource, "setrlimit") as set_limit:
            sandbox._apply_limits(10)
        for key, cap in [(resource.RLIMIT_CPU, 11), (resource.RLIMIT_CORE, 0), (resource.RLIMIT_AS, 2**31),
                         (resource.RLIMIT_FSIZE, 2**28), (resource.RLIMIT_NOFILE, 256), (resource.RLIMIT_NPROC, 128)]:
            set_limit.assert_any_call(key, (cap, cap))

    def test_uncontained_call_fails_closed(self):
        with patch.dict("os.environ", {}, clear=True):
            with self.assertRaises(sandbox.SandboxUnavailable):
                sandbox.require_active()

    def test_timeout_is_mandatory(self):
        with self.assertRaisesRegex(ValueError, "positive timeout"):
            sandbox.run(["true"])

    def test_home_bin_runtime_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder) / "researcher"
            self.executable(home / "bin" / "java")
            with patch.object(sandbox, "_host_homes", return_value=(home,)):
                with self.assertRaisesRegex(
                    sandbox.SandboxUnavailable, "broad or credential-bearing"
                ):
                    sandbox._prepare_command(["java"], {"PATH": str(home / "bin")})

    def test_credential_runtime_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder) / "researcher"
            self.executable(home / ".ssh" / "bin" / "java")
            with patch.object(sandbox, "_host_homes", return_value=(home,)):
                with self.assertRaisesRegex(
                    sandbox.SandboxUnavailable, "broad or credential-bearing"
                ):
                    sandbox._prepare_command(
                        ["java"], {"PATH": str(home / ".ssh" / "bin")}
                    )

    def test_narrow_sdk_runtime_is_mounted(self):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder) / "researcher"
            runtime = home / ".sdkman" / "candidates" / "java" / "21.0.4"
            executable = self.executable(runtime / "bin" / "java")
            with patch.object(sandbox, "_host_homes", return_value=(home,)):
                command, mounts = sandbox._prepare_command(
                    ["java", "-version"], {"PATH": str(runtime / "bin")}
                )
            self.assertEqual(command[0], str(executable.resolve()))
            self.assertEqual(mounts, [runtime.resolve()])

    def test_home_python_prefix_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder) / "researcher"
            home.mkdir()
            with patch.object(sandbox, "_host_homes", return_value=(home,)), patch.object(
                sandbox.sys, "prefix", str(home)
            ):
                with self.assertRaisesRegex(
                    sandbox.SandboxUnavailable, "broad or credential-bearing"
                ):
                    sandbox._sandbox_command(
                        ["python3", "worker.py"],
                        cwd=None,
                        readable=(),
                        writable=(),
                        env=None,
                        seccomp_fd=9,
                        timeout=10,
                    )

    def test_narrow_python_prefix_is_mounted(self):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder) / "researcher"
            runtime = home / ".venvs" / "replay"
            runtime.mkdir(parents=True)
            with patch.object(sandbox, "_host_homes", return_value=(home,)), patch.object(
                sandbox.sys, "prefix", str(runtime)
            ), patch.object(
                sandbox, "_trusted_bwrap", return_value=Path("/usr/bin/bwrap")
            ):
                command = sandbox._sandbox_command(
                    ["python3", "worker.py"],
                    cwd=None,
                    readable=(),
                    writable=(),
                    env=None,
                    seccomp_fd=9,
                    timeout=10,
                )
            resolved = str(runtime.resolve())
            self.assertIn(f"--ro-bind {resolved} {resolved}", " ".join(command))


if __name__ == "__main__":
    unittest.main()
