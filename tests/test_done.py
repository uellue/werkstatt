"""Tests of werkstatt-done, the check that the enrolment is complete (change
6-enrolment-machine-half, requirements "One check says whether the enrolment is done" and "The
limits are said"; task 1.3).

The command is loaded as a module; its paths in the machine point into a scratch folder, HOME is a
scratch home with its own git configuration and key, and git push and gh are stubs that refuse a
path outside the test's folder.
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
COMMAND = os.path.join(REPO, "enrolment", "commands", "werkstatt-done")
UPSTREAM = "https://github.com/principal/project"
FORK = "https://github.com/egg-bot/project"
LIB_UPSTREAM = "https://github.com/principal/lib"
LIB_FORK = "https://github.com/egg-bot/lib"

GIT_ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
GIT_ENV.update(
    GIT_CONFIG_GLOBAL=os.devnull,
    GIT_CONFIG_NOSYSTEM="1",
    GIT_AUTHOR_NAME="t",
    GIT_AUTHOR_EMAIL="t@e",
    GIT_COMMITTER_NAME="t",
    GIT_COMMITTER_EMAIL="t@e",
)


def git(cwd, *args):
    return subprocess.run(
        ["git", *args], cwd=cwd, env=GIT_ENV, capture_output=True, check=True
    ).stdout.decode()


def load(path, name):
    loader = importlib.machinery.SourceFileLoader(name, path)
    spec = importlib.util.spec_from_loader(name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def write(path, text, mode=0o644):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)
    os.chmod(path, mode)


# A stand-in for git that answers only "push --dry-run" to the two URLs, as the file
# push-answers in its own folder says (URL ok|denied|network), and refuses anything else.
PUSH_STUB = r"""#!/usr/bin/python3 -I
import os, sys
here = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
with open(os.path.join(here, "push-calls"), "a") as f:
    f.write(" ".join(args) + "\n")
with open(os.path.join(here, "push-env"), "a") as f:
    f.write("GIT_TERMINAL_PROMPT=" + os.environ.get("GIT_TERMINAL_PROMPT", "unset") + "\n")
if os.path.commonpath([os.path.abspath(os.getcwd()), os.path.dirname(here)]) != os.path.dirname(here):
    sys.exit("stub git: refuses to run outside the test folder")
answers = dict(line.split() for line in open(os.path.join(here, "push-answers")))
if "push" not in args or "--dry-run" not in args:
    sys.exit("stub git: only push --dry-run")
url = next(a for a in args if a.startswith("https://"))
answer = answers.get(url, "network")
if answer == "ok":
    print("To " + url + "\n * [new branch]      HEAD -> werkstatt-done-check", file=sys.stderr)
    sys.exit(0)
if answer == "denied":
    print("remote: Permission to " + url.split("github.com/", 1)[1] + ".git denied to egg-bot.\n"
          "fatal: unable to access '" + url + "/': The requested URL returned error: 403", file=sys.stderr)
    sys.exit(128)
if answer in ("writeaccess", "writeaccess.git"):   # a token that covers the repository read-only
    shown = url + (".git" if answer == "writeaccess.git" else "/")
    print("remote: Write access to repository not granted.\n"
          "fatal: unable to access '" + shown + "': The requested URL returned error: 403", file=sys.stderr)
    sys.exit(128)
if answer == "writeaccess-otherurl":
    print("remote: Write access to repository not granted.\n"
          "fatal: unable to access 'https://github.com/someone/else/': The requested URL returned error: 403",
          file=sys.stderr)
    sys.exit(128)
if answer == "writeaccess-nofatal":
    print("remote: Write access to repository not granted.", file=sys.stderr)
    sys.exit(128)
if answer == "403only":     # an archived repository, or one behind SSO, answers so too
    print("fatal: unable to access '" + url + "/': The requested URL returned error: 403", file=sys.stderr)
    sys.exit(128)
if answer == "localdenied":
    print("error: Permission to write denied: .git/FETCH_HEAD", file=sys.stderr)
    sys.exit(128)
if answer == "hostile":
    print("fatal: \x1b[2J\x1b]0;title\x07odd ‮ answer", file=sys.stderr)
    sys.exit(128)
if answer == "otherrepo":
    print("remote: Permission to someone/else.git denied to egg-bot.\n"
          "fatal: unable to access '" + url + "/': The requested URL returned error: 403", file=sys.stderr)
    sys.exit(128)
