"""Tests of the machine half, enrolment/enrol, and its step place.d/10-machine, without a VM
(change 6-enrolment-machine-half, task 1.2; the call as row I3 of d7-6-enrolment-interface has it).

The machine half runs as a program, with the arguments and standard input of row I3, from a
scratch copy of the tree. sudo is a stand-in that runs a step without root and refuses any step
outside the test's folder; it runs 10-machine with the machine's root, the user's home and the
switch to the user pointed into the test's folder. The other steps (the installs, pieces 3 and 4)
are stand-ins that record their arguments and standard input. Upstream is a scratch repository;
nothing is fetched from a network, and nothing is written outside the test's folder.
"""

import importlib.machinery
import importlib.util
import os
import pty
import shutil
import subprocess
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENROLMENT = os.path.join(REPO, "enrolment")
TOKEN = "sk-ant-oat01-SECRET-test-token_0123456789"
COMMIT = "1" * 40

GIT_ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
GIT_ENV.update(
    GIT_CONFIG_GLOBAL=os.devnull,
    GIT_CONFIG_NOSYSTEM="1",
    GIT_AUTHOR_NAME="t",
    GIT_AUTHOR_EMAIL="t@e",
    GIT_COMMITTER_NAME="t",
    GIT_COMMITTER_EMAIL="t@e",
)

STUB_STEP = """#!/bin/sh
here=$(cd "$(dirname "$0")/../../.." && pwd)
name=$(basename "$0")
printf '%s %s\\n' "$name" "$*" >> "$here/calls"
stdin=$(timeout 5 cat)
printf 'stdin of %s: [%s]\\n' "$name" "$stdin" >> "$here/calls"
echo "stand-in step $name ran"
if [ -f "$here/fail-$name" ]; then exit "$(cat "$here/fail-$name")"; fi
exit 0
"""

# sudo, for the tests: refuses a step outside the test's folder; 10-machine runs with its root,
# the user's home and the switch to the user pointed into that folder.
STUB_SUDO = """#!/usr/bin/python3 -I
import importlib.machinery, importlib.util, os, sys
TEST = {test!r}
args = sys.argv[1:]
if args[:2] != ["-n", "--"]:
    sys.exit("stub sudo: expected -n -- STEP ...")
step = os.path.realpath(args[2])
if os.path.commonpath([step, TEST]) != TEST:
    sys.exit("stub sudo: refuses a step outside the test's folder: " + step)
os.environ["SUDO_USER"] = "egg"
if os.path.basename(step) != "10-machine":
    os.execv(step, [step, *args[3:]])
loader = importlib.machinery.SourceFileLoader("step", step)
spec = importlib.util.spec_from_loader("step", loader)
m = importlib.util.module_from_spec(spec)
loader.exec_module(m)
m.ROOT = os.path.join(TEST, "root")
m.user_home = lambda user: os.path.join(TEST, "home")
m.as_user_prefix = lambda user, home: ["/usr/bin/env", "-i", "HOME=" + home, "PATH=/usr/bin:/bin",
                                       "GIT_CONFIG_NOSYSTEM=1", "LC_ALL=C", "GIT_TERMINAL_PROMPT=0"]
sys.exit(m.main(args[3:]))
"""

HARNESS = """import importlib.machinery, importlib.util, os, sys
TEST = {test!r}
path = os.path.join(TEST, "tree", "enrolment", "enrol")
loader = importlib.machinery.SourceFileLoader("enrol", path)
spec = importlib.util.spec_from_loader("enrol", loader)
m = importlib.util.module_from_spec(spec)
loader.exec_module(m)
m.SUDO = os.path.join(TEST, "bin", "sudo")
m.RECORD = os.path.join(TEST, "root", "etc", "werkstatt", "enrolment")
m.TOKEN_FILE = os.path.join(TEST, "home", ".config", "werkstatt", "claude-oauth-token")
m.GH = os.path.join(TEST, "bin", "gh")
sys.exit(m.main(sys.argv[1:]))
"""

# gh, for the tests: "auth status" reports a login while the file gh-logged-in exists
STUB_GH = """#!/bin/sh
here=$(cd "$(dirname "$0")/.." && pwd)
printf '%s\\n' "$*" >> "$here/gh-calls"
[ "$1 $2" = "auth status" ] && [ -f "$here/gh-logged-in" ] && exit 0
exit 1
"""


