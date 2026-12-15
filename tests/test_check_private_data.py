"""Tests of tools/check_private_data.py and .githooks/pre-push in scratch git repositories.

Scenarios cited: "Private data refused before a push" and "The check before a push" of
openspec/changes/fast-check/specs/repository-check/spec.md, and "Secrets are gitleaks's" of
openspec/changes/pre-commit/specs/repository-check/spec.md. The examples are put together at run time, so that
this file passes the check itself.
"""

import os
import random
import shutil
import stat
import string
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(REPO, "tools", "check_private_data.py")
HOOK = os.path.join(REPO, ".githooks", "pre-push")

GITHUB_TOKEN = "github" + "_pat_" + "A1" * 11 + "_" + "b2" * 29 + "c"
CLASSIC_TOKEN = "gh" + "p_" + "Z9" * 18
ANTHROPIC_KEY = "sk-" + "ant-api03-" + "x7" * 45
PRIVATE_IP = "192." + "168.1.20"
KEY_HEADER = "-----BEGIN " + "OPENSSH PRIVATE KEY-----"
ZERO = "0" * 40
# gitleaks counts a token only above an entropy limit, which the fakes above stay under
_chars, _pick = string.ascii_letters + string.digits, random.Random(86)
RANDOM_TOKEN = "gh" + "p_" + "".join(_pick.choice(_chars) for _ in range(36))
ENV = {
    **os.environ,
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "t@example.org",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@example.org",
}


