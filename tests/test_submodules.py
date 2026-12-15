"""Tests of the enrolment's step place.d/50-submodules (change w2-several-repositories, requirement
"Submodules stay as recorded, and a changed one points at the machine's checkout", decision 11).

The step is loaded as a module and acts as the test's user on scratch repositories: the switch to
the machine's user is replaced by a clean environment with the test's HOME. Upstreams are local
folders, so the tests let git fetch over file:// where the step allows HTTPS alone; the test of
hostile addresses keeps the step's own rule. Nothing is fetched from a network.
"""

import importlib.machinery
import importlib.util
import os
import shutil
import subprocess
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STEP = os.path.join(REPO, "enrolment", "place.d", "50-submodules")

GIT_ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
GIT_ENV.update(
    GIT_CONFIG_GLOBAL=os.devnull,
    GIT_CONFIG_NOSYSTEM="1",
    GIT_AUTHOR_NAME="t",
    GIT_AUTHOR_EMAIL="t@e",
    GIT_COMMITTER_NAME="t",
    GIT_COMMITTER_EMAIL="t@e",
    GIT_ALLOW_PROTOCOL="file",
)


def git(cwd, *args):
    return (
        subprocess.run(["git", *args], cwd=cwd, env=GIT_ENV, capture_output=True, check=True)
        .stdout.decode()
        .strip()
    )


def load():
    loader = importlib.machinery.SourceFileLoader("step50", STEP)
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


