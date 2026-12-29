"""Source-level contract tests for the mandatory subject launcher."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import dependency_sandbox
import subject_sandbox as sandbox


class SandboxCommandTests(unittest.TestCase):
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
        self.assertIn("--rlimit", command)
        self.assertNotIn("AWS_SECRET_ACCESS_KEY", joined)

    def test_uncontained_call_fails_closed(self):
        with patch.dict("os.environ", {}, clear=True):
            with self.assertRaises(sandbox.SandboxUnavailable):
                sandbox.require_active()

    def test_timeout_is_mandatory(self):
        with self.assertRaisesRegex(ValueError, "positive timeout"):
            sandbox.run(["true"])


class DependencySandboxTests(unittest.TestCase):
    def test_install_is_wheel_only_and_offline(self):
        download, install = dependency_sandbox.pip_commands(
            "/usr/bin/python3",
            "/tmp/work/env/bin/python",
            Path("/tmp/wheels"),
            [Path("/repo/requirements.txt")],
            [],
            no_deps=True,
            target=None,
        )
        self.assertIn("download", download)
        self.assertIn("--only-binary=:all:", download)
        self.assertIn("--no-deps", download)
        self.assertIn("install", install)
        self.assertIn("--no-index", install)
        self.assertIn("--find-links", install)
        self.assertIn("--only-binary=:all:", install)
        self.assertIn("--no-deps", install)

    def test_repository_cannot_be_writable(self):
        with self.assertRaisesRegex(ValueError, "outside the repository"):
            dependency_sandbox._outside_repository(sandbox.REPOSITORY)


if __name__ == "__main__":
    unittest.main()
