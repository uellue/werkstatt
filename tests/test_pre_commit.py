"""Tests of the checks pre-commit runs (.pre-commit-config.yaml, .githooks/pre-commit) in scratch git
repositories, and of check.sh's first part.

Scenarios cited: those of openspec/changes/pre-commit/specs/repository-check/spec.md. The secrets are made at
run time, so that this file passes the check itself. pre-commit and gitleaks must be installed, as for
check.sh, which runs pre-commit before the tests (and so fills pre-commit's cache of hook repositories in
~/.cache/pre-commit). Run alone on a machine whose cache is empty, the first commit here downloads them.
"""

import os
import random
import shutil
import string
import subprocess
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# What a scratch repository needs of this one for the hooks to run as here
COPIED = (
    ".pre-commit-config.yaml",
    ".gitleaks.toml",
    "ruff.toml",
    "tools/check_compile.py",
    ".githooks/pre-commit",
)
ENV = {
    **os.environ,
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "t@example.org",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@example.org",
}
for _name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
    ENV.pop(_name, None)


def github_token():
    """A classic GitHub token at its real length, random enough for gitleaks's entropy limit."""
    chars, pick = string.ascii_letters + string.digits, random.Random(87)
    return "gh" + "p_" + "".join(pick.choice(chars) for _ in range(36))


class Hooks(unittest.TestCase):
    """A scratch repository with this repository's hook configuration, its hooks switched on."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="test-pre-commit-")
        self.addCleanup(shutil.rmtree, self.tmp)
        self.work = os.path.join(self.tmp, "work")
        self.git("init", "-q", "-b", "main", self.work, cwd=self.tmp)
        for name in COPIED:
            os.makedirs(os.path.join(self.work, os.path.dirname(name)), exist_ok=True)
            shutil.copy2(os.path.join(REPO, name), os.path.join(self.work, name))
        self.git("config", "core.hooksPath", ".githooks")
        self.write("README.md", "start\n")
        self.assertEqual(self.commit().returncode, 0, self.out)

    def git(self, *args, cwd=None):
        return subprocess.run(
            ["git", *args], cwd=cwd or self.work, env=ENV, check=True, capture_output=True, text=True
        ).stdout.strip()

    def write(self, name, text):
        path = os.path.join(self.work, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)

    def commit(self, *extra):
        self.git("add", "-A")
        p = subprocess.run(
            ["git", "commit", "-q", "-m", "A change", *extra],
            cwd=self.work,
            env=ENV,
            capture_output=True,
            text=True,
            check=False,
            timeout=300,
        )
        self.out = p.stdout + p.stderr
        return p

    def test_a_staged_token_is_refused(self):
        token = github_token()
        self.write("notes.md", f"one\nuse {token}\n")
        p = self.commit()
        self.assertNotEqual(p.returncode, 0, self.out)
        self.assertIn("gitleaks", self.out)
        self.assertIn("notes.md", self.out)
        self.assertIn("github-pat", self.out)
        self.assertNotIn(token, self.out)
        self.assertEqual(self.git("rev-list", "--count", "HEAD"), "1")

    def test_a_syntax_error_in_a_script_without_py_is_refused(self):
        self.write("bin/tool", "#!/usr/bin/env python3\nprint((\n")
        p = self.commit()
        self.assertNotEqual(p.returncode, 0, self.out)
        self.assertIn("bin/tool:2", self.out)

    def test_a_clean_change_is_committed(self):
        self.write("bin/tool", "#!/usr/bin/env python3\nprint(1)\n")
        self.write("run.sh", '#!/bin/sh\necho "$1"\n')
        p = self.commit()
        self.assertEqual(p.returncode, 0, self.out)

    def test_a_token_in_an_earlier_commit_fails_the_run_on_all_files(self):
        # ./check.sh runs pre-commit run --all-files: a token committed past the hook, and removed again, is in
        # what a push of the branch would publish
        token = github_token()
        self.write("notes.md", f"{token}\n")
        self.assertEqual(self.commit("--no-verify").returncode, 0, self.out)
        self.write("notes.md", "gone\n")
        self.assertEqual(self.commit("--no-verify").returncode, 0, self.out)
        p = subprocess.run(
            ["pre-commit", "run", "--all-files", "gitleaks"],
            cwd=self.work,
            env=ENV,
            capture_output=True,
            text=True,
            check=False,
            timeout=300,
        )
        self.assertNotEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("notes.md", p.stdout)
        self.assertNotIn(token, p.stdout + p.stderr)


class CheckSh(unittest.TestCase):
    """check.sh without the programs it needs: it fails before any part runs and says what to install."""

    def run_with(self, *programs):
        with tempfile.TemporaryDirectory() as bin_dir:
            for name in ("dirname", "git", "python3", *programs):
                os.symlink(shutil.which(name), os.path.join(bin_dir, name))
            return subprocess.run(
                ["/bin/sh", os.path.join(REPO, "check.sh"), "--fast"],
                capture_output=True,
                text=True,
                env={"PATH": bin_dir, "HOME": os.environ.get("HOME", "/")},
                check=False,
            )

    def test_without_pre_commit(self):
        p = self.run_with("gitleaks", "shellcheck")
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertIn("pre-commit is not installed", p.stderr)
        self.assertIn("pipx install pre-commit", p.stderr)
        self.assertEqual(p.stdout, "")

    def test_without_gitleaks(self):
        p = self.run_with("pre-commit", "shellcheck")
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertIn("gitleaks is not installed", p.stderr)
        self.assertIn("enrolment/installs", p.stderr)
        self.assertEqual(p.stdout, "")


if __name__ == "__main__":
    unittest.main()
