"""Tests of tools/install_check_tools.sh, which CI runs to install pre-commit and gitleaks (change pre-commit,
the principal's answer Q2: the release binary, its checksum checked). The downloads are stood in for: curl is a
stub that writes a file of its own. The real downloads were tried by hand (openspec/changes/pre-commit/tasks.md).
"""

import os
import shutil
import subprocess
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(REPO, "tools", "install_check_tools.sh")
STUB_CURL = """#!/bin/sh
while [ "$#" -gt 0 ]; do
    if [ "$1" = -o ]; then printf 'not the archive' > "$2"; fi
    shift
done
"""


class InstallCheckTools(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="test-install-check-tools-")
        self.addCleanup(shutil.rmtree, self.tmp)
        self.bin = os.path.join(self.tmp, "stubs")
        os.makedirs(self.bin)
        with open(os.path.join(self.bin, "curl"), "w") as f:
            f.write(STUB_CURL)
        os.chmod(os.path.join(self.bin, "curl"), 0o755)

    def run_script(self, *args):
        env = {"PATH": f"{self.bin}:/usr/bin:/bin", "HOME": self.tmp}
        return subprocess.run(
            ["/bin/sh", SCRIPT, *args], env=env, capture_output=True, text=True, check=False, timeout=60
        )

    def test_an_archive_with_another_checksum_is_not_unpacked(self):
        target = os.path.join(self.tmp, "tools")
        p = self.run_script(target)
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertIn(
            "gitleaks_8.30.1_linux_x64.tar.gz does not match the SHA256 of enrolment/installs; nothing "
            "was unpacked",
            p.stderr,
        )
        self.assertEqual(os.listdir(os.path.join(target, "bin")), [])

    def test_the_folder_must_be_an_absolute_path(self):
        for args in ((), ("tools",), ("/a", "/b")):
            with self.subTest(args=args):
                p = self.run_script(*args)
                self.assertEqual(p.returncode, 2, p.stderr)
                self.assertIn("Usage: tools/install_check_tools.sh DIR", p.stderr)


if __name__ == "__main__":
    unittest.main()