print("fatal: unable to access '" + url + "/': Could not resolve host: github.com", file=sys.stderr)
sys.exit(128)
"""

GH_STUB = r"""#!/bin/sh
here=$(dirname "$0")
echo "$*" >> "$here/gh-calls"
[ "$1 $2" = "auth status" ] || { echo "stub gh: only auth status" >&2; exit 2; }
exit "$(cat "$here/gh-status")"
"""


class Done(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="test-done-")
        self.addCleanup(shutil.rmtree, self.tmp)
        self.home = os.path.join(self.tmp, "home")
        os.makedirs(os.path.join(self.home, ".ssh"))
        key = os.path.join(self.home, ".ssh", "werkstatt-signing")
        subprocess.run(
            ["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "egg", "-f", key],
            check=True,
            stdin=subprocess.DEVNULL,
        )
        with open(key + ".pub") as f:
            kind, blob = f.read().split()[:2]
        self.own_key = os.path.join(self.tmp, "etc", "own-key")
        write(self.own_key, f"egg@example.org {kind} {blob}\n")
        write(
            os.path.join(self.home, ".gitconfig"),
            f"[user]\n\tname = Egg Bot\n\temail = egg@example.org\n\tsigningkey = {key}.pub\n"
            "[gpg]\n\tformat = ssh\n[commit]\n\tgpgSign = true\n"
            f'[gpg "ssh"]\n\tallowedSignersFile = {self.own_key}\n',
        )
        self.key = key
        saved = dict(os.environ)
        self.addCleanup(lambda: (os.environ.clear(), os.environ.update(saved)))
        for name in [n for n in os.environ if n.startswith("GIT_") or n == "XDG_CONFIG_HOME"]:
            del os.environ[name]
        os.environ["HOME"] = self.home
        self.checkout = os.path.join(self.home, "project")
        os.mkdir(self.checkout)
        git(self.checkout, "init", "-q", "-b", "main")
        git(self.checkout, "commit", "-q", "--allow-empty", "-m", "first")
        self.record = os.path.join(self.tmp, "etc", "enrolment")
        self.write_record("no")
        self.token = os.path.join(self.home, ".config", "werkstatt", "claude-oauth-token")
        write(self.token, "sk-ant-oat01-test\n", 0o600)
        self.bin = os.path.join(self.tmp, "bin")
        os.mkdir(self.bin)
        self.stubs = os.path.join(self.tmp, "stubs")
        os.mkdir(self.stubs)
        write(os.path.join(self.stubs, "git"), PUSH_STUB, 0o755)
        write(os.path.join(self.stubs, "gh"), GH_STUB, 0o755)
        self.answers(upstream="denied", fork="ok")
        self.gh_logged_in(True)
        self.cmd = load(COMMAND, "werkstatt_done")
        self.cmd.RECORD = self.record
        self.cmd.OWN_KEY = self.own_key
        self.cmd.TOKEN_FILE = self.token
        self.cmd.ROOT_UID = os.getuid()
        self.cmd.PUSH_GIT = os.path.join(self.stubs, "git")
        self.cmd.GH = os.path.join(self.stubs, "gh")
        self.cmd.COMMANDS = {}
        for name in ("werkstatt-incoming", "werkstatt-done", "claude"):
            path = os.path.join(self.bin, name)
            write(path, "#!/bin/sh\n", 0o755)
            self.cmd.COMMANDS[name] = path

    def write_record(self, bot_fork):
        upstream = FORK if bot_fork == "yes" else UPSTREAM
        write(
            self.record,
            f"vm=egg-1\ncommit={'1' * 40}\nupstream={upstream}\nfork={FORK}\n"
            f"checkout={self.checkout}\nupstream_is_bot_fork={bot_fork}\n"
            "enrolled=2026-12-03 10:00 UTC\n",
        )

    def answers(self, upstream, fork):
        write(os.path.join(self.stubs, "push-answers"), f"{UPSTREAM} {upstream}\n{FORK} {fork}\n")

    def gh_logged_in(self, yes):
        write(os.path.join(self.stubs, "gh-status"), "0\n" if yes else "1\n")

    def run_cmd(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            status = self.cmd.main([])
        return status, out.getvalue()

    def line(self, out, start):
        found = [line for line in out.splitlines() if start in line]
        self.assertTrue(found, f"no line with {start!r} in:\n{out}")
        return found[0]

    def test_everything_in_place_passes(self):
        status, out = self.run_cmd()
        self.assertEqual(status, 0, out)
        for item in (
            "the enrolment record",
            "the bot's identity",
            "a signed test commit",
            "the Claude token",
            "werkstatt-incoming",
            "a push to upstream",
            "a push to the fork",
        ):
            self.assertTrue(self.line(out, item).startswith("passed"), self.line(out, item))
        self.assertIn("Egg Bot <egg@example.org>", out)
        self.assertNotIn("sk-ant-oat01-test", out)

    def test_the_reach_of_the_token_e55(self):
        status, out = self.run_cmd()
        self.assertIn("refused", self.line(out, "a push to upstream"))
        # The walk of 2026-12-04, issue 21, point 5: GitHub's own line that made it count
        self.assertIn(
            "GitHub said: remote: Permission to principal/project.git denied to egg-bot.",
            self.line(out, "a push to upstream"),
        )
        with open(os.path.join(self.stubs, "push-calls")) as f:
            calls = f.read()
        self.assertIn(UPSTREAM, calls)
        self.assertIn(FORK, calls)
        self.assertEqual(calls.count("--dry-run"), 2, calls)

    def test_an_accepted_push_to_upstream_fails(self):
        self.answers(upstream="ok", fork="ok")
        status, out = self.run_cmd()
        self.assertNotEqual(status, 0)
        self.assertTrue(self.line(out, "a push to upstream").startswith("FAILED"))

    def test_a_refused_push_to_the_fork_fails(self):
        self.answers(upstream="denied", fork="denied")
        status, out = self.run_cmd()
        self.assertNotEqual(status, 0)
        self.assertTrue(self.line(out, "a push to the fork").startswith("FAILED"))

    def test_the_real_list_of_commands_is_what_the_steps_place(self):
        # The review of the build, finding 6: the list is replaced in the other tests.
        real = load(COMMAND, "werkstatt_done_real").COMMANDS
        place_d = os.path.join(REPO, "enrolment", "place.d")
        placed = {}
        for step, table in (
            ("10-machine", "COMMANDS"),
            ("30-claudes-home", "COMMANDS"),
            ("40-reading-helper", "PROGRAMS"),
        ):
            for name, rel in getattr(
                load(os.path.join(place_d, step), step.replace("-", "_")), table
            ).items():
                if rel.startswith("usr/local/bin/"):
                    placed[name] = "/" + rel
        installs = load(os.path.join(place_d, "20-installs"), "installs").read_installs(REPO)
        home_bin = os.path.join(os.path.expanduser("~"), ".local", "bin")
        installed = {
            "claude": (installs["claude"] is not None, os.path.join(home_bin, "claude")),
            "gh": (installs["gh"] == "cli.github.com", "/usr/bin/gh"),
            "openspec": (installs["npm"] == "@fission-ai/openspec", os.path.join(home_bin, "openspec")),
        }
        for name, path in real.items():
            if name in installed:
                self.assertTrue(installed[name][0], name)
                self.assertEqual(path, installed[name][1], name)
            else:
                self.assertEqual(placed.get(name), path, name)
        self.assertEqual(set(placed) - set(real), set())

    def test_only_githubs_refusal_for_upstream_itself_counts(self):
        # The review of the build, finding 3
        for answer in ("403only", "localdenied", "otherrepo", "writeaccess-otherurl", "writeaccess-nofatal"):
            self.answers(upstream=answer, fork="ok")
            status, out = self.run_cmd()
            self.assertNotEqual(status, 0, answer)
            self.assertTrue(self.line(out, "a push to upstream").startswith("FAILED"), answer)

    def test_a_read_only_token_counts_as_refused(self):
        # The principal, 2026-12-04: "We should not signal failed if the system behaved as intended
        # regarding outcome (no write access)."
        for answer in ("writeaccess", "writeaccess.git"):
            self.answers(upstream=answer, fork="ok")
            status, out = self.run_cmd()
            self.assertEqual(status, 0, out)
            line = self.line(out, "a push to upstream")
            self.assertTrue(line.startswith("passed"), line)
            self.assertIn("no write access granted to this token", line)
            self.assertIn("GitHub said: remote: Write access to repository not granted.", line)
        self.answers(upstream="denied", fork="ok")
        _, out = self.run_cmd()
        self.assertIn("permission denied to the token's account", self.line(out, "a push to upstream"))

    def test_a_network_failure_is_not_a_refusal(self):
        self.answers(upstream="network", fork="ok")
        status, out = self.run_cmd()
        self.assertNotEqual(status, 0)
        self.assertTrue(self.line(out, "a push to upstream").startswith("FAILED"))

    def test_before_the_github_token(self):
        self.gh_logged_in(False)
        status, out = self.run_cmd()
        self.assertNotEqual(status, 0)
        for item in ("a push to upstream", "a push to the fork"):
            self.assertTrue(self.line(out, item).startswith("FAILED"))
            self.assertIn("no GitHub token yet", self.line(out, item))
            # The walk of 2026-12-04, issue 21, point 6: the README, not the runbook's step; the hallway
            # test of 2026-12-05, point 1: the README's section as it is named now
            self.assertIn('"Enrolling an agent machine" in Werkstatt\'s README', self.line(out, item))
            self.assertNotIn("step 2 of", self.line(out, item))
            self.assertNotIn("runbook's step 4", self.line(out, item))
        self.assertFalse(os.path.exists(os.path.join(self.stubs, "push-calls")))

    def test_upstream_is_the_bots_fork(self):
        self.write_record("yes")
        status, out = self.run_cmd()
        self.assertEqual(status, 0, out)
        up = self.line(out, "a push to upstream")
        self.assertTrue(up.startswith("not checked"), up)
        self.assertIn("upstream is the bot's fork", out)
        self.assertIn("cannot show that its token is kept out of the principal's repository", out)
        self.assertTrue(self.line(out, "a push to the fork").startswith("passed"))

    def test_upstream_is_the_bots_fork_and_the_fork_refuses(self):
        self.write_record("yes")
        self.answers(upstream="denied", fork="denied")
        status, out = self.run_cmd()
        self.assertNotEqual(status, 0)

    def test_without_the_key_file_the_signed_commit_fails(self):
        os.rename(self.key, self.key + ".away")
        status, out = self.run_cmd()
        self.assertNotEqual(status, 0)
        self.assertTrue(self.line(out, "a signed test commit").startswith("FAILED"))

    def test_a_commit_signed_with_another_key_fails(self):
        write(
            self.own_key,
            "egg@example.org ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOtherOtherOtherOtherOtherOtherOtherOth\n",
        )
        status, out = self.run_cmd()
        self.assertNotEqual(status, 0)
        self.assertTrue(self.line(out, "a signed test commit").startswith("FAILED"))

    def test_no_token_file(self):
        os.unlink(self.token)
        status, out = self.run_cmd()
        self.assertNotEqual(status, 0)
        self.assertIn("devvm -n VM setup-dev --claude-token-file FILE", self.line(out, "the Claude token"))

    def test_a_token_file_others_can_read(self):
        os.chmod(self.token, 0o644)
        status, out = self.run_cmd()
        self.assertNotEqual(status, 0)
        self.assertTrue(self.line(out, "the Claude token").startswith("FAILED"))

    def test_no_record(self):
        os.unlink(self.record)
        status, out = self.run_cmd()
        self.assertNotEqual(status, 0)
        self.assertTrue(self.line(out, "the enrolment record").startswith("FAILED"))

    def test_a_missing_command(self):
        os.unlink(self.cmd.COMMANDS["werkstatt-incoming"])
        status, out = self.run_cmd()
        self.assertNotEqual(status, 0)
        self.assertTrue(self.line(out, "werkstatt-incoming").startswith("FAILED"))

    def test_no_identity(self):
        write(os.path.join(self.home, ".gitconfig"), "[gpg]\n\tformat = ssh\n")
        status, out = self.run_cmd()
        self.assertNotEqual(status, 0)
        self.assertTrue(self.line(out, "the bot's identity").startswith("FAILED"))

    def test_the_limits_are_said_passed_or_failed(self):
        for logged_in in (True, False):
            self.gh_logged_in(logged_in)
            _, out = self.run_cmd()
            for words in (
                "in no key list and not on the bot's account",
                "GitHub shows its commits as unverified",
                "othing was observed from the workstation",
                "the machine's own word",
                "scope and end date were set by hand",
                "checked only by the two pushes",
                "root in this machine can change",
                "not whose it is",
                # Issue 67: one token for all repositories of the bot, and what that means
                "reaches every repository of the bot",
                "can push to every fork of the bot, not only this machine's",
                # The review of f4ba78d, point 6: an upstream the bot owns is one of its repositories
                "an upstream that the bot owns is one of its repositories, and it can write there too",
            ):
                self.assertIn(words, out)

    # Tests the mutation pass of the review found missing

    def test_a_record_not_owned_by_root_fails(self):
        self.cmd.ROOT_UID = os.getuid() + 1
        status, out = self.run_cmd()
        self.assertNotEqual(status, 0)
        self.assertIn("not owned by root", self.line(out, "the enrolment record"))

    def test_an_empty_token_file_fails(self):
        write(self.token, "", 0o600)
        status, out = self.run_cmd()
        self.assertNotEqual(status, 0)
        self.assertTrue(self.line(out, "the Claude token").startswith("FAILED"))

    def test_a_command_that_is_not_executable_fails(self):
        os.chmod(self.cmd.COMMANDS["werkstatt-done"], 0o644)
        status, out = self.run_cmd()
        self.assertNotEqual(status, 0)
        self.assertTrue(self.line(out, "the command werkstatt-done").startswith("FAILED"))

    def test_the_push_uses_gh_and_no_other_credential_helper_and_never_asks(self):
        self.run_cmd()
        with open(os.path.join(self.stubs, "push-calls")) as f:
            calls = f.read().splitlines()
        for call in calls:
            self.assertIn(
                f"-c credential.helper= -c credential.helper=!{self.cmd.GH} auth git-credential push", call
            )
        with open(os.path.join(self.stubs, "push-env")) as f:
            self.assertEqual(set(f.read().split()), {"GIT_TERMINAL_PROMPT=0"})

    def test_the_output_is_printable(self):
        self.answers(upstream="hostile", fork="hostile")
        status, out = self.run_cmd()
        self.assertNotEqual(status, 0)
        self.assertTrue(all(c == "\n" or " " <= c <= "~" for c in out), repr(out))

    def test_the_test_commit_leaves_nothing_in_the_checkout(self):
        before = git(self.checkout, "rev-parse", "HEAD")
        self.run_cmd()
        self.assertEqual(git(self.checkout, "rev-parse", "HEAD"), before)
        self.assertEqual(git(self.checkout, "status", "--porcelain"), "")

    # Several repositories (change w2-several-repositories, requirement "werkstatt-done and
    # werkstatt-claude cover every checkout")

    def two_repositories(self, lib_upstream="denied", lib_fork="ok"):
        self.lib = os.path.join(self.home, "lib")
        os.mkdir(self.lib)
        git(self.lib, "init", "-q", "-b", "main")
        git(self.lib, "commit", "-q", "--allow-empty", "-m", "first of lib")
        with open(self.record, "a") as f:
            f.write(
                f"upstream_2={LIB_UPSTREAM}\nfork_2={LIB_FORK}\ncheckout_2={self.lib}\n"
                "upstream_is_bot_fork_2=no\n"
            )
        with open(os.path.join(self.stubs, "push-answers"), "a") as f:
            f.write(f"{LIB_UPSTREAM} {lib_upstream}\n{LIB_FORK} {lib_fork}\n")

    def test_a_pair_of_pushes_per_checkout(self):
        self.two_repositories()
        status, out = self.run_cmd()
        self.assertEqual(status, 0, out)
        for checkout in (self.checkout, self.lib):
            self.assertTrue(self.line(out, f"a push to upstream ({checkout})").startswith("passed"), out)
            self.assertTrue(self.line(out, f"a push to the fork ({checkout})").startswith("passed"), out)
        self.assertIn(
            "Permission to principal/lib.git denied", self.line(out, f"a push to upstream ({self.lib})")
        )
        self.assertEqual(sum(1 for line in out.splitlines() if "the enrolment record" in line), 1)
        self.assertEqual(sum(1 for line in out.splitlines() if "the Claude token" in line), 1)

    def test_the_token_does_not_reach_the_second_fork_e55(self):
        self.two_repositories(lib_fork="denied")
        status, out = self.run_cmd()
        self.assertEqual(status, 1, out)
        line = self.line(out, f"a push to the fork ({self.lib})")
        self.assertTrue(line.startswith("FAILED"), line)
        self.assertIn(LIB_FORK, line)
        self.assertTrue(self.line(out, f"a push to the fork ({self.checkout})").startswith("passed"), out)

    def test_a_second_checkout_that_is_missing_fails_its_pushes(self):
        self.two_repositories()
        shutil.rmtree(self.lib)
        status, out = self.run_cmd()
        self.assertEqual(status, 1, out)
        self.assertIn(f"no checkout at {self.lib}", self.line(out, f"a push to the fork ({self.lib})"))


if __name__ == "__main__":
    unittest.main()