def git(cwd, *args, env=None):
    return (
        subprocess.run(["git", *args], cwd=cwd, env=env or GIT_ENV, capture_output=True, check=True)
        .stdout.decode()
        .strip()
    )


def load_step(name):
    path = os.path.join(ENROLMENT, "place.d", name)
    loader = importlib.machinery.SourceFileLoader(name.replace("-", "_"), path)
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def write(path, text, mode=0o644):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)
    os.chmod(path, mode)


class Enrol(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp(prefix="test-enrol-"))
        self.addCleanup(shutil.rmtree, self.tmp)
        self.tree = os.path.join(self.tmp, "tree")
        shutil.copytree(
            ENROLMENT, os.path.join(self.tree, "enrolment"), ignore=shutil.ignore_patterns("__pycache__")
        )
        place_d = os.path.join(self.tree, "enrolment", "place.d")
        for name in os.listdir(place_d):
            if name != "10-machine":
                write(os.path.join(place_d, name), STUB_STEP, 0o755)
        write(os.path.join(place_d, "20-installs"), STUB_STEP, 0o755)
        write(os.path.join(self.tmp, "bin", "sudo"), STUB_SUDO.format(test=self.tmp), 0o755)
        write(os.path.join(self.tmp, "bin", "gh"), STUB_GH, 0o755)
        write(os.path.join(self.tmp, "harness.py"), HARNESS.format(test=self.tmp))
        os.makedirs(os.path.join(self.tmp, "root"))
        self.home = os.path.join(self.tmp, "home")
        os.makedirs(self.home)
        self.upstream = os.path.join(self.tmp, "upstream")
        os.mkdir(self.upstream)
        git(self.upstream, "init", "-q", "-b", "main")
        git(self.upstream, "commit", "-q", "--allow-empty", "-m", "first")
        self.checkout = os.path.join(self.home, "upstream")
        git(self.tmp, "clone", "-q", self.upstream, self.checkout)
        self.params = os.path.join(self.tmp, "params")
        write(self.params, "bot_name=Egg Bot\nbot_email=egg@example.org\nbot_login=egg-bot\n")

    def enrol(self, *, token=None, upstream=None, checkout=None, params="default", stdin=None, extra=()):
        argv = [
            "--vm",
            "egg-1",
            "--commit",
            COMMIT,
            "--checkout",
            checkout or self.checkout,
            "--upstream",
            upstream or self.upstream,
        ]
        params = self.params if params == "default" else params
        if params:
            argv += ["--params", params]
        if token is not None:
            argv.append("--claude-token-stdin")
        argv += list(extra)
        env = {"PATH": "/usr/bin:/bin", "HOME": self.home, "LC_ALL": "C"}
        proc = subprocess.run(
            ["python3", "-I", os.path.join(self.tmp, "harness.py"), *argv],
            cwd=self.tree,
            input=None if stdin is not None else (token or "").encode(),
            stdin=stdin,
            capture_output=True,
            timeout=60,
            env=env,
        )
        self.argv = argv
        return proc.returncode, proc.stdout.decode() + proc.stderr.decode()

    def calls(self):
        try:
            with open(os.path.join(self.tmp, "calls")) as f:
                return f.read()
        except FileNotFoundError:
            return ""

    def gh_calls(self):
        try:
            with open(os.path.join(self.tmp, "gh-calls")) as f:
                return f.read()
        except FileNotFoundError:
            return ""

    def user_git(self, *args):
        env = {"HOME": self.home, "PATH": "/usr/bin:/bin", "GIT_CONFIG_NOSYSTEM": "1", "LC_ALL": "C"}
        return subprocess.run(["git", *args], env=env, capture_output=True)

    def config(self, name, repo=None):
        args = ["-C", repo, "config", name] if repo else ["config", "--global", name]
        return self.user_git(*args).stdout.decode().strip()

    @property
    def token_file(self):
        return os.path.join(self.home, ".config", "werkstatt", "claude-oauth-token")

    @property
    def own_key(self):
        return os.path.join(self.tmp, "root", "etc", "werkstatt", "own-key")

    def record(self):
        with open(os.path.join(self.tmp, "root", "etc", "werkstatt", "enrolment")) as f:
            return dict(line.rstrip("\n").split("=", 1) for line in f)

    # The steps, in the order of their names, with the values of row I3

    def test_every_step_runs_in_order_with_the_values_of_row_i3(self):
        status, out = self.enrol(token=TOKEN)
        self.assertEqual(status, 0, out)
        ran = [line.split()[0] for line in self.calls().splitlines() if not line.startswith("stdin of")]
        self.assertEqual(ran, ["20-installs", "30-claudes-home", "40-reading-helper", "50-submodules"])
        args = " ".join(self.argv)
        self.assertIn(f"30-claudes-home {args}\n", self.calls())
        for step in ("10-machine", "20-installs", "30-claudes-home", "40-reading-helper", "50-submodules"):
            self.assertIn(f"== enrolment step {step}", out)
        rec = self.record()
        self.assertEqual(
            (rec["vm"], rec["commit"], rec["upstream"], rec["checkout"]),
            ("egg-1", COMMIT, self.upstream, self.checkout),
        )
        self.assertIn("UTC", rec["enrolled"])
        self.assertEqual(rec["upstream_is_bot_fork"], "no")
        for name in ("werkstatt-incoming", "werkstatt-done"):
            self.assertTrue(os.access(os.path.join(self.tmp, "root", "usr", "local", "bin", name), os.X_OK))

    def test_each_step_says_what_it_does_as_it_starts(self):
        # Issue 46 (the principal, 2026-12-07: "It would be great if I could see what is going on since I have
        # to wait a bit"): the step's name and a few words, the installs named as the long one
        status, out = self.enrol(token=TOKEN)
        self.assertEqual(status, 0, out)
        lines = [line for line in out.splitlines() if line.startswith("== enrolment step ")]
        self.assertEqual(len(lines), 5, out)
        for line in lines:
            self.assertRegex(line, r"^== enrolment step [0-9]+-[a-z-]+: \S.{10,}$")
        self.assertRegex(out, r"== enrolment step 20-installs: [^\n]*Claude Code[^\n]*minutes")
        # Before the step's own output
        self.assertLess(
            out.index("== enrolment step 20-installs"), out.index("stand-in step 20-installs ran")
        )

    def test_a_failing_step_fails_the_enrolment_and_a_mended_run_completes(self):
        write(os.path.join(self.tmp, "fail-30-claudes-home"), "1\n")
        status, out = self.enrol(token=TOKEN)
        self.assertNotEqual(status, 0)
        self.assertIn("stopped at step 30-claudes-home", out)
        self.assertIn("Placed before it: 10-machine, 20-installs", out)
        self.assertNotIn("40-reading-helper ", self.calls())
        with open(self.own_key) as f:
            key = f.read()
        os.unlink(os.path.join(self.tmp, "fail-30-claudes-home"))
        status, out = self.enrol(token=TOKEN)
        self.assertEqual(status, 0, out)
        with open(self.own_key) as f:
            self.assertEqual(f.read(), key)
        self.assertEqual(len(os.listdir(os.path.dirname(self.token_file))), 1)

    def test_bad_arguments_place_nothing(self):
        for argv in (["--commit", "abc123"],):
            proc = subprocess.run(
                [
                    "python3",
                    "-I",
                    os.path.join(self.tmp, "harness.py"),
                    "--vm",
                    "egg-1",
                    *argv,
                    "--checkout",
                    self.checkout,
                    "--upstream",
                    self.upstream,
                ],
                capture_output=True,
                stdin=subprocess.DEVNULL,
            )
            self.assertEqual(proc.returncode, 2)

    # The bot's identity and the signing key

    def test_the_identity_and_a_signed_commit(self):
        status, out = self.enrol()
        self.assertEqual(status, 0, out)
        self.assertEqual(self.config("user.name"), "Egg Bot")
        self.assertEqual(self.config("user.email"), "egg@example.org")
        self.assertIn("egg-bot", self.config("remote.origin.url", self.checkout))
        proc = self.user_git("-C", self.checkout, "commit", "-q", "--allow-empty", "-m", "signed")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        sig = (
            self.user_git(
                "-C",
                self.checkout,
                "-c",
                f"gpg.ssh.allowedSignersFile={self.own_key}",
                "log",
                "-1",
                "--format=%G?",
            )
            .stdout.decode()
            .strip()
        )
        self.assertEqual(sig, "G")
        key = os.path.join(self.home, ".ssh", "werkstatt-signing-key")
        os.rename(key, key + ".away")
        proc = self.user_git("-C", self.checkout, "commit", "-q", "--allow-empty", "-m", "no key")
        self.assertNotEqual(proc.returncode, 0)

    def test_a_missing_parameter_is_named_and_no_identity_is_set(self):
        for missing in ("bot_name", "bot_email", "bot_login"):
            lines = {"bot_name": "Egg Bot", "bot_email": "egg@example.org", "bot_login": "egg-bot"}
            del lines[missing]
            write(self.params, "".join(f"{k}={v}\n" for k, v in lines.items()))
            status, out = self.enrol()
            self.assertNotEqual(status, 0)
            self.assertIn(missing, out)
            self.assertIn("stopped at step 10-machine", out)
            self.assertEqual(self.config("user.name"), "")
            self.assertFalse(os.path.exists(os.path.join(self.home, ".ssh")))

    # The Claude token

    def test_the_token_is_read_from_standard_input_and_appears_nowhere_else(self):
        status, out = self.enrol(token=TOKEN + "\n")
        self.assertEqual(status, 0, out)
        with open(self.token_file) as f:
            self.assertEqual(f.read(), TOKEN + "\n")
        self.assertEqual(os.stat(self.token_file).st_mode & 0o777, 0o600)
        self.assertNotIn(TOKEN, " ".join(self.argv))
        self.assertNotIn(TOKEN, out)
        self.assertNotIn(TOKEN, self.calls())
        self.assertIn("stdin of 30-claudes-home: []", self.calls())
        self.assertIn("snapshots", out)
        self.assertIn("list of tokens", out)
        for path in (".bashrc", ".profile", ".bash_profile"):
            self.assertFalse(os.path.exists(os.path.join(self.home, path)))

    def test_without_a_token_nothing_is_read_from_a_terminal(self):
        leader, follower = pty.openpty()
        self.addCleanup(os.close, leader)
        try:
            status, out = self.enrol(stdin=follower)
        finally:
            os.close(follower)
        self.assertEqual(status, 0, out)
        self.assertFalse(os.path.exists(self.token_file))
        self.assertIn("claude setup-token", out)
        self.assertIn("devvm -n egg-1 setup-dev --claude-token-file FILE", out)

    def test_an_empty_token_stores_nothing(self):
        status, out = self.enrol(token="")
        self.assertNotEqual(status, 0)
        self.assertFalse(os.path.exists(self.token_file))
        self.assertEqual(self.calls(), "")

    def test_the_last_lines_name_the_one_typed_secret_and_werkstatt_done(self):
        status, out = self.enrol(token=TOKEN)
        tail = out.strip().splitlines()[-3:]
        self.assertIn("GitHub token", " ".join(tail))
        # The walk of 2026-12-04, issue 21, point 6: the README's section; the runbook for the reasons.
        # The hallway test of 2026-12-05, point 1: the README has no step 2 of "Each machine" any more.
        self.assertIn('"Enrolling an agent machine" in Werkstatt\'s README', " ".join(tail))
        self.assertIn("token-in", " ".join(tail))
        self.assertNotIn("step 2 of", out)
        self.assertNotIn("runbook's step 4", out)
        self.assertIn("auth status --hostname github.com", self.gh_calls())
        self.assertIn("Stored the Claude token in this machine, in ", out)
        self.assertIn("one exception", " ".join(tail))
        self.assertIn("werkstatt-done", tail[-1])
        self.assertIn("in no key list", out)
        self.assertIn("unverified", out)

    def test_with_a_github_login_the_last_lines_say_nothing_of_the_token(self):
        # The hallway test of 2026-12-05, point 1: a second enrolment, after werkstatt create's token-in
        write(os.path.join(self.tmp, "gh-logged-in"), "")
        status, out = self.enrol(token=TOKEN)
        self.assertEqual(status, 0, out)
        tail = out.strip().splitlines()
        nxt = tail[tail.index("Next:") + 1 :]
        self.assertEqual(len(nxt), 1, out)
        self.assertIn("werkstatt-done", nxt[0])
        self.assertNotIn("GitHub token", " ".join(nxt))
        self.assertNotIn("one exception", " ".join(nxt))

    def test_with_a_github_login_and_no_checkout_the_next_lines_skip_the_token(self):
        write(os.path.join(self.tmp, "gh-logged-in"), "")
        missing = os.path.join(self.home, "private")
        status, out = self.enrol(checkout=missing, token=TOKEN)
        self.assertEqual(status, 3, out)
        tail = out.strip().splitlines()
        nxt = tail[tail.index("Next:") + 1 :]
        self.assertEqual(len(nxt), 2, out)
        self.assertIn(f"  1. Clone the work repository: git clone {self.upstream} {missing}", nxt[0])
        self.assertIn("  2. On the workstation, run devvm -n egg-1 setup-dev again", nxt[1])

    # A second run (E56)

    def test_a_second_run_keeps_identity_key_and_remotes_and_replaces_the_token(self):
        self.enrol(token=TOKEN)
        before = (
            self.config("user.name"),
            self.config("user.signingKey"),
            self.user_git("-C", self.checkout, "config", "--get-regexp", "^remote\\.").stdout,
        )
        with open(os.path.join(self.home, ".ssh", "werkstatt-signing-key.pub")) as f:
            pub = f.read()
        status, out = self.enrol(token=TOKEN + "-second")
        self.assertEqual(status, 0, out)
        after = (
            self.config("user.name"),
            self.config("user.signingKey"),
            self.user_git("-C", self.checkout, "config", "--get-regexp", "^remote\\.").stdout,
        )
        self.assertEqual(before, after)
        with open(os.path.join(self.home, ".ssh", "werkstatt-signing-key.pub")) as f:
            self.assertEqual(f.read(), pub)
        with open(self.token_file) as f:
            self.assertEqual(f.read(), TOKEN + "-second\n")
        self.assertEqual(os.listdir(os.path.dirname(self.token_file)), ["claude-oauth-token"])
        self.assertEqual(
            len(self.user_git("config", "--global", "--get-all", "user.name").stdout.splitlines()), 1
        )

    # The remotes

    def test_the_remotes_after_the_enrolment(self):
        status, out = self.enrol()
        self.assertEqual(status, 0, out)
        self.assertEqual(
            self.config("remote.origin.url", self.checkout), "https://github.com/egg-bot/upstream"
        )
        self.assertEqual(self.config("remote.upstream.url", self.checkout), self.upstream)
        self.assertEqual(self.config("remote.origin.gh-resolved", self.checkout), "base")
        self.assertTrue(git(self.checkout, "rev-parse", "--verify", "refs/remotes/upstream/main"))

    # Change pre-commit, Q6: in an agent machine the enrolment switches on the hooks of each checkout

    def test_the_hooks_of_a_checkout_with_githooks_are_switched_on(self):
        write(os.path.join(self.upstream, ".githooks", "pre-commit"), "#!/bin/sh\n", 0o755)
        git(self.upstream, "add", ".githooks")
        git(self.upstream, "commit", "-q", "-m", "hooks")
        git(self.checkout, "pull", "-q")
        status, out = self.enrol()
        self.assertEqual(status, 0, out)
        self.assertEqual(self.config("core.hooksPath", self.checkout), ".githooks")
        self.assertIn(f"The hooks of {self.checkout} are switched on: core.hooksPath .githooks", out)

    def test_a_checkout_without_githooks_keeps_its_hooks_as_they_are(self):
        status, out = self.enrol()
        self.assertEqual(status, 0, out)
        self.assertEqual(self.config("core.hooksPath", self.checkout), "")
        self.assertNotIn("core.hooksPath", out)

    def test_a_hooks_path_set_before_is_kept(self):
        os.makedirs(os.path.join(self.checkout, ".githooks"))
        self.user_git("-C", self.checkout, "config", "core.hooksPath", "/elsewhere")
        status, out = self.enrol()
        self.assertEqual(status, 0, out)
        self.assertEqual(self.config("core.hooksPath", self.checkout), "/elsewhere")
        self.assertIn("core.hooksPath is set already", out)

    def test_no_checkout_yet(self):
        missing = os.path.join(self.home, "private")
        status, out = self.enrol(checkout=missing, token=TOKEN)
        self.assertEqual(status, 3, out)
        self.assertIn("Skipped", out)
        self.assertIn("40-reading-helper", self.calls())
        tail = "\n".join(out.strip().splitlines()[-3:])
        self.assertIn("GitHub token", tail.splitlines()[0])
        self.assertIn(f"git clone {self.upstream} {missing}", tail.splitlines()[1])
        self.assertIn("devvm -n egg-1 setup-dev again", tail.splitlines()[2])
        self.assertEqual(self.config("user.name"), "Egg Bot")

    def test_upstream_is_the_bots_fork(self):
        fork = "https://github.com/egg-bot/project"
        write(os.path.join(self.home, ".gitconfig"), f'[url "{self.upstream}"]\n\tinsteadOf = {fork}\n')
        status, out = self.enrol(upstream=fork)
        self.assertEqual(status, 0, out)
        self.assertEqual(self.config("remote.origin.url", self.checkout), fork)
        self.assertEqual(self.config("remote.upstream.url", self.checkout), fork)
        self.assertEqual(self.record()["upstream_is_bot_fork"], "yes")
        self.assertIn("Upstream is the bot's fork", out)
        self.assertIn("rules come from the fork's default branch", out)
        self.assertIn("counts every commit on the fork as from upstream", out)

    def test_a_github_address_not_in_canonical_form_is_refused(self):
        # The review of the build, finding 1: such an address hid that upstream is the bot's fork.
        for url in (
            "https://github.com:443/egg-bot/project",
            "https://www.github.com/egg-bot/project",
            "https://github.com./egg-bot/project",
            "https://github.com//egg-bot/project",
            "https://GitHub.com/egg-bot/project",
            "ssh://git@ssh.github.com:443/egg-bot/project",
            "ssh://git@github.com:22/egg-bot/project",
            "ssh://egg@github.com/egg-bot/project",
            "ssh://github.com/egg-bot/project",
            "egg@github.com:egg-bot/project",
            "https://github.com/principal/a/../../egg-bot/project",
            "https://github.com/./egg-bot/project",
            "https://github.com/egg-bot/project/",
            "https://github.com/egg-bot/project/extra",
            "https://github.com/egg%2dbot/project",
            "https://github.com/egg-bot/project.git.git",
            "https://github.com/egg-bot/..",
            "git@github.com:/egg-bot/project",
        ):
            status, out = self.enrol(upstream=url)
            self.assertEqual(status, 1, url)
            self.assertIn("stopped at step 10-machine", out, url)
            self.assertIn("https://github.com/OWNER/REPOSITORY", out, url)
            self.assertFalse(
                os.path.exists(os.path.join(self.tmp, "root", "etc", "werkstatt", "enrolment")), url
            )

    def test_the_canonical_forms_of_the_bots_fork_are_told(self):
        machine = load_step("10-machine")
        for url in (
            "https://github.com/egg-bot/project",
            "https://github.com/egg-bot/project.git",
            "https://github.com/Egg-Bot/project",
            "git@github.com:egg-bot/project.git",
            "ssh://git@github.com/egg-bot/project",
        ):
            self.assertEqual(machine.github_address(url)[0].lower(), "egg-bot", url)
        self.assertEqual(machine.github_address("https://github.com/egg-bot/project.git")[1], "project")
        for url in (
            "https://gitlab.com/egg-bot/project",
            "/srv/git/project",
            "https://notgithub.com/a/b",
            "https://github.com.example.org/egg-bot/project",
        ):
            self.assertIsNone(machine.github_address(url), url)

    # Several repositories (change w2-several-repositories, requirement "The enrolment works per
    # repository")

    def second_repository(self, name="lib"):
        upstream = os.path.join(self.tmp, "upstreams", name)
        os.makedirs(upstream)
        git(upstream, "init", "-q", "-b", "main")
        git(upstream, "commit", "-q", "--allow-empty", "-m", f"first of {name}")
        checkout = os.path.join(self.home, name)
        git(self.tmp, "clone", "-q", upstream, checkout)
        return checkout, upstream

    def test_the_record_with_two_repositories(self):
        lib, lib_up = self.second_repository()
        status, out = self.enrol(extra=["--checkout", lib, "--upstream", lib_up])
        self.assertEqual(status, 0, out)
        rec = self.record()
        self.assertEqual(
            (rec["checkout"], rec["upstream"], rec["fork"], rec["upstream_is_bot_fork"]),
            (self.checkout, self.upstream, "https://github.com/egg-bot/upstream", "no"),
        )
        self.assertEqual(
            (rec["checkout_2"], rec["upstream_2"], rec["fork_2"], rec["upstream_is_bot_fork_2"]),
            (lib, lib_up, "https://github.com/egg-bot/lib", "no"),
        )
        self.assertNotIn("checkout_3", rec)
        with open(os.path.join(self.tmp, "root", "etc", "werkstatt", "enrolment")) as f:
            keys = [line.split("=", 1)[0] for line in f]
        self.assertEqual(keys.count("vm"), 1)
        self.assertEqual(keys.count("enrolled"), 1)
        for repo, fork, up in (
            (self.checkout, "https://github.com/egg-bot/upstream", self.upstream),
            (lib, "https://github.com/egg-bot/lib", lib_up),
        ):
            self.assertEqual(self.config("remote.origin.url", repo), fork)
            self.assertEqual(self.config("remote.upstream.url", repo), up)
            self.assertEqual(self.config("remote.origin.gh-resolved", repo), "base")
            self.assertTrue(git(repo, "rev-parse", "--verify", "refs/remotes/upstream/main"))
        # Every later step gets every pair, in the order given
        pairs = f"--checkout {self.checkout} --upstream {self.upstream} --checkout {lib} --upstream {lib_up} "
        self.assertIn(
            f"30-claudes-home --vm egg-1 --commit {COMMIT} {pairs}--params {self.params}\n", self.calls()
        )

    def test_the_record_names_where_werkstatt_came_from(self):
        # Change machine-upgrade, scenario "The source is recorded"
        with open(self.params, "a") as f:
            f.write("werkstatt_remote=https://github.com/uellue/werkstatt\nwerkstatt_ref=stable\n")
        status, out = self.enrol()
        self.assertEqual(status, 0, out)
        self.assertEqual(self.record()["werkstatt_remote"], "https://github.com/uellue/werkstatt")
        self.assertEqual(self.record()["werkstatt_ref"], "stable")
        self.assertIn("Werkstatt came from stable of https://github.com/uellue/werkstatt.", out)

    def test_a_source_of_another_form_is_left_out_of_the_record(self):
        with open(self.params, "a") as f:
            f.write("werkstatt_remote=/elsewhere/werkstatt\nwerkstatt_ref=stable\n")
        status, out = self.enrol()
        self.assertEqual(status, 0, out)
        self.assertNotIn("werkstatt_remote", self.record())
        self.assertIn("left out of the record", out)

    def test_one_repository_writes_the_record_of_w1(self):
        status, out = self.enrol()
        self.assertEqual(status, 0, out)
        self.assertEqual(
            sorted(self.record()),
            sorted(
                [
                    "vm",
                    "commit",
                    "upstream",
                    "fork",
                    "checkout",
                    "upstream_is_bot_fork",
                    "bot_login",
                    "enrolled",
                ]
            ),
        )

    def test_two_repositories_of_one_name_are_refused(self):
        other_up = os.path.join(self.tmp, "elsewhere", "upstream")
        os.makedirs(other_up)
        for extra in (
            ["--checkout", os.path.join(self.home, "Upstream"), "--upstream", other_up],
            ["--checkout", os.path.join(self.home, "other"), "--upstream", other_up],
            ["--checkout", self.checkout, "--upstream", "https://github.com/someone/else"],
        ):
            status, out = self.enrol(extra=extra)
            self.assertNotEqual(status, 0, extra)
            self.assertIn("upstream", out)
            self.assertFalse(
                os.path.exists(os.path.join(self.tmp, "root", "etc", "werkstatt", "enrolment")), extra
            )
            self.assertEqual(self.calls(), "")

    def test_a_checkout_without_its_upstream_is_refused(self):
        status, out = self.enrol(extra=["--checkout", os.path.join(self.home, "lib")])
        self.assertEqual(status, 2, out)
        self.assertIn("pair", out)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "root", "etc", "werkstatt", "enrolment")))

    def test_a_second_checkout_not_cloned_yet(self):
        _, lib_up = self.second_repository()
        missing = os.path.join(self.home, "crawler")
        status, out = self.enrol(
            extra=["--checkout", missing, "--upstream", lib_up.replace("lib", "crawler")]
        )
        self.assertEqual(status, 3, out)
        self.assertEqual(
            self.config("remote.origin.url", self.checkout), "https://github.com/egg-bot/upstream"
        )
        self.assertIn(missing, out)
        self.assertEqual(self.record()["checkout_2"], missing)

    def test_the_stand_in_sudo_refuses_a_step_outside_the_test(self):
        proc = subprocess.run(
            [os.path.join(self.tmp, "bin", "sudo"), "-n", "--", "/usr/bin/true"], capture_output=True
        )
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn(b"refuses", proc.stderr)


if __name__ == "__main__":
    unittest.main()
