"""Tests of the clean-up of tests/vm/enrolment-whole.sh, the test of the whole (the review of the
build, finding 5), with a stand-in devvm that records its calls; no VM, no network.
"""

import os
import shutil
import subprocess
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(REPO, "tests", "vm", "enrolment-whole.sh")

STUB_DEVVM = """#!/bin/sh
here=$(dirname "$0")
echo "$*" >> "$here/calls"
case "$*" in
    *" status") if [ -f "$here/exists" ]; then echo "p6-whole running"; exit 0; fi
                if [ -f "$here/ls-lists-all" ]; then echo "No VM p6-whole (see: devvm ls)"; exit 1; fi
                echo "No VM p6-whole (see: devvm ls -a)"; exit 1 ;;
    *" create "*) exit "$(cat "$here/create-status" 2>/dev/null || echo 0)" ;;
esac
exit 0
"""


class Whole(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="test-whole-")
        self.addCleanup(shutil.rmtree, self.tmp)
        self.stub = os.path.join(self.tmp, "devvm")
        with open(self.stub, "w") as f:
            f.write(STUB_DEVVM)
        os.chmod(self.stub, 0o755)
        home = os.path.join(self.tmp, "home")
        os.makedirs(os.path.join(home, ".config", "devvm"))
        with open(os.path.join(home, ".config", "devvm", "site.env"), "w") as f:
            f.write("DEVVM_POOL_DIR=/nowhere\n")
        self.token = os.path.join(self.tmp, "token")
        with open(self.token, "w") as f:
            f.write("not a token\n")
        os.chmod(self.token, 0o600)
        self.env = {
            "PATH": "/usr/bin:/bin",
            "HOME": home,
            "TMPDIR": self.tmp,
            "DEVVM": self.stub,
            "VM_LOCK": os.path.join(self.tmp, "vm.lock"),
        }

    def run_script(self):
        proc = subprocess.run(
            ["bash", SCRIPT, "1" * 40, self.token],
            env=self.env,
            capture_output=True,
            timeout=60,
            stdin=subprocess.DEVNULL,
        )
        with open(os.path.join(self.tmp, "calls")) as f:
            calls = f.read()
        return proc.returncode, calls

    def test_a_machine_of_that_name_that_exists_is_left_alone(self):
        open(os.path.join(self.tmp, "exists"), "w").close()
        status, calls = self.run_script()
        self.assertNotEqual(status, 0)
        self.assertNotIn("create", calls)
        self.assertNotIn("destroy", calls)

    def test_a_failed_create_stops_the_run_and_destroys_nothing(self):
        with open(os.path.join(self.tmp, "create-status"), "w") as f:
            f.write("1\n")
        status, calls = self.run_script()
        self.assertNotEqual(status, 0)
        self.assertIn("create", calls)
        self.assertNotIn("setup-dev", calls)
        self.assertNotIn("ssh", calls)
        self.assertNotIn("destroy", calls)

    def test_a_devvm_whose_ls_lists_every_machine_is_understood(self):
        # devvm's "No VM" names "devvm ls" since its ls lists every machine (uellue-bot/werkstatt#114)
        open(os.path.join(self.tmp, "ls-lists-all"), "w").close()
        with open(os.path.join(self.tmp, "create-status"), "w") as f:
            f.write("1\n")
        status, calls = self.run_script()
        self.assertNotEqual(status, 0)
        self.assertIn("create", calls)


if __name__ == "__main__":
    unittest.main()