class Submodules(unittest.TestCase):
    """me/project with a submodule crawler at ../crawler and docs at an absolute address; me/crawler."""

    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp(prefix="test-submodules-"))
        self.addCleanup(shutil.rmtree, self.tmp)
        self.home = os.path.join(self.tmp, "home")
        os.makedirs(self.home)
        with open(os.path.join(self.home, ".gitconfig"), "w") as f:
            f.write("[user]\n\tname = Egg Bot\n\temail = egg@example.org\n")
        up = os.path.join(self.tmp, "github", "me")
        os.makedirs(up)
        self.crawler_up = self.repo(os.path.join(up, "crawler"), "crawler: first")
        self.recorded = git(self.crawler_up, "rev-parse", "HEAD")
        git(self.crawler_up, "commit", "-q", "--allow-empty", "-m", "crawler: second")
        self.docs_up = self.repo(os.path.join(up, "docs"), "docs: first")
        self.project_up = self.repo(os.path.join(up, "project"), "project: first")
        with open(os.path.join(self.project_up, ".gitmodules"), "w") as f:
            f.write(
                f'[submodule "crawler"]\n\tpath = crawler\n\turl = ../crawler\n'
                f'[submodule "docs"]\n\tpath = docs\n\turl = {self.docs_up}\n'
            )
        git(self.project_up, "update-index", "--add", "--cacheinfo", f"160000,{self.recorded},crawler")
        git(
            self.project_up,
            "update-index",
            "--add",
            "--cacheinfo",
            f"160000,{git(self.docs_up, 'rev-parse', 'HEAD')},docs",
        )
        git(self.project_up, "add", ".gitmodules")
        git(self.project_up, "commit", "-q", "-m", "project: submodules")
        # The machine's checkouts, cloned as devvm clones them: without submodules, origin the fork
        self.project = self.clone(self.project_up, "project")
        self.crawler = self.clone(self.crawler_up, "crawler")
        self.step = load()
        self.step.as_user_prefix = lambda user, home: [
            "/usr/bin/env",
            "-i",
            f"HOME={home}",
            "PATH=/usr/bin:/bin",
            "GIT_CONFIG_NOSYSTEM=1",
            "LC_ALL=C",
            "GIT_TERMINAL_PROMPT=0",
        ]
        self.step.FETCH_PROTOCOLS = [
            "-c",
            "protocol.allow=never",
            "-c",
            "protocol.https.allow=always",
            "-c",
            "protocol.file.allow=always",
        ]

    def repo(self, path, message):
        os.makedirs(path)
        git(path, "init", "-q", "-b", "main")
        git(path, "commit", "-q", "--allow-empty", "-m", message)
        return path

    def clone(self, upstream, name):
        path = os.path.join(self.home, name)
        git(self.tmp, "clone", "-q", upstream, path)
        git(path, "remote", "set-url", "origin", f"https://github.com/egg-bot/{name}")
        git(path, "remote", "add", "upstream", upstream)
        return path

    def place(self, *pairs):
        return self.step.place(
            pairs=list(pairs or [(self.project, self.project_up), (self.crawler, self.crawler_up)]),
            user="egg",
            home=self.home,
        )

    def sub(self, name="crawler"):
        return os.path.join(self.project, name)

    def head(self, path):
        return git(path, "rev-parse", "HEAD")

    def test_a_submodule_whose_project_is_added(self):
        status, lines = self.place()
        self.assertEqual(status, 0, lines)
        out = "\n".join(lines)
        self.assertEqual(git(self.sub(), "remote", "get-url", "local"), self.crawler)
        self.assertEqual(self.head(self.sub()), self.head(self.crawler))
        self.assertNotEqual(self.head(self.sub()), self.recorded)
        self.assertIn("M crawler", git(self.project, "status", "--porcelain"))
        self.assertIn(f"git -C {self.project} submodule update -- crawler", out)
        # docs stays as recorded, without a remote local
        self.assertEqual(self.head(self.sub("docs")), git(self.docs_up, "rev-parse", "HEAD"))
        self.assertNotIn("local", git(self.sub("docs"), "remote").split())

    def test_a_checkout_at_the_recorded_commit_is_not_said_to_change_it(self):
        # The hallway test of 2026-12-05, point 2: the added checkout at the commit the outer repository
        # records; git status is clean, so no "changed" and no undo line
        git(self.crawler, "checkout", "-q", "--detach", self.recorded)
        status, lines = self.place()
        self.assertEqual(status, 0, lines)
        out = "\n".join(lines)
        self.assertEqual(git(self.sub(), "remote", "get-url", "local"), self.crawler)
        self.assertEqual(self.head(self.sub()), self.recorded)
        self.assertEqual(git(self.project, "status", "--porcelain"), "")
        self.assertNotIn("changed", out)
        self.assertNotIn("Undo", out)
        self.assertIn(
            f"The submodule {self.sub()} now has the remote local ({self.crawler}) and is at the commit "
            f"the outer repository records ({self.recorded}).",
            out,
        )

    def test_the_order_does_not_matter(self):
        # The machine made from crawler, project added later: the pair is pointed at that enrolment
        status, _ = self.place((self.crawler, self.crawler_up))
        self.assertEqual(status, 0)
        status, lines = self.place((self.crawler, self.crawler_up), (self.project, self.project_up))
        self.assertEqual(status, 0, lines)
        self.assertEqual(git(self.sub(), "remote", "get-url", "local"), self.crawler)
        self.assertEqual(self.head(self.sub()), self.head(self.crawler))

    def test_one_repository_initialises_and_points_nothing(self):
        status, lines = self.place((self.project, self.project_up))
        self.assertEqual(status, 0, lines)
        self.assertEqual(self.head(self.sub()), self.recorded)
        self.assertNotIn("local", git(self.sub(), "remote").split())

    def test_relative_addresses_resolve_against_upstream_not_the_fork(self):
        self.place((self.project, self.project_up))
        self.assertEqual(git(self.project, "config", "submodule.crawler.url"), self.crawler_up)

    def test_uncommitted_changes_stop_and_nothing_is_discarded(self):
        self.place((self.project, self.project_up))
        with open(os.path.join(self.sub(), "work.txt"), "w") as f:
            f.write("unsaved\n")
        before = self.head(self.sub())
        status, lines = self.place()
        self.assertEqual(status, 1, lines)
        out = "\n".join(lines)
        self.assertIn(self.sub(), out)
        self.assertIn("Commit or stash them there, then run the enrolment again", out)
        self.assertEqual(self.head(self.sub()), before)
        with open(os.path.join(self.sub(), "work.txt")) as f:
            self.assertEqual(f.read(), "unsaved\n")
        self.assertNotIn("local", git(self.sub(), "remote").split())
        # After a commit there, on a branch (finding 2 of the review), the same run again points it
        git(self.sub(), "add", "work.txt")
        git(self.sub(), "commit", "-q", "-m", "saved")
        git(self.sub(), "branch", "-q", "saved")
        status, lines = self.place()
        self.assertEqual(status, 0, lines)
        self.assertEqual(git(self.sub(), "remote", "get-url", "local"), self.crawler)

    def test_an_ignored_work_file_is_not_overwritten(self):
        # Review of w2, finding 1: status does not list ignored files, and checkout overwrote one
        git(self.crawler_up, "checkout", "-q", "--detach", self.recorded)
        with open(os.path.join(self.crawler_up, ".gitignore"), "w") as f:
            f.write("notes.txt\n")
        git(self.crawler_up, "add", ".gitignore")
        git(self.crawler_up, "commit", "-q", "-m", "ignore notes")
        ignoring = git(self.crawler_up, "rev-parse", "HEAD")
        git(self.crawler_up, "branch", "-q", "ignoring")
        git(self.crawler_up, "checkout", "-q", "main")
        with open(os.path.join(self.crawler_up, "notes.txt"), "w") as f:
            f.write("upstream version\n")
        git(self.crawler_up, "add", "notes.txt")
        git(self.crawler_up, "commit", "-q", "-m", "track notes")
        git(self.crawler, "pull", "-q", "upstream", "main")
        self.place((self.project, self.project_up))
        git(self.sub(), "fetch", "-q", "origin")
        git(self.sub(), "checkout", "-q", "--detach", ignoring)
        with open(os.path.join(self.sub(), "notes.txt"), "w") as f:
            f.write("MY UNCOMMITTED WORK\n")
        status, lines = self.place()
        self.assertEqual(status, 1, lines)
        with open(os.path.join(self.sub(), "notes.txt")) as f:
            self.assertEqual(f.read(), "MY UNCOMMITTED WORK\n")
        self.assertEqual(self.head(self.sub()), ignoring)
        out = "\n".join(lines)
        self.assertIn(self.sub(), out)
        self.assertNotIn("Pointed the submodule", out)
        self.assertNotIn("local", git(self.sub(), "remote").split())

    def test_commits_only_on_a_detached_head_stop_it(self):
        # Review of w2, finding 2: the session's commits would be left in the reflog only
        self.place((self.project, self.project_up))
        git(self.sub(), "commit", "-q", "--allow-empty", "-m", "session's work in the submodule")
        work = self.head(self.sub())
        status, lines = self.place()
        self.assertEqual(status, 1, lines)
        self.assertEqual(self.head(self.sub()), work)
        self.assertIn(work, "\n".join(lines))
        self.assertNotIn("local", git(self.sub(), "remote").split())
        git(self.sub(), "branch", "-q", "saved")
        status, lines = self.place()
        self.assertEqual(status, 0, lines)
        self.assertEqual(git(self.sub(), "remote", "get-url", "local"), self.crawler)

    def test_undone_and_not_pointed_again(self):
        self.place()
        git(self.project, "submodule", "update", "--", "crawler")
        self.assertEqual(self.head(self.sub()), self.recorded)
        status, lines = self.place()
        self.assertEqual(status, 0, lines)
        self.assertEqual(self.head(self.sub()), self.recorded)

    def test_a_second_enrolment_leaves_a_moved_submodule_alone(self):
        self.place()
        git(self.sub(), "checkout", "-q", "--detach", self.recorded)
        git(self.crawler, "commit", "-q", "--allow-empty", "-m", "crawler: third, in the machine")
        status, _ = self.place()
        self.assertEqual(status, 0)
        self.assertEqual(self.head(self.sub()), self.recorded)

    def test_hostile_submodule_addresses(self):
        self.step = load()  # the step's own rule: HTTPS alone
        self.step.as_user_prefix = lambda user, home: [
            "/usr/bin/env",
            "-i",
            f"HOME={home}",
            "PATH=/usr/bin:/bin",
            "GIT_CONFIG_NOSYSTEM=1",
            "LC_ALL=C",
            "GIT_TERMINAL_PROMPT=0",
        ]
        marker = os.path.join(self.tmp, "x")
        hostile = {
            "ext": f"ext::sh -c touch% {marker}",
            "file": "file:///etc",
            "ssh": "git@github.com:me/x",
            "path": os.path.join(self.tmp, "github", "me", "docs"),
        }
        with open(os.path.join(self.project_up, ".gitmodules"), "w") as f:
            f.writelines(
                f'[submodule "{name}"]\n\tpath = {name}\n\turl = {url}\n' for name, url in hostile.items()
            )
        commit = git(self.docs_up, "rev-parse", "HEAD")
        git(self.project_up, "update-index", "--force-remove", "crawler", "docs")
        for name in hostile:
            git(self.project_up, "update-index", "--add", "--cacheinfo", f"160000,{commit},{name}")
        git(self.project_up, "add", ".gitmodules")
        git(self.project_up, "commit", "-q", "-m", "hostile")
        git(self.project, "pull", "-q", "upstream", "main")
        status, lines = self.place((self.project, self.project_up))
        out = "\n".join(lines)
        self.assertFalse(os.path.exists(marker))
        for name in hostile:
            self.assertFalse(os.path.exists(os.path.join(self.project, name, ".git")), name)
            self.assertIn(f"{self.project}/{name}", out)
        self.assertEqual(status, 0, out)
        self.assertTrue(all(c == "\n" or " " <= c <= "~" for c in out), out)

    def test_a_path_out_of_bounds_is_not_used(self):
        self.assertIsNone(self.step.safe_path(self.project, "../outside"))
        self.assertIsNone(self.step.safe_path(self.project, "/etc"))
        self.assertIsNone(self.step.safe_path(self.project, "a\x1bb"))
        self.assertIsNone(self.step.safe_path(self.project, "x" * 300))
        self.assertEqual(self.step.safe_path(self.project, "crawler"), self.sub())

    def test_the_one_form_of_an_address(self):
        same = self.step.same_project
        self.assertTrue(same("https://github.com/me/crawler", "https://github.com/Me/crawler.git"))
        self.assertTrue(same("git@github.com:me/crawler.git", "https://github.com/me/crawler"))
        self.assertFalse(same("https://github.com/me/crawler", "https://github.com/other/crawler"))
        self.assertEqual(
            self.step.resolved("../crawler", "https://github.com/me/project"), "https://github.com/me/crawler"
        )
        self.assertEqual(
            self.step.resolved("./sub", "https://github.com/me/project.git"),
            "https://github.com/me/project/sub",
        )
        self.assertEqual(
            self.step.resolved("https://github.com/x/y", "https://github.com/me/project"),
            "https://github.com/x/y",
        )

    # Mutants that survived the review of w2: a test each

    def test_a_path_through_a_link_out_of_the_checkout_is_not_used(self):
        outside = os.path.join(self.tmp, "outside")
        os.makedirs(os.path.join(outside, "sub"))
        os.symlink(outside, os.path.join(self.project, "link"))
        self.assertIsNone(self.step.safe_path(self.project, "link"))
        self.assertIsNone(self.step.safe_path(self.project, "link/sub"))

    def test_no_hook_of_the_submodule_runs(self):
        self.place((self.project, self.project_up))
        hooks = os.path.join(git(self.sub(), "rev-parse", "--absolute-git-dir"), "hooks")
        marker = os.path.join(self.tmp, "hook-ran")
        os.makedirs(hooks, exist_ok=True)
        with open(os.path.join(hooks, "post-checkout"), "w") as f:
            f.write(f"#!/bin/sh\ntouch {marker}\n")
        os.chmod(os.path.join(hooks, "post-checkout"), 0o755)
        status, lines = self.place()
        self.assertEqual(status, 0, lines)
        self.assertEqual(self.head(self.sub()), self.head(self.crawler))
        self.assertFalse(os.path.exists(marker))

    def test_submodules_are_fetched_over_https_alone(self):
        # A stand-in for git records the commands: the fetch of submodules allows HTTPS and nothing
        # else, so that the test reaches no network
        step = load()
        step.as_user_prefix = lambda user, home: []
        calls = []
        orig = step.subprocess.run

        def run(cmd, **kw):
            calls.append(cmd)
            if "submodule" in cmd:
                return subprocess.CompletedProcess(cmd, 0, b"", b"")
            return orig(cmd, **kw)

        step.subprocess.run = run
        self.addCleanup(setattr, step.subprocess, "run", orig)
        step.place(pairs=[(self.project, self.project_up)], user="egg", home=self.home)
        update = [c for c in calls if "submodule" in c and "update" in c]
        self.assertEqual(len(update), 1, calls)
        allows = [
            update[0][i + 1]
            for i, a in enumerate(update[0][:-1])
            if a == "-c" and update[0][i + 1].startswith("protocol.")
        ]
        self.assertEqual(allows, ["protocol.allow=never", "protocol.https.allow=always"])

    def test_every_git_runs_as_the_machines_user_through_runuser(self):
        # Review of w2, finding 6: the other tests replace as_user_prefix. runuser itself needs root,
        # so this test reads the commands the step would start; the real runuser is not run here.
        step = load()
        calls = []

        def run(cmd, **kw):
            calls.append(cmd)
            return subprocess.CompletedProcess(cmd, 0, b"", b"")

        orig = step.subprocess.run
        step.subprocess.run = run
        self.addCleanup(setattr, step.subprocess, "run", orig)
        step.place(
            pairs=[(self.project, self.project_up), (self.crawler, self.crawler_up)],
            user="egg",
            home="/home/egg",
        )
        self.assertTrue(calls)
        for cmd in calls:
            self.assertEqual(cmd[:6], ["/usr/sbin/runuser", "-u", "egg", "--", "/usr/bin/env", "-i"], cmd)
            self.assertIn("HOME=/home/egg", cmd)
            self.assertEqual(cmd[cmd.index("/usr/bin/git") :][:2], ["/usr/bin/git", "-C"], cmd)


if __name__ == "__main__":
    unittest.main()
