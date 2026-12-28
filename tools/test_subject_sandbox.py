"""Source-level contract tests for the mandatory subject launcher."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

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


if __name__ == "__main__":
    unittest.main()
