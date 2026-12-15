"""Tests of tools/run_tests.py and of how check.sh reads its result, on synthetic folders of tests.

Each kind of failure below must fail the check. Scenarios cited are those of
openspec/changes/fast-check/specs/repository-check/spec.md.
"""

import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNNER = os.path.join(REPO, "tools", "run_tests.py")

GOOD = """import unittest

class Good(unittest.TestCase):
    def test_one(self):
        self.assertTrue(True)

    def test_two(self):
        self.assertEqual(2, 1 + 1)

    @unittest.skip("not here")
    def test_skipped(self):
        pass
"""

# A runner for a copy of check.sh: it writes the end marker and ends
PASSES = "import os, sys\nos.write(int(sys.argv[sys.argv.index('--done-fd') + 1]), b'passed\\n')\n"


class Run:
    def __init__(self, status, out, marker, seconds):
        self.status, self.out, self.marker, self.seconds = status, out, marker, seconds

    @property
    def passed(self):
        """What check.sh accepts: status 0 and the end marker."""
        return self.status == 0 and self.marker == "passed\n"


def run_on(modules, *args, good=True):
    """Runs the runner on a temporary folder that holds modules ({path: source}) and, if good, test_good.py.

    The marker is what the runner wrote to the done descriptor, followed by "(held open)" when a process
    left behind still holds the descriptor, as it would make check.sh wait. The runner runs in a session
    of its own, and the session's processes are killed at the end, so that none outlives the test."""
    with tempfile.TemporaryDirectory() as start, tempfile.TemporaryFile("w+") as out:
        for name, source in (({"test_good.py": GOOD} if good else {}) | modules).items():
            path = os.path.join(start, name)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as f:
                f.write(source)
        read, write = os.pipe()
        began = time.monotonic()
        try:
            # Output to a file, not a pipe: a worker left behind would keep a pipe open
            p = subprocess.Popen(
                [sys.executable, "-I", RUNNER, "--start", start, "-j", "2", "--done-fd", str(write), *args],
                pass_fds=(write,),
                stdout=out,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
        finally:
            os.close(write)
        try:
            status = p.wait(timeout=90)
            seconds = time.monotonic() - began
            os.set_blocking(read, False)
            marker = b""
            try:
                while chunk := os.read(read, 100):
                    marker += chunk
            except BlockingIOError:  # no end of file: a process the runner left behind holds the descriptor
                marker += b"(held open)"
        finally:
            os.close(read)
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            p.wait()
        out.seek(0)
        return Run(status, out.read(), marker.decode(), seconds)


class Failures(unittest.TestCase):
    """Scenario "Every kind of failure fails the check"."""

    def assert_fails(self, run):
        self.assertFalse(run.passed, run.out)
        self.assertNotEqual(run.status, 0, run.out)
        self.assertEqual(run.marker, "", run.out)

    def test_a_failing_assert(self):
        run = run_on(
            {
                "test_bad.py": "import unittest\nclass T(unittest.TestCase):\n"
                "    def test_a(self):\n        self.assertEqual(1, 2)\n"
            }
        )
        self.assert_fails(run)
        self.assertIn("FAIL: test_bad.T.test_a", run.out)

    def test_an_error_in_setupclass(self):
        run = run_on(
            {
                "test_bad.py": "import unittest\nclass T(unittest.TestCase):\n"
                "    @classmethod\n    def setUpClass(cls):\n        raise RuntimeError('egg')\n"
                "    def test_a(self):\n        pass\n"
            }
        )
        self.assert_fails(run)
        self.assertIn("setUpClass (test_bad.T)", run.out)

    def test_an_error_in_setupmodule(self):
        run = run_on(
            {
                "test_bad.py": "import unittest\ndef setUpModule():\n    raise RuntimeError('egg')\n"
                "class T(unittest.TestCase):\n    def test_a(self):\n        pass\n"
            }
        )
        self.assert_fails(run)
        self.assertIn("setUpModule (test_bad)", run.out)

    def test_a_module_that_does_not_import(self):
        run = run_on({"test_bad.py": "import no_such_module_egg\n"})
        self.assert_fails(run)
        self.assertIn("no_such_module_egg", run.out)

    def test_an_error_in_load_tests(self):
        run = run_on(
            {"test_bad.py": "def load_tests(loader, tests, pattern):\n    raise RuntimeError('egg')\n"}
        )
        self.assert_fails(run)
        self.assertIn("RuntimeError: egg", run.out)

    def test_an_unexpected_success(self):
        run = run_on(
            {
                "test_bad.py": "import unittest\nclass T(unittest.TestCase):\n"
                "    @unittest.expectedFailure\n    def test_a(self):\n        pass\n"
            }
        )
        self.assert_fails(run)
        self.assertIn("UNEXPECTED SUCCESS: test_bad.T.test_a", run.out)

    def test_no_tests(self):
        # Scenario "No tests found": a sub-folder that is not a package is not searched
        run = run_on({"sub/test_hidden.py": GOOD}, good=False)
        self.assert_fails(run)
        self.assertEqual(run.status, 1, run.out)
        self.assertIn("no tests found", run.out)

    def test_a_test_that_ends_its_worker(self):
        # Scenario "A worker process dies"
        run = run_on(
            {
                "test_bad.py": "import os, unittest\nclass T(unittest.TestCase):\n"
                "    def test_a(self):\n        os._exit(0)\n"
            }
        )
        self.assert_fails(run)
        self.assertIn("FAILED (a worker process died)", run.out)
        unfinished = run.out[run.out.index("not finished") :]
        self.assertIn("test_bad.T.test_a", unfinished)

    def test_a_module_that_ends_the_runner_at_import(self):
        # Scenario "A module ends the runner while it is found": the status is 0, as the module chose,
        # and only the missing end marker tells; check.sh requires it (CheckScript below)
        run = run_on({"test_bad.py": "import os\nos._exit(0)\n"})
        self.assertFalse(run.passed, run.out)
        self.assertEqual(run.marker, "", run.out)

    def test_a_test_that_hangs(self):
        # Scenario "A test that hangs"
        run = run_on(
            {
                "test_bad.py": "import time, unittest\nclass T(unittest.TestCase):\n"
                "    def test_a(self):\n        time.sleep(600)\n"
            },
            "-t",
            "10",
        )
        self.assert_fails(run)
        self.assertLess(run.seconds, 40, run.out)
        self.assertIn("deadline of 10 s", run.out)
        unfinished = run.out[run.out.index("not finished") :]
        self.assertIn("test_bad.T.test_a", unfinished)
        self.assertNotIn("test_good.Good.test_one", unfinished)

    def test_failures_before_the_deadline_are_shown(self):
        # Scenario "A test that hangs": what failed before is not lost
        run = run_on(
            {
                "test_bad.py": "import time, unittest\nclass T(unittest.TestCase):\n"
                "    def test_a(self):\n        self.assertEqual(1, 2)\n"
                "    def test_b(self):\n        time.sleep(600)\n"
            },
            "-t",
            "10",
        )
        self.assert_fails(run)
        self.assertIn("FAIL: test_bad.T.test_a", run.out)
        self.assertLess(run.out.index("FAIL: test_bad.T.test_a"), run.out.index("not finished"), run.out)

    def test_failures_before_a_worker_died_are_shown(self):
        # Scenario "A test ends its worker": what failed before is not lost
        run = run_on(
            {
                "test_bad.py": "import os, time, unittest\nclass T(unittest.TestCase):\n"
                "    def test_a(self):\n        self.assertEqual(1, 2)\n"
                "    def test_b(self):\n        time.sleep(2)\n        os._exit(0)\n"
            }
        )
        self.assert_fails(run)
        self.assertIn("FAIL: test_bad.T.test_a", run.out)
        self.assertLess(run.out.index("FAIL: test_bad.T.test_a"), run.out.index("not finished"), run.out)

    def test_a_module_that_hangs_while_it_is_imported(self):
        # Scenario "A test that hangs": the deadline covers finding the tests
        run = run_on({"test_bad.py": "import time\ntime.sleep(600)\n"}, "-t", "10")
        self.assert_fails(run)
        self.assertLess(run.seconds, 40, run.out)
        self.assertIn("deadline of 10 s passed", run.out)
        self.assertIn("test_bad", run.out)

    def test_two_modules_that_hang_while_they_are_imported(self):
        # Scenario "The deadline cannot be caught": discovery takes the first stop for a module that
        # does not import and goes on to the next
        run = run_on(
            {
                "test_hang1.py": "import time\ntime.sleep(600)\n",
                "test_hang2.py": "import time\ntime.sleep(600)\n",
            },
            "-t",
            "10",
        )
        self.assert_fails(run)
        self.assertLess(run.seconds, 40, run.out)
        self.assertIn("deadline of 10 s passed", run.out)
        self.assertIn("test_hang2.py", run.out)

    def test_a_module_that_catches_the_deadline(self):
        # Scenario "The deadline cannot be caught"
        run = run_on(
            {
                "test_bad.py": "import time\nwhile True:\n    try:\n        time.sleep(600)\n"
                "    except Exception:\n        pass\n"
            },
            "-t",
            "10",
        )
        self.assert_fails(run)
        self.assertLess(run.seconds, 40, run.out)
        self.assertIn("deadline of 10 s passed", run.out)
        self.assertIn("test_bad.py", run.out)


class Passing(unittest.TestCase):
    def test_a_passing_folder(self):
        # Scenario "Passing tests give the end marker"
        run = run_on({})
        self.assertTrue(run.passed, run.out)
        self.assertIn("Ran 3 tests", run.out)
        self.assertIn("OK (skipped=1)", run.out)

    def test_a_test_whose_forked_child_returns(self):
        # Scenario "A forked child in a test": the child must not take work from the runner as a worker
        run = run_on(
            {
                "test_fork.py": "import os, unittest\nclass T(unittest.TestCase):\n"
                "    def test_a(self):\n        pid = os.fork()\n"
                "        if pid:\n            os.waitpid(pid, 0)\n"
            },
            "-t",
            "30",
        )
        self.assertTrue(run.passed, run.out)
        self.assertLess(run.seconds, 25, run.out)
        self.assertIn("Ran 4 tests", run.out)

    def test_processes_that_outlive_the_run(self):
        # Scenario "Processes that outlive the run": a test's forked child, and a program a module
        # starts while it is imported, do not hold the done descriptor; the workers do not take
        # the runner's deadline
        run = run_on(
            {
                "test_fork.py": "import os, signal, time, unittest\nclass T(unittest.TestCase):\n"
                "    def test_a(self):\n        if os.fork() == 0:\n"
                "            time.sleep(20)\n            os._exit(0)\n"
                "    def test_b(self):\n"
                "        self.assertIs(signal.getsignal(signal.SIGALRM), signal.SIG_DFL)\n",
                "test_start.py": "import os\nos.system('sleep 20 &')\n",
            },
            "-t",
            "60",
        )
        self.assertTrue(run.passed, run.out)
        self.assertEqual(run.marker, "passed\n", run.out)
        self.assertLess(run.seconds, 15, run.out)
        self.assertIn("Ran 5 tests", run.out)

    def test_leave_out(self):
        run = run_on(
            {
                "test_bad.py": "import unittest\nclass T(unittest.TestCase):\n"
                "    def test_a(self):\n        self.fail()\n"
            },
            "--leave-out",
            "test_bad",
        )
        self.assertTrue(run.passed, run.out)


class Arguments(unittest.TestCase):
    """Scenario "Arguments are checked"."""

    def test_wrong_arguments(self):
        for args in (
            ["-j", "0"],
            ["-t", "0"],
            ["-t", "x"],
            ["--start", "/nonexistent-egg"],
            ["--done-fd", "99"],
            ["--egg"],
        ):
            run = run_on({}, *args)
            self.assertEqual(run.status, 2, f"{args}: {run.out}")
            self.assertEqual(run.marker, "", args)
            self.assertIn("usage:", run.out, args)

    def test_a_module_left_out_that_does_not_exist(self):
        run = run_on({}, "--leave-out", "test_egg")
        self.assertEqual(run.status, 1, run.out)
        self.assertIn("no test module test_egg", run.out)


class CheckScript(unittest.TestCase):
    """check.sh: its arguments, and that it requires the runner's end marker."""

    def test_more_than_one_argument(self):
        # Scenario "Arguments are checked"; on the copy whose parts pass, so that without the check of
        # the arguments it ends with status 0
        p = self.check_with_runner(PASSES, "--fast", "--egg")
        self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
        self.assertIn("Usage: ./check.sh [--fast]", p.stderr)
        self.assertEqual(p.stdout, "")

    def check_with_runner(self, runner, *args, env=None, private_data=""):
        """Runs a copy of check.sh whose other parts pass (unless private_data, a script, fails) and whose tests
        part is runner (a script). Its pre-commit part runs no hook."""
        with tempfile.TemporaryDirectory() as root:
            shutil.copy(os.path.join(REPO, "check.sh"), root)
            with open(os.path.join(root, ".pre-commit-config.yaml"), "w") as f:
                f.write("repos: []\n")
            os.mkdir(os.path.join(root, "tools"))
            for name, source in (
                ("check_private_data.py", private_data),
                ("check_text.py", ""),
                ("run_tests.py", runner),
            ):
                with open(os.path.join(root, "tools", name), "w") as f:
                    f.write(source)
            subprocess.run(["git", "init", "-q", root], check=True)
            return subprocess.run(
                [os.path.join(root, "check.sh"), *args],
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
                env=env,
            )

    def test_the_tests_end_without_the_marker(self):
        # Scenario "A module ends the runner while it is found"
        p = self.check_with_runner("import os\nos._exit(0)\n")
        self.assertNotEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("check.sh: FAILED in the tests", p.stderr)
        self.assertNotIn("passed", p.stdout)

    def test_the_tests_end_with_the_marker(self):
        p = self.check_with_runner(PASSES)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("check.sh: all parts passed", p.stdout)

    def test_private_data_fails_the_check(self):
        p = self.check_with_runner(PASSES, private_data="raise SystemExit(1)\n")
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertIn("check.sh: FAILED in the private-data check", p.stderr)
        self.assertNotIn("check.sh: tests", p.stdout)

    def test_the_tests_do_not_get_the_git_dir_of_a_hook(self):
        # git hands a hook in a linked worktree GIT_DIR; tests that inherit it change that repository instead of
        # their scratch ones. check.sh run from a hook must clear it.
        runner = "import os, sys\nif 'GIT_DIR' in os.environ:\n    sys.exit('GIT_DIR inherited')\n" + PASSES
        with tempfile.TemporaryDirectory() as other:
            subprocess.run(["git", "init", "-q", other], check=True)
            p = self.check_with_runner(runner, env={**os.environ, "GIT_DIR": os.path.join(other, ".git")})
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)


if __name__ == "__main__":
    unittest.main()
