"""Tests of tools/check_compile.py on a synthetic git repository.

Scenario cited: "A syntax error in a script without .py" of
openspec/changes/fast-check/specs/repository-check/spec.md.
"""

import os
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(REPO, "tools", "check_compile.py")


class CheckCompile(unittest.TestCase):
    def run_on(self, files):
        with tempfile.TemporaryDirectory() as root:
            for name, source in files.items():
                os.makedirs(os.path.dirname(os.path.join(root, name)), exist_ok=True)
                with open(os.path.join(root, name), "w") as f:
                    f.write(source)
            subprocess.run(["git", "init", "-q", root], check=True)
            subprocess.run(["git", "-C", root, "add", "."], check=True)
            return subprocess.run(
                [sys.executable, "-I", SCRIPT, "--root", root], capture_output=True, text=True, check=False
            )

    def test_a_syntax_error_in_a_script_without_py(self):
        p = self.run_on(
            {
                "bin/tool": "#!/usr/bin/env python3\nprint((\n",
                "bin/run": "#!/bin/sh\necho (\n",
                "lib/good.py": "x = 1\n",
            }
        )
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertIn("bin/tool:2", p.stderr)
        self.assertNotIn("bin/run", p.stderr)
        self.assertIn("2 Python files, 1 with errors", p.stdout)

    def test_syntax_newer_than_python_3_9(self):
        # Change distros: Python 3.9 is the minimum (Rocky 9); match came with 3.10
        p = self.run_on({"bin/tool": "#!/usr/bin/env python3\nmatch 1:\n    case 1:\n        pass\n"})
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertIn("bin/tool:", p.stderr)  # the line differs between Python releases
        self.assertIn("1 Python files, 1 with errors", p.stdout)

    def test_a_tree_without_errors(self):
        p = self.run_on({"bin/tool": "#!/usr/bin/python3\nprint(1)\n", "lib/good.py": "x = 1\n"})
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("2 Python files, 0 with errors", p.stdout)


if __name__ == "__main__":
    unittest.main()