class Scratch(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.work = os.path.join(self.tmp, "work")
        self.git("init", "-q", "-b", "main", self.work, cwd=self.tmp)

    def git(self, *args, cwd=None):
        return subprocess.run(
            ["git", *args], cwd=cwd or self.work, env=ENV, check=True, capture_output=True, text=True
        ).stdout.strip()

    def commit(self, name, text, message="Add a file"):
        path = os.path.join(self.work, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)
        return self.git("rev-parse", "HEAD")

    def check(self, *args, stdin=""):
        return subprocess.run(
            [sys.executable, "-I", SCRIPT, *args],
            cwd=self.work,
            env=ENV,
            input=stdin,
            capture_output=True,
            text=True,
            check=False,
        )

    def push_check(self, local, remote=ZERO, ref="refs/heads/main", remote_name="origin"):
        return self.check("--push", remote_name, stdin=f"{ref} {local} {ref} {remote}\n")

    def deny(self, *lines):
        with open(os.path.join(self.work, ".git", "info", "denylist"), "w") as f:
            f.write("\n".join(lines) + "\n")


class TrackedFiles(Scratch):
    def test_each_kind_is_named_with_its_place_and_without_its_value(self):
        self.commit("notes.md", f"one\nhost {PRIVATE_IP}\nby frobnitz\n")
        self.deny("frob" + "nitz")
        p = self.check()
        self.assertEqual(p.returncode, 1, p.stderr)
        for finding in ("notes.md:2: private IPv4 address", "notes.md:3: denylist line 1"):
            self.assertIn(finding, p.stderr)
        self.assertNotIn(PRIVATE_IP, p.stderr + p.stdout)
        self.assertIn("git push --no-verify", p.stderr)

    def test_secrets_with_a_known_shape_are_left_to_gitleaks(self):
        # check.sh and the commit hook run gitleaks on them (.pre-commit-config.yaml)
        jwt = ".".join(["eyJ" + "hbGciOiJIUzI1NiJ9", "eyJ" + "zdWIiOiIxMjM0In0", "abcdefghijklmnop"])
        self.commit(
            "notes.md",
            f"token {GITHUB_TOKEN}\n{CLASSIC_TOKEN}\nkey={ANTHROPIC_KEY}\n{KEY_HEADER}\n"
            f"AKIA" + "ABCDEFGHIJ234567\n" + jwt + "\n",
        )
        p = self.check()
        self.assertEqual(p.returncode, 0, p.stderr)

    def test_harmless_lines_pass(self):
        self.commit(
            "ok.md",
            "ghp_STUBADMINTOKEN0123456789abcdef\nsk-ant-oat01-test\ngithub_pat_11GOOD_machine\n"
            "libvirt: 192.168.122.1, QEMU: 10.0.2.2\nversion 2026.11.2\n"
            'if token.startswith("github_pat_"):\n',
        )
        p = self.check()
        self.assertEqual(p.returncode, 0, p.stderr)

    def test_a_denylisted_word_in_a_file_name(self):
        self.commit("docs/frobnitz-plans.md", f"one\n{PRIVATE_IP}\n")
        self.deny("# names", "frob" + "nitz")
        p = self.check()
        self.assertEqual(p.returncode, 1, p.stderr)
        # the name is the value, so the place is its number in git ls-files, for its lines too
        self.assertIn("the name of tracked file 1 (git ls-files): denylist line 2", p.stderr)
        self.assertIn("the name of tracked file 1 (git ls-files):2: private IPv4 address", p.stderr)
        self.assertNotIn("frobnitz", p.stderr)

    def test_a_text_file_with_a_nul_byte(self):
        self.commit("a.txt", f"head\0\n{PRIVATE_IP}\n")
        p = self.check()
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertIn("a.txt:2: private IPv4 address", p.stderr)

    def test_an_invalid_denylist_stops_the_check(self):
        self.commit("a.md", "a\n")
        self.deny("(unclosed")
        p = self.check()
        self.assertEqual(p.returncode, 2)
        self.assertIn("line 1, is not a valid regular expression", p.stderr)


class Push(Scratch):
    def test_an_address_added_and_removed_again_is_still_refused(self):
        base = self.commit("a.md", "start\n")
        self.commit("a.md", f"start\n{PRIVATE_IP}\n")
        tip = self.commit("a.md", "start\n", message="Remove it again")
        p = self.push_check(tip, base)
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertRegex(p.stderr, r"commit [0-9a-f]{12}, a\.md:2: private IPv4 address")
        self.assertEqual(self.check().returncode, 0)  # the tree alone no longer shows it

    def test_a_denylisted_word_in_a_commit_message(self):
        base = self.commit("a.md", "start\n")
        tip = self.commit("b.md", "b\n", message="Fix\n\nAs Frobnitz said")
        self.deny("(?i)frob" + "nitz")
        p = self.push_check(tip, base)
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertIn("message line 3: denylist line 1", p.stderr)

    # Review of the build of uellue-bot/werkstatt#87, findings 1 and 2: gitleaks's own scans see neither commit
    # messages nor the commits of a branch other than HEAD, so --push hands what it collects to gitleaks

    def test_a_secret_in_a_commit_message_is_refused(self):
        base = self.commit("a.md", "start\n")
        tip = self.commit("b.md", "b\n", message=f"Fix\n\nuse {RANDOM_TOKEN}")
        p = self.push_check(tip, base)
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertRegex(
            p.stderr, r"commit [0-9a-f]{12}, message line 3: a secret \(gitleaks rule github-pat\)"
        )
        self.assertNotIn(RANDOM_TOKEN, p.stderr + p.stdout)

    def test_a_secret_added_and_removed_again_on_another_branch_is_refused(self):
        base = self.commit("a.md", "start\n")
        self.git("switch", "-q", "-c", "leaky")
        self.commit("a.md", f"start\n{RANDOM_TOKEN}\n")
        tip = self.commit("a.md", "start\n", message="Remove it again")
        self.git("switch", "-q", "main")
        p = self.push_check(tip, base, ref="refs/heads/leaky")
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertRegex(p.stderr, r"commit [0-9a-f]{12}, a\.md:2: a secret \(gitleaks rule github-pat\)")

    def test_commits_already_on_a_remote_are_not_checked_again(self):
        self.commit("a.md", f"{PRIVATE_IP}\n")
        remote = os.path.join(self.tmp, "remote.git")
        self.git("init", "-q", "--bare", remote, cwd=self.tmp)
        self.git("remote", "add", "origin", remote)
        self.git("push", "-q", "--no-verify", "origin", "main")
        tip = self.commit("b.md", "clean\n")
        self.assertEqual(self.push_check(tip).returncode, 0)

    def test_a_remote_tip_this_clone_does_not_know(self):
        tip = self.commit("a.md", "clean\n")
        p = self.push_check(tip, "1234567" * 5 + "89abc")
        self.assertEqual(p.returncode, 0, p.stderr)

    def test_deleting_a_branch_publishes_nothing(self):
        self.commit("a.md", f"{PRIVATE_IP}\n")
        tip = self.git("rev-parse", "HEAD")
        for zero in (ZERO, "0" * 64):  # SHA-1 and SHA-256 repositories
            p = self.check("--push", "origin", stdin=f"(delete) {zero} refs/heads/old {tip}\n")
            self.assertEqual(p.returncode, 0, p.stderr)

    def test_the_line_numbers_within_a_hunk(self):
        base = self.commit("a.md", "start\n")
        tip = self.commit("a.md", f"start\none\ntwo\n{PRIVATE_IP}\n")
        p = self.push_check(tip, base)
        self.assertRegex(p.stderr, r"a\.md:4: private IPv4 address")

    def test_an_added_line_that_starts_with_two_plus_signs(self):
        base = self.commit("a.md", "start\n")
        tip = self.commit("a.md", f"start\n++ {PRIVATE_IP}\n")
        p = self.push_check(tip, base)
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertRegex(p.stderr, r"a\.md:2: private IPv4 address")

    def test_a_denylisted_file_name_in_a_pushed_commit(self):
        base = self.commit("a.md", "start\n")
        tip = self.commit("frobnitz.md", "clean\n")
        self.deny("frob" + "nitz")
        p = self.push_check(tip, base)
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertRegex(p.stderr, r"commit [0-9a-f]{12}, the name of changed file 1: denylist line 1")
        self.assertNotIn("frobnitz", p.stderr)

    def test_a_denylisted_file_name_hides_the_place_of_its_lines(self):
        base = self.commit("a.md", "start\n")
        tip = self.commit("frobnitz.md", f"x\n{PRIVATE_IP}\n")
        self.deny("frob" + "nitz")
        p = self.push_check(tip, base)
        self.assertRegex(p.stderr, r"the name of changed file 1:2: private IPv4 address")
        self.assertNotIn("frobnitz", p.stderr)

    def test_an_unknown_object(self):
        p = self.push_check("ab" * 20)
        self.assertEqual(p.returncode, 2)
        self.assertIn("line 1 from git on standard input names an object this clone does not have", p.stderr)

    def test_the_author_and_committer(self):
        base = self.commit("a.md", "start\n")
        self.commit("b.md", "b\n")
        self.git("commit", "-q", "--amend", "--no-edit", "--author", f"Me <me@{PRIVATE_IP}>")
        p = self.push_check(self.git("rev-parse", "HEAD"), base)
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertRegex(p.stderr, r"commit [0-9a-f]{12}, author: private IPv4 address")

    def test_a_file_whose_diff_is_switched_off(self):
        base = self.commit(".gitattributes", "* -diff\n")
        tip = self.commit("a.md", f"{PRIVATE_IP}\n")
        p = self.push_check(tip, base)
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertRegex(p.stderr, r"a\.md:1: private IPv4 address")

    def test_an_annotated_tag(self):
        self.commit("a.md", "start\n")
        self.git("tag", "-a", "v1", "-m", f"Release for {PRIVATE_IP}")
        tag = self.git("rev-parse", "v1")
        p = self.push_check(tag, ref="refs/tags/v1", remote_name="nowhere")
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertRegex(p.stderr, r"tag [0-9a-f]{12}, message line 1: private IPv4 address")

    def test_a_ref_to_a_blob(self):
        self.commit("a.md", "start\n")
        blob = subprocess.run(
            ["git", "hash-object", "-w", "--stdin"],
            cwd=self.work,
            env=ENV,
            check=True,
            input=f"{PRIVATE_IP}\n",
            capture_output=True,
            text=True,
        ).stdout.strip()
        p = self.push_check(blob, ref="refs/heads/blob")
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertRegex(p.stderr, r"blob [0-9a-f]{12}:1: private IPv4 address")

    def test_commits_of_another_remote_are_checked(self):
        # a commit that only another remote's branch reaches (an internal one, say) is new to the one pushed to
        self.commit("a.md", f"{PRIVATE_IP}\n")
        self.git("update-ref", "refs/remotes/internal/main", "HEAD")
        tip = self.commit("b.md", "clean\n")
        p = self.push_check(tip, remote_name="origin")
        self.assertEqual(p.returncode, 1, p.stderr)

    def test_a_remote_without_remote_tracking_branches(self):
        # uellue-bot/werkstatt#86, comment 7: the first push to a fork never fetched checks every commit, also
        # those the fork may have already; the hint names the fetch, not only a rebase
        self.commit("a.md", f"{PRIVATE_IP}\n")
        self.git("update-ref", "refs/remotes/upstream/main", "HEAD")
        tip = self.commit("b.md", "clean\n")
        p = self.push_check(tip, remote_name="origin")
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertIn("no remote-tracking branch of origin", p.stderr)
        self.assertIn("git fetch origin", p.stderr)

    def test_the_fetch_hint_only_where_it_applies(self):
        base = self.commit("a.md", "start\n")
        tip = self.commit("a.md", f"start\n{PRIVATE_IP}\n")
        self.git("update-ref", "refs/remotes/origin/main", base)
        p = self.push_check(tip, base)
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertNotIn("git fetch", p.stderr)

    def test_an_unexpected_line_is_not_echoed(self):
        p = self.check("--push", "origin", stdin=f"garbage {CLASSIC_TOKEN}\n")
        self.assertEqual(p.returncode, 2)
        self.assertNotIn(CLASSIC_TOKEN, p.stderr)


class Files(unittest.TestCase):
    def check_files(self, text):
        with tempfile.TemporaryDirectory() as tmp:
            body = os.path.join(tmp, "body.md")
            with open(body, "w") as f:
                f.write(text)
            return subprocess.run(
                [sys.executable, "-I", SCRIPT, "--files", body],
                cwd=tmp,
                env=ENV,
                capture_output=True,
                text=True,
                check=False,
            )

    def test_a_text_before_it_is_posted_outside_a_checkout(self):
        p = self.check_files(f"Hello\nasked {PRIVATE_IP}\n")
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertIn("body.md:2: private IPv4 address", p.stderr)

    def test_a_secret_in_a_text_before_it_is_posted_is_found_by_gitleaks(self):
        # Texts that are posted are not checked by check.sh, so --files asks gitleaks itself
        p = self.check_files(f"Hello\nuse {RANDOM_TOKEN}\n")
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertIn("body.md:2: a secret (gitleaks rule github-pat)", p.stderr)
        self.assertNotIn(RANDOM_TOKEN, p.stderr + p.stdout)

    def test_a_secret_behind_a_link_or_in_a_file_gitleaks_skips_by_name(self):
        # Review finding 3: gitleaks dir follows no link and skips files such as go.sum; the content goes by stdin
        with tempfile.TemporaryDirectory() as tmp:
            target = os.path.join(tmp, "go.sum")
            with open(target, "w") as f:
                f.write(f"x\n{RANDOM_TOKEN}\n")
            os.symlink(target, os.path.join(tmp, "link.md"))
            for name in ("go.sum", "link.md"):
                with self.subTest(name=name):
                    p = subprocess.run(
                        [sys.executable, "-I", SCRIPT, "--files", name],
                        cwd=tmp,
                        env=ENV,
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    self.assertEqual(p.returncode, 1, p.stderr)
                    self.assertIn(f"{name}:2: a secret (gitleaks rule github-pat)", p.stderr)

    def test_without_gitleaks_a_text_cannot_be_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            body = os.path.join(tmp, "body.md")
            with open(body, "w") as f:
                f.write("Hello\n")
            p = subprocess.run(
                [sys.executable, "-I", SCRIPT, "--files", body],
                cwd=tmp,
                env={**ENV, "PATH": os.path.dirname(shutil.which("git"))},
                capture_output=True,
                text=True,
                check=False,
            )
        if shutil.which("gitleaks", path=os.path.dirname(shutil.which("git"))):
            self.skipTest("gitleaks lies in the folder of git")
        self.assertEqual(p.returncode, 2, p.stderr)
        self.assertIn("gitleaks is not installed", p.stderr)


class Hook(Scratch):
    """The hook in a scratch repository that holds copies of the hook and the check, and a check.sh stub."""

    def setUp(self):
        super().setUp()
        for source, name in ((HOOK, ".githooks/pre-push"), (SCRIPT, "tools/check_private_data.py")):
            os.makedirs(os.path.join(self.work, os.path.dirname(name)), exist_ok=True)
            shutil.copy(source, os.path.join(self.work, name))
        with open(os.path.join(self.work, "check.sh"), "w") as f:
            f.write(
                '#!/bin/sh\necho "stub check.sh $*${GIT_DIR+ GIT_DIR=$GIT_DIR}" >> "$STUB_LOG"\n'
                'exit "${STUB_STATUS:-0}"\n'
            )
        os.chmod(os.path.join(self.work, "check.sh"), stat.S_IRWXU)
        self.log = os.path.join(self.tmp, "ran")
        self.git("config", "core.hooksPath", ".githooks")
        self.remote = os.path.join(self.tmp, "remote.git")
        self.git("init", "-q", "--bare", self.remote, cwd=self.tmp)
        self.git("remote", "add", "origin", self.remote)
        self.commit("README.md", "start\n")

    def push(self, status="0", cwd=None, branch="main"):
        return subprocess.run(
            ["git", "push", "-q", "origin", branch],
            cwd=cwd or self.work,
            env={**ENV, "STUB_STATUS": status, "STUB_LOG": self.log},
            capture_output=True,
            text=True,
            check=False,
        )

    def ran(self):
        if not os.path.exists(self.log):
            return ""
        with open(self.log) as f:
            return f.read()

    def test_a_clean_push_runs_the_fast_check(self):
        p = self.push()
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(self.ran(), "stub check.sh --fast\n")

    def test_from_a_linked_worktree_the_fast_check_gets_no_git_dir(self):
        # From a linked worktree, git hands the hook GIT_DIR. The tests that check.sh runs would inherit it, and
        # their git commands in scratch folders would change this repository instead (it happened once).
        linked = os.path.join(self.tmp, "linked")
        self.git("worktree", "add", "-q", "-b", "side", linked)
        p = self.push(cwd=linked, branch="side")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(self.ran(), "stub check.sh --fast\n")

    def test_private_data_stops_the_push_before_the_fast_check(self):
        self.commit("a.md", f"{PRIVATE_IP}\n")
        p = self.push()
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("a.md:1: private IPv4 address", p.stderr)
        self.assertEqual(self.ran(), "")
        self.assertNotIn(PRIVATE_IP, p.stderr)

    def test_commits_already_on_the_remote_are_not_checked_again(self):
        # the hook passes the remote's name; without it, the whole history would be checked again
        self.commit("a.md", f"{PRIVATE_IP}\n")
        subprocess.run(
            ["git", "push", "-q", "--no-verify", "origin", "main"], cwd=self.work, env=ENV, check=True
        )
        self.git("switch", "-q", "-c", "side")
        self.commit("b.md", "clean\n")
        p = self.push(branch="side")  # a new branch: only the remote's branches tell what is already public
        self.assertEqual(p.returncode, 0, p.stderr)

    def test_a_check_that_cannot_run_stops_the_push(self):
        self.deny("(unclosed")
        p = self.push()
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("cannot check", p.stderr)
        self.assertEqual(self.ran(), "")

    def test_a_failing_fast_check_stops_the_push(self):
        p = self.push(status="1")
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(
            subprocess.run(
                ["git", "rev-parse", "-q", "--verify", "refs/heads/main"],
                cwd=self.remote,
                capture_output=True,
                check=False,
            ).returncode,
            1,
        )


if __name__ == "__main__":
    unittest.main()
