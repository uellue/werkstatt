"""Tests of werkstatt-incoming, the check of incoming commits (change 6-enrolment-machine-half,
requirement "A check of incoming commits, as a command"; task 1.1).

The command is loaded as a module; its paths in the machine (the enrolment record, the own-key
file, the list of accepted tips) point into a scratch folder. Keys are made per test with
ssh-keygen in that folder; git runs with the caller's global and system configuration off.
"""

import contextlib
import importlib.machinery
import importlib.util
import io
import os
import shutil
import subprocess
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COMMAND = os.path.join(REPO, "enrolment", "commands", "werkstatt-incoming")

GIT_ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
GIT_ENV.update(
    GIT_CONFIG_GLOBAL=os.devnull,
    GIT_CONFIG_NOSYSTEM="1",
    GIT_AUTHOR_NAME="t",
    GIT_AUTHOR_EMAIL="t@e",
    GIT_COMMITTER_NAME="t",
    GIT_COMMITTER_EMAIL="t@e",
)


def git(cwd, *args, env=None):
    out = subprocess.run(["git", *args], cwd=cwd, env=env or GIT_ENV, capture_output=True, check=True)
    return out.stdout.decode().strip()


def load(path, name):
    loader = importlib.machinery.SourceFileLoader(name, path)
    spec = importlib.util.spec_from_loader(name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def make_key(folder, name):
    path = os.path.join(folder, name)
    subprocess.run(
        ["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", name, "-f", path],
        check=True,
        stdin=subprocess.DEVNULL,
    )
    return path


class Incoming(unittest.TestCase):
    """Upstream, a checkout with the remote upstream fetched, the machine's key and a stranger's."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="test-incoming-")
        self.addCleanup(shutil.rmtree, self.tmp)
        self.own_key = make_key(self.tmp, "own")
        self.other_key = make_key(self.tmp, "other")
        with open(self.own_key + ".pub") as f:
            pub = f.read().split()
        self.own_key_file = os.path.join(self.tmp, "own-key")
        with open(self.own_key_file, "w") as f:
            f.write(f"bot@example.org {pub[0]} {pub[1]}\n")
        # upstream, with one commit on main
        self.upstream = os.path.join(self.tmp, "upstream")
        os.mkdir(self.upstream)
        git(self.upstream, "init", "-q", "-b", "main")
        self.commit(self.upstream, "upstream: first")
        self.checkout = os.path.join(self.tmp, "checkout")
        git(self.tmp, "clone", "-q", "-o", "upstream", self.upstream, self.checkout)
        git(self.checkout, "remote", "add", "origin", "https://github.com/egg-bot/upstream")
        self.home = os.path.join(self.tmp, "home")
        os.mkdir(self.home)
        self.record = os.path.join(self.tmp, "enrolment")
        self.write_record(self.upstream, "no")
        self.cmd = load(COMMAND, "werkstatt_incoming")
        self.cmd.RECORD = self.record
        self.cmd.OWN_KEY = self.own_key_file
        self.cmd.ACCEPTED = os.path.join(self.home, ".local", "state", "werkstatt", "accepted-tips")
        self.cmd.USER_CONFIGS = [os.path.join(self.home, ".gitconfig")]  # not the machine's own

    def write_record(self, upstream, bot_fork):
        with open(self.record, "w") as f:
            f.write(
                f"vm=egg-1\ncommit={'1' * 40}\nupstream={upstream}\ncheckout={self.checkout}\n"
                f"upstream_is_bot_fork={bot_fork}\nenrolled=2026-12-03 10:00 UTC\n"
            )

    def commit(self, repo, message, key=None, author="t"):
        args = ["-c", f"user.name={author}", "-c", "user.email=t@e"]
        if key:
            args += ["-c", "gpg.format=ssh", "-c", f"user.signingkey={key}", "-c", "commit.gpgSign=true"]
        env = dict(GIT_ENV, GIT_AUTHOR_NAME=author)
        git(repo, *args, "commit", "-q", "--allow-empty", "-m", message, env=env)
        return git(repo, "rev-parse", "HEAD")

    def branch(self, name):
        git(self.checkout, "checkout", "-q", "-b", name, "upstream/main")

    def run_cmd(self, *argv, cwd=None):
        """The command run in cwd, by default the checkout (change w2-several-repositories, decision
        7: it judges by the checkout it runs in)."""
        out, err = io.StringIO(), io.StringIO()
        before = os.getcwd()
        os.chdir(cwd or self.checkout)
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                status = self.cmd.main(list(argv))
        finally:
            os.chdir(before)
        return status, out.getvalue(), err.getvalue()

    def check(self, ref):
        """Runs the check of ref from main, as a session would before merging it."""
        git(self.checkout, "checkout", "-q", "main")
        return self.run_cmd(ref)

    def accepted_list(self):
        try:
            with open(self.cmd.ACCEPTED) as f:
                return f.read()
        except FileNotFoundError:
            return None

    # The four kinds (D 97: 250)

    def test_foreign_signed_commit_is_reported_with_the_accept_line(self):
        self.branch("topic")
        foreign = self.commit(self.checkout, "egg: foreign commit", key=self.other_key, author="Stranger")
        status, out, _ = self.check("topic")
        self.assertEqual(status, 1)
        self.assertIn(foreign, out)
        self.assertIn("foreign", out)
        self.assertIn("Stranger", out)
        self.assertIn("signed, not with this machine's key", out)
        last = out.strip().splitlines()[-1]
        self.assertIn(f"werkstatt-incoming --accept {foreign} --because", last)

    def test_foreign_unsigned_commit_is_reported(self):
        self.branch("topic")
        foreign = self.commit(self.checkout, "unsigned")
        status, out, _ = self.check("topic")
        self.assertEqual(status, 1)
        self.assertIn(foreign, out)
        self.assertIn("unsigned", out)

    def test_own_and_upstream_commits_pass_with_counts(self):
        self.commit(self.upstream, "upstream: second")
        git(self.checkout, "fetch", "-q", "upstream")
        self.branch("topic")
        git(self.checkout, "merge", "-q", "--ff-only", "upstream/main")
        self.commit(self.checkout, "own work", key=self.own_key)
        self.commit(self.checkout, "more own work", key=self.own_key)
        status, out, _ = self.check("topic")
        self.assertEqual(status, 0, out)
        self.assertIn("3 commits", out)
        self.assertIn("1 from upstream", out)
        self.assertIn("2 own", out)
        self.assertIn("0 foreign", out)

    def test_nothing_new_is_status_0(self):
        status, out, _ = self.check("main")
        self.assertEqual(status, 0, out)
        self.assertIn("0 commits", out)

    def test_on_the_branch_itself_the_first_lines_say_nothing_was_compared(self):
        # The walk of 2026-12-04, issue 21, point 4: a session leaves the checkout on its branch.
        self.branch("topic")
        self.commit(self.checkout, "foreign")
        status, out, _ = self.run_cmd("topic")
        self.assertEqual(status, 0, out)
        first = out.splitlines()[0]
        self.assertIn("already holds", first)
        self.assertIn("nothing is compared", first)
        self.assertIn("check out the branch you would merge into", out)
        self.assertIn("0 commits", out)
        git(self.checkout, "checkout", "-q", "main")
        _, out, _ = self.run_cmd("topic")
        self.assertNotIn("already holds", out)

    def test_upstream_reaches_a_commit_that_is_neither_signed_nor_accepted(self):
        self.commit(self.upstream, "upstream: unsigned")
        git(self.checkout, "fetch", "-q", "upstream")
        status, out, _ = self.check("upstream/main")
        self.assertEqual(status, 0, out)
        self.assertIn("1 from upstream", out)

    def fork_with_a_foreign_commit(self):
        fork = os.path.join(self.tmp, "fork")
        git(self.tmp, "clone", "-q", "--bare", self.upstream, fork)
        work = os.path.join(self.tmp, "fork-work")
        git(self.tmp, "clone", "-q", fork, work)
        foreign = self.commit(work, "egg: foreign on the fork")
        git(work, "push", "-q", "origin", "HEAD:main")
        return fork, foreign

    def test_a_remote_named_below_upstream_is_refused(self):
        # Review of w2, finding 3: refs/remotes/upstream/x/* were counted as upstream's
        fork, foreign = self.fork_with_a_foreign_commit()
        # Made by config, not `git remote add`: git 2.51 and later refuse a remote name below an
        # existing one, but config still makes it, and the fetch writes refs/remotes/upstream/x/*.
        git(self.checkout, "config", "remote.upstream/x.url", fork)
        git(self.checkout, "config", "remote.upstream/x.fetch", "+refs/heads/*:refs/remotes/upstream/x/*")
        git(self.checkout, "fetch", "-q", "upstream/x")
        status, out, err = self.check("upstream/x/main")
        self.assertEqual(status, 2, out + err)
        self.assertIn("upstream/x", err)
        self.assertNotIn("from upstream", out)

    def test_another_remotes_refspec_into_upstreams_refs_is_refused(self):
        fork, foreign = self.fork_with_a_foreign_commit()
        git(self.checkout, "remote", "set-url", "origin", fork)
        git(
            self.checkout,
            "config",
            "--add",
            "remote.origin.fetch",
            "+refs/heads/*:refs/remotes/upstream/fork/*",
        )
        git(self.checkout, "fetch", "-q", "origin")
        status, out, err = self.check("upstream/fork/main")
        self.assertEqual(status, 2, out + err)
        self.assertIn("origin", err)

    def test_a_ref_upstreams_refspecs_do_not_write_is_not_upstream(self):
        fork, foreign = self.fork_with_a_foreign_commit()
        git(self.checkout, "fetch", "-q", fork, "+refs/heads/main:refs/remotes/upstream/planted")
        git(
            self.checkout,
            "config",
            "--replace-all",
            "remote.upstream.fetch",
            "+refs/heads/main:refs/remotes/upstream/main",
        )
        status, out, _ = self.check("upstream/planted")
        self.assertEqual(status, 1, out)
        self.assertIn(foreign, out)

    def test_no_remote_with_the_upstream_url_passes_nothing(self):
        self.write_record("https://github.com/principal/elsewhere", "no")
        self.commit(self.upstream, "upstream: second")
        git(self.checkout, "fetch", "-q", "upstream")
        status, out, err = self.check("upstream/main")
        self.assertNotEqual(status, 0)
        self.assertIn("no remote", out + err)
        self.assertNotIn("from upstream:", out)

    def test_the_commands_own_git_ignores_a_signing_program_of_the_global_configuration(self):
        # The check verifies with ssh-keygen under the own-key file, whatever the user's git
        # configuration says; a foreign commit stays foreign.
        self.branch("topic")
        self.commit(self.checkout, "foreign", key=self.other_key)
        git(self.checkout, "config", "gpg.ssh.allowedSignersFile", self.other_key + ".pub")
        status, _, _ = self.check("topic")
        self.assertEqual(status, 1)

    def test_hostile_text_of_a_commit_is_shown_as_printable_ascii(self):
        self.branch("topic")
        self.commit(self.checkout, "evil \x1b[2J subject", author="Bad\x1b]0;x\x07Name")
        status, out, _ = self.check("topic")
        self.assertEqual(status, 1)
        self.assertNotIn("\x1b", out)
        self.assertNotIn("\x07", out)
        self.assertTrue(all(c == "\n" or " " <= c <= "~" for c in out), repr(out))

    def test_a_ref_that_looks_like_an_option_is_refused(self):
        status, out, err = self.check("--output=/tmp/x")
        self.assertEqual(status, 2)
        self.assertEqual(self.accepted_list(), None)

    # The review of the build, finding 4

    def test_a_separator_in_a_name_does_not_shift_the_fields(self):
        self.branch("topic")
        self.commit(self.checkout, "the subject", author="Bad\x1fName\x1f")
        status, out, _ = self.check("topic")
        self.assertEqual(status, 1)
        self.assertIn("signature: unsigned", out)
        self.assertIn("committer: t <t@e>", out)
        self.assertIn("subject:   the subject", out)

    def test_a_list_that_is_a_folder_ends_with_status_2(self):
        os.makedirs(self.cmd.ACCEPTED)
        self.branch("topic")
        tip = self.commit(self.checkout, "foreign")
        status, _, err = self.check("topic")
        self.assertEqual(status, 2)
        self.assertIn(self.cmd.ACCEPTED, err)
        status, _, err = self.run_cmd("--accept", tip, "--because", "take it")
        self.assertEqual(status, 2)
        self.assertIn(self.cmd.ACCEPTED, err)

    # The review of the build, finding 2: a local write that would change what git reads

    def test_a_replace_ref_does_not_hide_a_foreign_commit(self):
        self.branch("own")
        own = self.commit(self.checkout, "own", key=self.own_key)
        self.branch("topic")
        foreign = self.commit(self.checkout, "foreign", key=self.other_key)
        git(self.checkout, "replace", foreign, own)
        status, out, _ = self.check("topic")
        self.assertEqual(status, 1, out)
        self.assertIn(f"foreign commit {foreign}", out)

    def test_grafts_or_a_shallow_file_stop_the_check(self):
        self.branch("topic")
        foreign = self.commit(self.checkout, "foreign")
        for name, text in (("info/grafts", foreign + "\n"), ("shallow", foreign + "\n")):
            path = os.path.join(self.checkout, ".git", name)
            with open(path, "w") as f:
                f.write(text)
            status, out, err = self.check("topic")
            self.assertEqual(status, 2, name)
            self.assertIn(name.split("/")[-1], err)
            os.unlink(path)

    def test_an_upstream_remote_that_fetches_from_elsewhere_stops_the_check(self):
        # Review of w2, 3b: git fetches from the first of two addresses, and insteadOf rewrites it
        fork, foreign = self.fork_with_a_foreign_commit()
        user_config = os.path.join(self.home, ".gitconfig")
        self.cmd.USER_CONFIGS = [user_config]
        for where, args in (
            ("two addresses", ["remote.upstream.url"]),
            ("insteadOf", [f"url.{fork}.insteadOf", self.upstream]),
            ("insteadOf of the user", [f"url.{fork}.insteadOf", self.upstream]),
        ):
            if where == "two addresses":
                git(self.checkout, "config", "--replace-all", "remote.upstream.url", fork)
                git(self.checkout, "config", "--add", "remote.upstream.url", self.upstream)
            elif where == "insteadOf":
                git(self.checkout, "config", *args)
            else:
                git(self.checkout, "config", "--file", user_config, *args)
            git(
                self.checkout, "-c", "protocol.file.allow=always", "fetch", "-q", "upstream"
            ) if where != "insteadOf of the user" else None
            status, out, err = self.check("upstream/main")
            self.assertEqual(status, 2, (where, out, err))
            self.assertIn("upstream", err)
            # back to one address, no rewrite
            git(self.checkout, "config", "--replace-all", "remote.upstream.url", self.upstream)
            subprocess.run(
                ["git", "config", "--unset-all", f"url.{fork}.insteadOf"],
                cwd=self.checkout,
                env=GIT_ENV,
                capture_output=True,
            )
            if os.path.exists(user_config):
                os.unlink(user_config)
        # A push address changes nothing of what is fetched
        git(self.checkout, "config", "remote.upstream.pushurl", fork)
        self.assertEqual(self.check("main")[0], 0)

    def test_a_legacy_remote_file_stops_the_check(self):
        # Review of w2, 3a: a remote of .git/remotes/ that git's configuration never shows
        fork, foreign = self.fork_with_a_foreign_commit()
        for folder, text in (
            ("remotes", f"URL: {fork}\nPull: refs/heads/*:refs/remotes/upstream/old/*\n"),
            ("branches", f"{fork}#main\n"),
        ):
            path = os.path.join(self.checkout, ".git", folder, "old")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as f:
                f.write(text)
            if folder == "remotes":
                git(self.checkout, "fetch", "-q", "old")
            status, out, err = self.check("upstream/old/main" if folder == "remotes" else "main")
            self.assertEqual(status, 2, (folder, out, err))
            self.assertIn(f".git/{folder}", err)
            os.unlink(path)
        os.makedirs(os.path.join(self.checkout, ".git", "branches"), exist_ok=True)  # empty: no stop
        self.assertEqual(self.check("main")[0], 0)

    def test_the_check_changes_nothing_in_the_repository(self):
        self.branch("topic")
        self.commit(self.checkout, "foreign", key=self.other_key)
        before = git(self.checkout, "for-each-ref")
        self.check("topic")
        self.assertEqual(git(self.checkout, "for-each-ref"), before)

    # Accepted tips (answer 57 P)

    def test_an_accepted_tip_and_what_it_reaches_are_accepted(self):
        self.branch("build")
        self.commit(self.checkout, "foreign one", key=self.other_key)
        tip = self.commit(self.checkout, "foreign two")
        status, out, _ = self.run_cmd("--accept", tip, "--because", "take origin/build up to commit abc123")
        self.assertEqual(status, 0, out)
        line = self.accepted_list().strip()
        self.assertEqual(len(line.splitlines()), 1)
        self.assertTrue(line.startswith(tip + " "))
        self.assertTrue(line.endswith(" take origin/build up to commit abc123"))
        self.assertIn(line, out)
        status, out, _ = self.check("build")
        self.assertEqual(status, 0, out)
        self.assertIn("2 accepted", out)

    def test_a_commit_after_the_accepted_tip_is_foreign_again(self):
        self.branch("build")
        self.commit(self.checkout, "foreign one")
        tip = self.commit(self.checkout, "foreign two")
        self.run_cmd("--accept", tip, "--because", "take build up to commit " + tip[:7])
        git(self.checkout, "checkout", "-q", "build")
        later = self.commit(self.checkout, "foreign three")
        status, out, _ = self.check("build")
        self.assertEqual(status, 1)
        self.assertIn(later, out)
        self.assertIn("1 foreign", out)
        self.assertIn("2 accepted", out)
        self.assertEqual(out.count("foreign commit "), 1, out)

    def test_merging_the_accepted_integration_branch_is_quiet(self):
        self.branch("build")
        for n in range(5):
            self.commit(self.checkout, f"another machine's commit {n}", key=self.other_key)
        tip = git(self.checkout, "rev-parse", "HEAD")
        self.run_cmd("--accept", tip, "--because", "take origin/build up to commit " + tip[:6])
        status, out, _ = self.check(tip)
        self.assertEqual(status, 0, out)
        self.assertIn("5 accepted", out)
        self.assertNotIn("foreign commit ", out)

    def test_a_successors_enrolment_accepts_nothing(self):
        # A new machine: an empty list. The predecessor's commits (signed with its own key) are foreign.
        self.branch("predecessor")
        self.commit(self.checkout, "predecessor's work", key=self.other_key)
        self.assertIsNone(self.accepted_list())
        status, _, _ = self.check("predecessor")
        self.assertEqual(status, 1)

    def test_an_abbreviated_id_is_refused_though_unique(self):
        self.branch("build")
        tip = self.commit(self.checkout, "foreign")
        for short in (tip[:7], tip[:39]):
            status, out, err = self.run_cmd("--accept", short, "--because", "take build")
            self.assertNotEqual(status, 0)
            self.assertIn("full", out + err)
            self.assertIn("last line", out + err)
            self.assertIn("same digits", out + err)
        self.assertIsNone(self.accepted_list())

    def test_an_id_in_upper_case_is_refused(self):
        self.branch("build")
        tip = self.commit(self.checkout, "foreign")
        status, _, _ = self.run_cmd("--accept", tip.upper(), "--because", "take build")
        self.assertNotEqual(status, 0)
        self.assertIsNone(self.accepted_list())

    def test_a_bad_accept_writes_nothing(self):
        self.branch("build")
        tip = self.commit(self.checkout, "foreign")
        tree = git(self.checkout, "rev-parse", "HEAD^{tree}")
        cases = [
            ("--accept", "f" * 40, "--because", "take it"),  # not in the repository
            ("--accept", tree, "--because", "take it"),  # not a commit
            ("--accept", tip),  # no text
            ("--accept", tip, "--because", ""),  # empty text
            ("--accept", tip, "--because", "   "),
            ("--accept", tip, "--because", "two\nlines"),
        ]
        for argv in cases:
            status, out, err = self.run_cmd(*argv)
            self.assertNotEqual(status, 0, argv)
            self.assertTrue((out + err).strip(), argv)
        self.assertIsNone(self.accepted_list())

    def test_a_second_accept_appends_a_line(self):
        self.branch("build")
        one = self.commit(self.checkout, "foreign one")
        two = self.commit(self.checkout, "foreign two")
        self.run_cmd("--accept", one, "--because", "first")
        self.run_cmd("--accept", two, "--because", "second")
        lines = self.accepted_list().splitlines()
        self.assertEqual([line.split()[0] for line in lines], [one, two])

    # Upstream is the bot's fork (answer 78 P)

    def test_with_upstream_the_bots_fork_the_first_line_says_so(self):
        self.write_record(self.upstream, "yes")
        self.branch("topic")
        self.commit(self.checkout, "foreign")
        status, out, _ = self.check("topic")
        first = out.splitlines()[0]
        self.assertIn("upstream is the bot's fork", first)
        self.assertIn("counts as from upstream", first)
        self.assertIn("says nothing about who wrote", first)
        self.assertEqual(status, 1)
        self.commit(self.upstream, "on the fork")
        git(self.checkout, "fetch", "-q", "upstream")
        status, out, _ = self.check("upstream/main")
        self.assertEqual(status, 0)
        self.assertIn("upstream is the bot's fork", out.splitlines()[0])

    def test_with_upstream_the_bots_fork_accept_says_so_too(self):
        self.write_record(self.upstream, "yes")
        self.branch("topic")
        tip = self.commit(self.checkout, "foreign")
        status, out, _ = self.run_cmd("--accept", tip, "--because", "take it")
        self.assertEqual(status, 0)
        self.assertIn("upstream is the bot's fork", out.splitlines()[0])

    def test_without_upstream_the_bots_fork_no_such_line(self):
        status, out, _ = self.check("main")
        self.assertNotIn("bot's fork", out)

    # Tests the mutation pass of the review found missing

    def marker_program(self, name):
        marker = os.path.join(self.tmp, name + "-ran")
        path = os.path.join(self.tmp, name)
        with open(path, "w") as f:
            f.write(f"#!/bin/sh\ntouch {marker}\nexit 1\n")
        os.chmod(path, 0o755)
        return path, marker

    def raw_signed_commit(self, signature):
        """A commit on topic whose gpgsig header is the given armour; no real signature is needed for
        git to choose the program that checks it."""
        self.branch("topic")
        parent = git(self.checkout, "rev-parse", "HEAD")
        tree = git(self.checkout, "rev-parse", "HEAD^{tree}")
        sig = "\n ".join(signature.splitlines())
        body = (
            f"tree {tree}\nparent {parent}\nauthor t <t@e> 1700000000 +0000\n"
            f"committer t <t@e> 1700000000 +0000\ngpgsig {sig}\n\nraw signed\n"
        )
        commit = (
            subprocess.run(
                ["git", "hash-object", "-t", "commit", "-w", "--stdin"],
                cwd=self.checkout,
                env=GIT_ENV,
                input=body.encode(),
                capture_output=True,
                check=True,
            )
            .stdout.decode()
            .strip()
        )
        git(self.checkout, "update-ref", "refs/heads/topic", commit)
        return commit

    def test_the_repositorys_ssh_program_is_not_used(self):
        program, marker = self.marker_program("ssh-program")
        self.branch("topic")
        self.commit(self.checkout, "foreign", key=self.other_key)
        git(self.checkout, "config", "gpg.ssh.program", program)
        self.assertEqual(self.check("topic")[0], 1)
        self.assertFalse(os.path.exists(marker))

    def test_the_repositorys_openpgp_and_x509_programs_are_not_used(self):
        for kind, armour in (
            ("openpgp", "-----BEGIN PGP SIGNATURE-----\n\nAAAA\n-----END PGP SIGNATURE-----"),
            ("x509", "-----BEGIN SIGNED MESSAGE-----\n\nAAAA\n-----END SIGNED MESSAGE-----"),
        ):
            program, marker = self.marker_program(kind)
            git(self.checkout, "config", f"gpg.{kind}.program", program)
            if kind == "openpgp":
                git(self.checkout, "config", "gpg.program", program)
            self.raw_signed_commit(armour)
            status, out, _ = self.check("topic")
            self.assertEqual(status, 1, kind)
            self.assertFalse(os.path.exists(marker), kind)
            git(self.checkout, "branch", "-q", "-D", "topic")

    def test_the_global_configuration_is_not_read(self):
        home = os.path.join(self.tmp, "home-with-bad-config")
        os.makedirs(home)
        with open(os.path.join(home, ".gitconfig"), "w") as f:
            f.write("[this is not git configuration\n")
        saved = os.environ.get("HOME")
        os.environ["HOME"] = home
        self.addCleanup(os.environ.__setitem__, "HOME", saved)
        status, out, err = self.check("main")
        self.assertEqual(status, 0, err)

    def test_git_variables_of_the_caller_are_not_passed_on(self):
        saved = dict(os.environ)
        self.addCleanup(lambda: (os.environ.clear(), os.environ.update(saved)))
        os.environ["GIT_DIR"] = os.path.join(self.tmp, "no-such-repository")
        os.environ["GIT_NO_REPLACE_OBJECTS"] = ""
        self.branch("topic")
        self.commit(self.checkout, "foreign")
        status, out, err = self.check("topic")
        self.assertEqual(status, 1, err)

    def test_a_short_id_in_the_list_accepts_nothing(self):
        self.branch("topic")
        tip = self.commit(self.checkout, "foreign")
        os.makedirs(os.path.dirname(self.cmd.ACCEPTED))
        with open(self.cmd.ACCEPTED, "w") as f:
            f.write(f"{tip[:7]} 2026-12-03T10:00:00Z take it\n{tip[:39]} 2026-12-03T10:00:00Z take it\n")
        self.assertEqual(self.check("topic")[0], 1)

    def test_a_remote_never_fetched_passes_nothing(self):
        for ref in git(
            self.checkout, "for-each-ref", "--format=%(refname)", "refs/remotes/upstream/"
        ).split():
            git(self.checkout, "update-ref", "-d", ref)
        self.branch_from_main = git(self.checkout, "checkout", "-q", "-b", "topic", "main")
        self.commit(self.checkout, "foreign")
        status, out, err = self.check("topic")
        self.assertEqual(status, 2)
        self.assertIn("git fetch upstream", err)

    def test_the_bound_on_the_principals_sentence(self):
        self.branch("topic")
        tip = self.commit(self.checkout, "foreign")
        self.assertEqual(self.run_cmd("--accept", tip, "--because", "x" * 501)[0], 2)
        self.assertIsNone(self.accepted_list())
        self.assertEqual(self.run_cmd("--accept", tip, "--because", "x" * 500)[0], 0)

    def test_the_bound_on_the_commits_sorted(self):
        self.branch("topic")
        for n in range(3):
            self.commit(self.checkout, f"foreign {n}")
        self.cmd.MAX_COMMITS = 2
        status, out, err = self.check("topic")
        self.assertEqual(status, 2)
        self.assertIn("more than 2 commits", err)


class TwoRepositories(Incoming):
    """A machine with two repositories (change w2-several-repositories, requirement "werkstatt-incoming
    judges by the checkout it runs in"): ~/project from its upstream, ~/lib from another."""

    def setUp(self):
        super().setUp()
        self.lib_upstream = os.path.join(self.tmp, "lib-upstream")
        os.mkdir(self.lib_upstream)
        git(self.lib_upstream, "init", "-q", "-b", "main")
        self.commit(self.lib_upstream, "lib: first")
        self.lib = os.path.join(self.tmp, "lib")
        git(self.tmp, "clone", "-q", "-o", "upstream", self.lib_upstream, self.lib)
        with open(self.record, "a") as f:
            f.write(
                f"upstream_2={self.lib_upstream}\nfork_2=https://github.com/egg-bot/lib\n"
                f"checkout_2={self.lib}\nupstream_is_bot_fork_2=no\n"
            )
        self.cmd.ACCEPTED = os.path.join(self.home, ".local", "state", "werkstatt", "accepted-tips")

    def test_a_commit_of_another_upstream_is_foreign(self):
        # The guard's harmless input, "egg: other upstream"
        egg = self.commit(self.lib_upstream, "egg: other upstream")
        git(self.checkout, "remote", "add", "lib", self.lib_upstream)
        git(self.checkout, "fetch", "-q", "lib")
        self.branch("topic")
        git(self.checkout, "merge", "-q", "--allow-unrelated-histories", "-m", "merge lib", "lib/main")
        status, out, _ = self.check("topic")
        self.assertEqual(status, 1, out)
        self.assertIn(f"foreign commit {egg}", out)
        self.assertIn("egg: other upstream", out)
        # In lib's own checkout the same commit is from upstream
        git(self.lib, "fetch", "-q", "upstream")
        status, out, _ = self.run_cmd("upstream/main", cwd=self.lib)
        self.assertEqual(status, 0, out)
        self.assertIn("1 from upstream", out)

    def test_outside_every_checkout_or_in_a_submodule_status_2_names_the_checkouts(self):
        elsewhere = os.path.join(self.tmp, "elsewhere")
        os.mkdir(elsewhere)
        git(
            self.checkout,
            "-c",
            "protocol.file.allow=always",
            "submodule",
            "add",
            "-q",
            self.lib_upstream,
            "crawler",
        )
        for cwd in (elsewhere, os.path.join(self.checkout, "crawler"), self.home):
            for argv in (["main"], ["--accept", "a" * 40, "--because", "yes"]):
                status, out, err = self.run_cmd(*argv, cwd=cwd)
                self.assertEqual(status, 2, (cwd, out, err))
                self.assertIn(self.checkout, err)
                self.assertIn(self.lib, err)
        self.assertIsNone(self.accepted_list())

    def test_in_a_worktree_of_a_checkout_it_judges_by_that_checkout(self):
        worktree = os.path.join(self.tmp, "project-wt")
        git(self.checkout, "worktree", "add", "-q", "-b", "wt", worktree, "upstream/main")
        git(self.checkout, "branch", "-q", "topic", "upstream/main")
        foreign = self.commit(worktree, "foreign in the worktree")
        git(self.checkout, "checkout", "-q", "main")
        status, out, _ = self.run_cmd("wt", cwd=self.checkout)
        self.assertEqual(status, 1, out)
        self.assertIn(foreign, out)
        git(worktree, "checkout", "-q", "topic")
        status, out, _ = self.run_cmd("wt", cwd=worktree)
        self.assertEqual(status, 1, out)
        self.assertIn(foreign, out)

    def test_an_accepted_tip_counts_only_in_its_checkout(self):
        git(self.lib, "checkout", "-q", "-b", "topic")
        tip = self.commit(self.lib, "the principal's honest commit in lib")
        git(self.lib, "checkout", "-q", "main")
        status, out, _ = self.run_cmd("--accept", tip, "--because", "take lib's topic", cwd=self.lib)
        self.assertEqual(status, 0, out)
        self.assertEqual(self.run_cmd("topic", cwd=self.lib)[0], 0)
        # Fetched into ~/project, the same commit is foreign there
        git(self.checkout, "remote", "add", "lib", self.lib)
        git(self.checkout, "fetch", "-q", "lib")
        self.branch("topic")
        git(self.checkout, "merge", "-q", "--allow-unrelated-histories", "-m", "merge", "lib/topic")
        status, out, _ = self.check("topic")
        self.assertEqual(status, 1, out)
        self.assertIn(tip, out)

    def test_the_note_on_the_bots_fork_is_the_checkouts_own(self):
        with open(self.record) as f:
            text = f.read()
        with open(self.record, "w") as f:
            f.write(text.replace("upstream_is_bot_fork_2=no", "upstream_is_bot_fork_2=yes"))
        _, out, _ = self.check("main")
        self.assertNotIn("bot's fork", out)
        git(self.lib, "fetch", "-q", "upstream")
        _, out, _ = self.run_cmd("upstream/main", cwd=self.lib)
        self.assertIn("bot's fork", out.splitlines()[0])


if __name__ == "__main__":
    unittest.main()
