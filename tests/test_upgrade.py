"""Tests of werkstatt-upgrade, the move of an agent machine to the newer release from inside it (change
machine-upgrade, uellue-bot/werkstatt#94), without a VM and without a network.

The command runs as a program with its paths pointed into the test's folder: the machine's root, devvm's
folder of the enrolment, the record. Werkstatt's repository is a scratch repository whose tree holds a
stand-in machine half, enrolment/enrol, that places the instruction lines, the settings template and the
commands of its tree into the scratch root and writes the record, as the real steps do (that the real
steps replace what they placed is tested in test_claudes_home.py, "placed again", and test_enrol.py).
sudo is a stand-in that runs the command without root and refuses a path outside the test's folder;
claude and werkstatt-loaded are stand-ins that record their calls.
"""

import fcntl
import importlib.machinery
import importlib.util
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COMMAND = os.path.join(REPO, "enrolment", "commands", "werkstatt-upgrade")
REMOTE = "https://github.com/uellue/werkstatt"
# The real placing step that builds the instruction text: what is shown is built with the enrolled tree's
BUILDER = "enrolment/place.d/30-claudes-home"
with open(os.path.join(REPO, BUILDER)) as _f:
    BUILDER_TEXT = _f.read()
PIN = "repository=https://github.com/uellue/skills\ncommit={}\npath=plugins/kaizen/references/standing-instructions.md\n"

GIT_ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
GIT_ENV.update(
    GIT_CONFIG_GLOBAL=os.devnull,
    GIT_CONFIG_NOSYSTEM="1",
    GIT_AUTHOR_NAME="t",
    GIT_AUTHOR_EMAIL="t@e",
    GIT_COMMITTER_NAME="t",
    GIT_COMMITTER_EMAIL="t@e",
)

# The machine half of the scratch tree: places what its tree holds, as 10-machine, 30-claudes-home and
# 40-reading-helper place theirs, and writes the record with the commit it was given
STUB_ENROL = """#!/usr/bin/python3 -I
import os, sys
root, tree = os.environ["TEST_ROOT"], os.getcwd()
args = sys.argv[1:]
with open(os.environ["TEST_CALLS"], "a") as f:
    f.write("enrol " + " ".join(args) + "\\n")
commit = args[args.index("--commit") + 1]
def put(rel, data, mode=0o644):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(data)
    os.chmod(path, mode)
src = os.path.join(tree, "enrolment", "instructions.d")
put("etc/claude-code/CLAUDE.md", "".join(open(os.path.join(src, n)).read() for n in sorted(os.listdir(src))))
put("etc/claude-code/managed-settings.json", open(os.path.join(tree, "enrolment", "claudes-home", "managed-settings.json")).read())
for name in sorted(os.listdir(os.path.join(tree, "enrolment", "commands"))):
    put("usr/local/bin/" + name, open(os.path.join(tree, "enrolment", "commands", name)).read(), 0o755)
record = os.path.join(root, "etc/werkstatt/enrolment")
lines = [l for l in open(record).read().splitlines() if not l.startswith("commit=")]
put("etc/werkstatt/enrolment", "commit=" + commit + "\\n" + "\\n".join(lines) + "\\n")
with open(os.environ["TEST_CALLS"], "a") as f:
    f.write("step-env LEAK=" +os.environ.get("LEAK", "-") + " PATH=" + os.environ.get("PATH", "-") + "\\n")
if os.environ.get("TEST_ENROL_STARTED"):  # a long step, for a run to be interrupted in
    import signal, time
    def got(signum, frame):
        with open(os.environ["TEST_CALLS"], "a") as f:
            f.write("enrol got signal %d\\n" % signum)
        time.sleep(0.5)  # a step that takes a moment to end, as one under sudo does
        with open(os.environ["TEST_CALLS"], "a") as f:
            f.write("enrol ended\\n")
        sys.exit(128 + signum)
    signal.signal(signal.SIGTERM, got)
    signal.signal(signal.SIGHUP, got)
    open(os.environ["TEST_ENROL_STARTED"], "w").close()
    time.sleep(60)
sys.exit(int(os.environ.get("TEST_ENROL_STATUS", "0")))
"""

STUB_SUDO = """#!/usr/bin/python3 -I
import os, sys
TEST = {test!r}
args = sys.argv[1:]
if args[:2] != ["-n", "--"]:
    sys.exit("stub sudo: expected -n -- COMMAND")
for a in args[2:]:
    if a.startswith("/") and a not in ("/bin/true", "/bin/sh", "/bin/rm") and os.path.commonpath([a, TEST]) != TEST:
        sys.exit("stub sudo: refuses a path outside the test's folder: " + a)
with open(os.path.join(TEST, "calls"), "a") as f:
    f.write("sudo " + " ".join(a for a in args[2:] if "\\n" not in a) + "\\n")
os.execv(args[2], args[2:])
"""

STUB_RECORDER = """#!/bin/sh
echo "{name} $*" >> {calls}
echo "{name} said: $*"
[ -z "$TEST_CLAUDE_FAIL" ]
"""

HARNESS = """import importlib.machinery, importlib.util, os, sys
TEST = {test!r}
loader = importlib.machinery.SourceFileLoader("upgrade", {command!r})
spec = importlib.util.spec_from_loader("upgrade", loader)
m = importlib.util.module_from_spec(spec)
loader.exec_module(m)
m.ROOT = os.path.join(TEST, "root")
m.RECORD = os.path.join(TEST, "root", "etc", "werkstatt", "enrolment")
m.ENROL_DIR = os.path.join(TEST, "root", "var", "lib", "devvm", "enrolment")
m.PARAMS = os.path.join(m.ENROL_DIR, "params")
m.PENDING = os.path.join(m.ENROL_DIR, "upgrade-pending")
m.SUDO = os.path.join(TEST, "bin", "sudo")
m.CLAUDE = os.path.join(TEST, "bin", "claude")
m.LOADED = os.path.join(TEST, "bin", "werkstatt-loaded")
m.PROTOCOLS = ["-c", "protocol.allow=never", "-c", "protocol.file.allow=always"]
m.fetch_url = lambda remote: os.path.join(TEST, "upstream") if remote == {remote!r} else remote
# The steps' environment: the stand-ins read these; the network fetches of what is shown are stand-ins
m.ENROL_KEEP = m.ENROL_KEEP + ["TEST_ROOT", "TEST_CALLS", "TEST_ENROL_STATUS", "TEST_ENROL_STARTED", "TEST_CLAUDE_FAIL"]
def fetch_rules(builder, url, scratch):
    if os.environ.get("TEST_RULES_FAIL"):
        raise builder.Refused("upstream's CLAUDE.md could not be fetched")
    return ("c" * 40, "d" * 40, "- RULE LINE OF " + url + "\\n")
m.fetch_rules = fetch_rules
m.fetch_kaizen = lambda builder, pin, scratch: "- KAIZEN LINE " + pin["commit"]
fetch = m.Repo.fetch
def logged_fetch(self):
    with open(os.path.join(TEST, "calls"), "a") as f:
        f.write("fetch\\n")
    return fetch(self)
m.Repo.fetch = logged_fetch
if "TEST_ANSWER" in os.environ:
    m.interactive = lambda: True
    m.read_answer = lambda: os.environ["TEST_ANSWER"]
sys.exit(m.main(sys.argv[1:]))
"""


def git(cwd, *args):
    return (
        subprocess.run(["git", *args], cwd=cwd, env=GIT_ENV, capture_output=True, check=True)
        .stdout.decode()
        .strip()
    )


def load(path, name):
    sys.dont_write_bytecode = True
    loader = importlib.machinery.SourceFileLoader(name, path)
    spec = importlib.util.spec_from_loader(name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


class Upgrade(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp(prefix="test-upgrade-"))
        self.addCleanup(shutil.rmtree, self.tmp)
        self.root = os.path.join(self.tmp, "root")
        self.calls = os.path.join(self.tmp, "calls")
        bin_dir = os.path.join(self.tmp, "bin")
        os.makedirs(bin_dir)
        for name, text in (
            ("sudo", STUB_SUDO.format(test=self.tmp)),
            ("claude", STUB_RECORDER.format(name="claude", calls=self.calls)),
            ("werkstatt-loaded", STUB_RECORDER.format(name="werkstatt-loaded", calls=self.calls)),
        ):
            with open(os.path.join(bin_dir, name), "w") as f:
                f.write(text)
            os.chmod(os.path.join(bin_dir, name), 0o755)
        self.upstream = os.path.join(self.tmp, "upstream")
        os.makedirs(self.upstream)
        git(self.upstream, "init", "-q", "-b", "stable")
        # The first release: two commands, the second of which the later one drops; two plugins
        self.first = self.commit(
            {
                "enrolment/enrol": (STUB_ENROL, 0o755),
                "enrolment/instructions.d/10-werkstatt.md": "- FIRST LINE\n",
                "enrolment/claudes-home/managed-settings.json": '{"first": true}\n',
                "enrolment/commands/werkstatt-done": "#!/bin/sh\necho done\n",
                "enrolment/commands/werkstatt-old": "#!/bin/sh\necho old\n",
                "enrolment/placed": "# list\n/etc/claude-code/CLAUDE.md\n/etc/claude-code/managed-settings.json\n"
                "/etc/werkstatt/enrolment\n/usr/local/bin/werkstatt-done\n/usr/local/bin/werkstatt-old\n",
                "enrolment/installs": "plugin=uellue https://github.com/uellue/skills.git kaizen.pin kaizen\n"
                "plugin=other https://github.com/o/p.git " + "a" * 40 + " oldplugin\n",
                "enrolment/kaizen.pin": PIN.format("1" * 40),
                "enrolment/claudes-home/werkstatt-session-start": "#!/bin/sh\necho FIRST HELLO\n",
                "enrolment/keys/apt.gpg": "first key\n",
                BUILDER: (BUILDER_TEXT, 0o755),
            },
            "first release",
        )
        self.record(self.first)
        os.makedirs(os.path.join(self.root, "var", "lib", "devvm", "enrolment"))
        with open(os.path.join(self.root, "var", "lib", "devvm", "enrolment", "params"), "w") as f:
            f.write(
                "bot_login=egg-bot\nwerkstatt_remote=https://github.com/uellue/werkstatt\nwerkstatt_ref=stable\n"
            )
        # Enrolled at the first commit, as devvm's setup-dev runs it
        self.run_enrol(self.first)
        self.later = self.commit(
            {
                "enrolment/instructions.d/10-werkstatt.md": "- LATER LINE\n",
                "enrolment/claudes-home/managed-settings.json": '{"later": true}\n',
                "enrolment/commands/werkstatt-old": None,
                "enrolment/commands/werkstatt-new": "#!/bin/sh\necho new\n",
                "enrolment/placed": "/etc/claude-code/CLAUDE.md\n/etc/claude-code/managed-settings.json\n"
                "/etc/werkstatt/enrolment\n/usr/local/bin/werkstatt-done\n/usr/local/bin/werkstatt-new\n",
                "enrolment/installs": "plugin=uellue https://github.com/uellue/skills.git kaizen.pin kaizen\n",
                "enrolment/kaizen.pin": PIN.format("2" * 40),
                "enrolment/claudes-home/werkstatt-session-start": "#!/bin/sh\necho LATER HELLO\n",
                "enrolment/keys/apt.gpg": "later key\n",
            },
            "later release",
        )

    def commit(self, files, message):
        for rel, content in files.items():
            path = os.path.join(self.upstream, rel)
            if content is None:
                os.unlink(path)
                continue
            text, mode = content if isinstance(content, tuple) else (content, 0o644)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as f:
                f.write(text)
            os.chmod(path, mode)
        git(self.upstream, "add", "-A")
        git(self.upstream, "commit", "-q", "-m", message)
        return git(self.upstream, "rev-parse", "HEAD")

    def record(self, commit, **lines):
        values = {
            "vm": "egg-1",
            "commit": commit,
            "upstream": "https://github.com/egg/work",
            "fork": "https://github.com/egg-bot/work",
            "checkout": "/home/egg/work",
            "upstream_is_bot_fork": "no",
            "upstream_2": "https://github.com/egg/more",
            "fork_2": "https://github.com/egg-bot/more",
            "upstream_is_bot_fork_2": "no",
            "checkout_2": "/home/egg/more",
            "werkstatt_remote": REMOTE,
            "werkstatt_ref": "stable",
            "bot_login": "egg-bot",
        }
        values.update(lines)
        os.makedirs(os.path.join(self.root, "etc", "werkstatt"), exist_ok=True)
        with open(os.path.join(self.root, "etc", "werkstatt", "enrolment"), "w") as f:
            f.write("".join(f"{k}={v}\n" for k, v in values.items() if v is not None))

    def env(self, **more):
        env = {"PATH": "/usr/bin:/bin", "HOME": os.path.join(self.tmp, "home"), "LC_ALL": "C"}
        env.update(TEST_ROOT=self.root, TEST_CALLS=self.calls, **more)
        return env

    def run_enrol(self, commit):
        tree = os.path.join(self.tmp, "first-tree")
        os.makedirs(tree)
        subprocess.run(
            f"git -C {self.upstream} archive {commit} | tar -x -C {tree}", shell=True, check=True, env=GIT_ENV
        )
        subprocess.run(
            [os.path.join(tree, "enrolment", "enrol"), "--commit", commit],
            cwd=tree,
            env=self.env(),
            check=True,
        )

    def upgrade(self, *args, **env):
        harness = HARNESS.format(test=self.tmp, command=COMMAND, remote=REMOTE)
        proc = subprocess.run(
            [sys.executable, "-I", "-c", harness, *args],
            env=self.env(**env),
            capture_output=True,
            stdin=subprocess.DEVNULL,
            timeout=120,
        )
        return proc.returncode, proc.stdout.decode(), proc.stderr.decode()

    def read(self, rel):
        with open(os.path.join(self.root, rel)) as f:
            return f.read()

    def calls_made(self):
        try:
            with open(self.calls) as f:
                return f.read()
        except FileNotFoundError:
            return ""

    def assert_unchanged(self):
        self.assertIn("FIRST LINE", self.read("etc/claude-code/CLAUDE.md"))
        self.assertIn(f"commit={self.first}", self.read("etc/werkstatt/enrolment"))
        self.assertTrue(os.path.exists(os.path.join(self.root, "usr/local/bin/werkstatt-old")))
        self.assertEqual(self.calls_made().count("enrol "), 1)  # the first enrolment's alone

    # --- the move ---

    def test_enrolled_at_one_commit_then_at_a_later_one(self):
        # Scenario "Enrolled at one commit, then at a later one" (the issue's test)
        status, out, err = self.upgrade("--to", self.later)
        self.assertEqual(status, 0, out + err)
        self.assertEqual(self.read("etc/claude-code/CLAUDE.md"), "- LATER LINE\n")
        self.assertEqual(json.loads(self.read("etc/claude-code/managed-settings.json")), {"later": True})
        self.assertIn(f"commit={self.later}", self.read("etc/werkstatt/enrolment"))
        commands = sorted(os.listdir(os.path.join(self.root, "usr/local/bin")))
        self.assertEqual(commands, ["werkstatt-done", "werkstatt-new"])
        self.assertIn("Removed /usr/local/bin/werkstatt-old", out)
        # Nothing of the first is left that the second does not place: every file under the root is in
        # the later list, or the tree devvm's folder holds
        later_list = {
            "/" + p
            for p in (
                "etc/claude-code/CLAUDE.md",
                "etc/claude-code/managed-settings.json",
                "etc/werkstatt/enrolment",
                "usr/local/bin/werkstatt-done",
                "usr/local/bin/werkstatt-new",
            )
        }
        files = {
            "/" + os.path.relpath(os.path.join(d, n), self.root)
            for d, _, names in os.walk(self.root)
            for n in names
            if not os.path.relpath(d, self.root).startswith("var/lib/devvm")
        }
        self.assertEqual(files, later_list)
        self.assertIn(f"egg-1 moved from Werkstatt {self.first} to {self.later}", out)
        # The hallway test: how to restart a session
        self.assertIn(
            "end each Claude Code session in this machine (/exit) and start a new one with werkstatt-claude",
            out,
        )

    def test_the_machine_half_gets_the_records_values_and_no_token(self):
        status, out, err = self.upgrade("--to", self.later)
        self.assertEqual(status, 0, out + err)
        enrol = [line for line in self.calls_made().splitlines() if line.startswith("enrol ")][-1]
        params = os.path.join(self.root, "var/lib/devvm/enrolment/params")
        self.assertEqual(
            enrol,
            f"enrol --vm egg-1 --commit {self.later} --checkout /home/egg/work --upstream https://github.com/egg/work "
            f"--checkout /home/egg/more --upstream https://github.com/egg/more --params {params}",
        )
        tree = os.path.join(self.root, "var/lib/devvm/enrolment", self.later)
        self.assertTrue(os.path.isfile(os.path.join(tree, "enrolment", "enrol")))
        self.assertFalse(os.path.exists(tree + ".new"))
        self.assertNotIn("--claude-token-stdin", enrol)

    def test_a_plugin_the_later_commit_does_not_list_is_uninstalled(self):
        status, out, err = self.upgrade("--to", self.later)
        self.assertEqual(status, 0, out + err)
        calls = self.calls_made()
        self.assertIn("claude plugin uninstall oldplugin@other --scope user -y", calls)
        self.assertIn("claude plugin marketplace remove other", calls)
        self.assertNotIn("kaizen@uellue", calls)

    def test_a_sessions_files_stay_and_the_memory_is_listed(self):
        # Scenario "A session's files stay"
        memory = os.path.join(self.tmp, "home", ".claude", "projects", "-opt-werkstatt-claude-home", "memory")
        state = os.path.join(self.tmp, "home", ".local", "state", "werkstatt")
        for folder in (memory, state):
            os.makedirs(folder)
        for path in (os.path.join(memory, "MEMORY.md"), os.path.join(state, "accepted-tips")):
            with open(path, "w") as f:
                f.write("kept\n")
        status, out, err = self.upgrade("--to", self.later)
        self.assertEqual(status, 0, out + err)
        for path in (os.path.join(memory, "MEMORY.md"), os.path.join(state, "accepted-tips")):
            with open(path) as f:
                self.assertEqual(f.read(), "kept\n")
        self.assertIn("werkstatt-loaded said: --memory", out)
        self.assertIn(f"--enrol-commit {self.later}", out)

    def test_a_failing_machine_half_removes_nothing(self):
        status, out, err = self.upgrade("--to", self.later, TEST_ENROL_STATUS="1")
        self.assertEqual(status, 1)
        self.assertTrue(os.path.exists(os.path.join(self.root, "usr/local/bin/werkstatt-old")))
        self.assertIn("nothing was removed", err)
        self.assertNotIn("uninstall", self.calls_made())

    def test_a_move_that_failed_after_the_record_was_written_is_resumed(self):
        # Review, finding 1: the record names the new commit once 10-machine ran; a later step failed
        status, out, err = self.upgrade("--to", self.later, TEST_ENROL_STATUS="1")
        self.assertEqual(status, 1)
        self.assertIn(f"commit={self.later}", self.read("etc/werkstatt/enrolment"))
        status, out, err = self.upgrade("--check")
        self.assertEqual(out.splitlines(), [out.strip()])  # one line (review B, S6)
        self.assertIn("was not finished", out)
        self.assertIn(f"werkstatt-upgrade --to {self.later} takes it up again", out)
        status, out, err = self.upgrade("--to", self.later)
        self.assertEqual(status, 0, out + err)
        self.assertIn("is taken up again", out)
        self.assertFalse(os.path.exists(os.path.join(self.root, "usr/local/bin/werkstatt-old")))
        self.assertIn("claude plugin uninstall oldplugin@other", self.calls_made())
        self.assertFalse(os.path.exists(os.path.join(self.root, "var/lib/devvm/enrolment/upgrade-pending")))
        self.assertIn("at the release", self.upgrade("--check")[1])

    def test_a_run_ended_by_a_signal_leaves_no_scratch_repository_and_is_resumed(self):
        # The trial in a machine (task 2.8): a run ended with SIGTERM left /tmp/werkstatt-upgrade-*
        scratch = os.path.join(self.tmp, "scratch")
        os.makedirs(scratch)
        started = os.path.join(self.tmp, "started")
        harness = HARNESS.format(test=self.tmp, command=COMMAND, remote=REMOTE)
        for sig in (signal.SIGTERM, signal.SIGHUP):
            with self.subTest(signal=sig.name):
                run = subprocess.Popen(
                    [sys.executable, "-I", "-c", harness, "--to", self.later],
                    env=self.env(TMPDIR=scratch, TEST_ENROL_STARTED=started),
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )
                for _ in range(200):
                    if os.path.exists(started) or run.poll() is not None:
                        break
                    time.sleep(0.05)
                self.assertTrue(os.path.exists(started))
                # To the command alone (review B, S2): the step gets the signal, and the command ends
                # only after the step has ended, holding the lock until then
                os.kill(run.pid, sig)
                self.assertEqual(run.wait(timeout=30), 128 + sig)
                calls = self.calls_made()
                self.assertIn(f"enrol got signal {int(sig)}\nenrol ended\n", calls)
                os.unlink(started)
                self.assertEqual(os.listdir(scratch), [])
        status, out, err = self.upgrade("--to", self.later)
        self.assertEqual(status, 0, out + err)
        self.assertIn("is taken up again", out)

    def test_a_skipped_step_ends_with_status_3_and_the_move_is_done(self):
        status, out, err = self.upgrade("--to", self.later, TEST_ENROL_STATUS="3")
        self.assertEqual(status, 3, out + err)
        self.assertIn("A step was skipped for want of a checkout", out)
        self.assertIn("Removed /usr/local/bin/werkstatt-old", out)
        self.assertFalse(os.path.exists(os.path.join(self.root, "var/lib/devvm/enrolment/upgrade-pending")))

    def test_an_uninstall_that_fails_is_not_said_done(self):
        status, out, err = self.upgrade("--to", self.later, TEST_CLAUDE_FAIL="1")
        self.assertEqual(status, 1, out + err)
        self.assertNotIn("Uninstalled the plugin", out)
        self.assertIn("Not done: claude plugin uninstall oldplugin@other", out)
        self.assertTrue(os.path.exists(os.path.join(self.root, "var/lib/devvm/enrolment/upgrade-pending")))

    def test_the_steps_get_a_clean_environment(self):
        # Review B, N2: the caller's environment does not reach the enrolment
        status, out, err = self.upgrade("--to", self.later, LEAK="1")
        self.assertEqual(status, 0, out + err)
        self.assertIn("step-env LEAK=- PATH=/usr/local/bin:/usr/bin:/bin", self.calls_made())

    def test_stable_gone_back_after_a_failed_move(self):
        # Review B, S6: the record names the new commit, stable is back at the old one
        status, out, err = self.upgrade("--to", self.later, TEST_ENROL_STATUS="1")
        self.assertEqual(status, 1)
        git(self.upstream, "reset", "-q", "--hard", self.first)
        status, out, err = self.upgrade("--check")
        self.assertEqual(status, 0, err)
        self.assertEqual(len(out.splitlines()), 1, out)
        self.assertIn("was not finished", out)
        self.assertIn(f"does not contain egg-1's commit {self.later}", out)
        self.assertNotIn("at the release", out)
        status, out, err = self.upgrade("--to", self.first)
        self.assertEqual(status, 1)
        self.assertIn(f"devvm -n egg-1 setup-dev --enrol-commit {self.first}", err)
        self.assertEqual(self.calls_made().count("enrol --vm"), 1)  # the failed one alone

    def test_a_plugin_line_that_is_not_a_name_is_refused(self):
        git(self.upstream, "checkout", "-q", "--detach", self.first)
        bad = self.commit(
            {"enrolment/installs": "plugin=-x https://github.com/o/p.git " + "a" * 40 + " \x1b[2Jp\n"}, "bad"
        )
        git(self.upstream, "branch", "-f", "stable", bad)
        git(self.upstream, "checkout", "-q", "stable")
        self.record(bad)
        later = self.commit({"enrolment/installs": ""}, "later")
        status, out, err = self.upgrade("--to", later)
        self.assertEqual(status, 2)
        self.assertIn("not a name", err)
        self.assertNotIn("\x1b", out + err)
        self.assertNotIn("claude plugin", self.calls_made())

    def test_a_fetch_that_fails(self):
        shutil.rmtree(self.upstream)
        status, out, err = self.upgrade("--check")
        self.assertEqual(status, 2)
        self.assertIn("Could not read stable", err)
        status, out, err = self.upgrade("--to", self.later)
        self.assertEqual(status, 2)
        self.assertIn("Could not fetch stable", err)

    def test_on_a_terminal_a_typed_yes_moves_it(self):
        status, out, err = self.upgrade(TEST_ANSWER="yes")
        self.assertEqual(status, 0, out + err)
        self.assertIn(f"Move egg-1 to {self.later}?", out)
        self.assertIn(f"commit={self.later}", self.read("etc/werkstatt/enrolment"))

    def test_on_a_terminal_another_answer_changes_nothing(self):
        status, out, err = self.upgrade(TEST_ANSWER="y")
        self.assertEqual(status, 1)
        self.assert_unchanged()

    # --- what is shown ---

    def test_shown_without_a_terminal(self):
        # Scenario "Shown without a terminal"
        status, out, err = self.upgrade()
        self.assertEqual(status, 0, out + err)
        self.assertIn("-- FIRST LINE", out)
        self.assertIn("+- LATER LINE", out)
        self.assertIn('+{"later": true}', out)
        self.assertIn("-plugin=other https://github.com/o/p.git", out)
        self.assertIn("later release", out)
        self.assertIn("enrolment/commands/werkstatt-old", out)
        self.assertIn("  /usr/local/bin/werkstatt-old", out)
        self.assertIn("  the plugin oldplugin@other", out)
        self.assertEqual(out.strip().splitlines()[-1], f"werkstatt-upgrade --to {self.later}")
        # The hallway test: the escapes and the date's placeholder are explained once
        self.assertEqual(out.count("shown escaped on purpose"), 1)
        self.assertTrue(out.startswith("Every character outside printable ASCII is shown escaped on purpose"))
        self.assertEqual(out.count("DATE-OF-THE-MOVE stands for"), 1)
        self.assert_unchanged()

    def test_what_is_shown_is_printable(self):
        self.later = self.commit(
            {"enrolment/instructions.d/10-werkstatt.md": "- LINE \x1b[2J\x07\n"}, "escape"
        )
        status, out, err = self.upgrade()
        self.assertEqual(status, 0, out + err)
        self.assertNotIn("\x1b", out)
        self.assertIn("\\x1b[2J\\x07", out)

    def test_nothing_that_changes_is_hidden(self):
        # Reviews A and B, blocking: no cut line, no line limit; the text as built, with the standing
        # instructions at each pin; the SessionStart hook; every other changed file by name, keys included
        long_old = "- LONG " + "x" * 400 + " END-OLD\n"
        long_new = "- LONG " + "x" * 400 + " END-NEW\n"
        many = "".join(f"- MANY {n}\n" for n in range(600))
        git(self.upstream, "checkout", "-q", "--detach", self.first)
        base = self.commit({"enrolment/instructions.d/10-werkstatt.md": "- FIRST LINE\n" + long_old}, "base")
        git(self.upstream, "branch", "-f", "stable", base)
        git(self.upstream, "checkout", "-q", "stable")
        self.record(base)
        later = self.commit(
            {
                "enrolment/instructions.d/10-werkstatt.md": "- FIRST LINE\n"
                + long_new
                + many
                + "- LAST  ā\n",
                "enrolment/kaizen.pin": PIN.format("2" * 40),
                "enrolment/claudes-home/werkstatt-session-start": "#!/bin/sh\necho LATER HELLO\n",
                "enrolment/keys/apt.gpg": "later key\n",
            },
            "later",
        )
        status, out, err = self.upgrade()
        self.assertEqual(status, 0, out + err)
        self.assertIn("END-OLD", out)
        self.assertIn("+- LONG " + "x" * 400 + " END-NEW", out)
        self.assertIn("+- MANY 599", out)
        self.assertIn("+- LAST \\u2028\\u0101", out)
        self.assertNotIn("?", out.split("LAST", 1)[1].splitlines()[0])
        self.assertIn("as built from " + later, out)
        self.assertIn("-- KAIZEN LINE " + "1" * 40, out)
        self.assertIn("+- KAIZEN LINE " + "2" * 40, out)
        self.assertIn("+echo LATER HELLO", out)
        self.assertIn("M\tenrolment/keys/apt.gpg", out)
        self.assertEqual(out.strip().splitlines()[-1], f"werkstatt-upgrade --to {later}")

    def test_a_text_that_cannot_be_built_offers_no_move(self):
        status, out, err = self.upgrade(TEST_RULES_FAIL="1")
        self.assertEqual(status, 2)
        self.assertIn("Could not build the instruction text to show", err)
        self.assertNotIn("werkstatt-upgrade --to", out)
        status, out, err = self.upgrade("--to", self.later, TEST_RULES_FAIL="1")
        self.assertEqual(status, 2)
        self.assert_unchanged()

    def test_an_enrolled_commit_without_a_list_removes_no_file(self):
        git(self.upstream, "checkout", "-q", "--detach", self.first)
        older = self.commit({"enrolment/placed": None}, "no list")
        git(self.upstream, "branch", "-f", "stable", older)
        git(self.upstream, "checkout", "-q", "stable")
        self.record(older)
        later = self.commit({"enrolment/instructions.d/10-werkstatt.md": "- LATER LINE\n"}, "later")
        status, out, err = self.upgrade("--to", later)
        self.assertEqual(status, 0, out + err)
        self.assertIn("has no list of the files it placed", out)
        self.assertTrue(os.path.exists(os.path.join(self.root, "usr/local/bin/werkstatt-old")))

    # --- the refusals ---

    def test_a_remote_as_argument_is_refused(self):
        # The guard's harmless input (proposal): a remote, a branch or a ref given changes nothing
        for args in (
            ["https://github.com/uellue-bot/werkstatt"],
            ["--remote", "https://github.com/uellue-bot/werkstatt"],
            ["--branch", "main"],
            ["main"],
            ["--to", self.later, "--remote", "x"],
            ["--to", "abc123"],
        ):
            status, out, err = self.upgrade(*args)
            self.assertEqual(status, 2, args)
            self.assertEqual(out, "", args)
        self.assertIn("takes no remote, branch or commit of its own", self.upgrade("--branch", "main")[2])
        self.assert_unchanged()

    def test_not_a_fast_forward_is_refused(self):
        # Scenario "Not a fast-forward"
        git(self.upstream, "checkout", "-q", "--orphan", "other")
        git(self.upstream, "rm", "-rq", "--cached", ".")
        sideways = self.commit({"README": "x\n"}, "sideways")
        git(self.upstream, "branch", "-f", "stable", sideways)
        status, out, err = self.upgrade("--to", sideways)
        self.assertEqual(status, 1)
        self.assertIn(f"does not contain egg-1's commit {self.first}", err)
        self.assertIn("moved back or rewritten, or the machine was enrolled from a commit", err)
        self.assert_unchanged()
        status, out, err = self.upgrade()
        self.assertEqual(status, 1)
        status, out, err = self.upgrade("--check")
        self.assertEqual(status, 0)
        self.assertIn("does not contain", out)

    def test_no_enrolment_record_is_refused(self):
        # Scenario "No enrolment record"
        os.unlink(os.path.join(self.root, "etc/werkstatt/enrolment"))
        status, out, err = self.upgrade()
        self.assertEqual(status, 2)
        self.assertIn("no enrolment record", err)
        self.assertNotIn("enrol --vm", self.calls_made())

    def test_a_record_without_the_source_names_the_workstations_command(self):
        self.record(self.first, werkstatt_remote=None, werkstatt_ref=None)
        status, out, err = self.upgrade("--check")
        self.assertEqual(status, 2)
        self.assertIn("devvm -n egg-1 setup-dev --enrol-commit", err)

    def test_another_ref_than_stable_is_refused(self):
        self.record(self.first, werkstatt_ref="main")
        status, out, err = self.upgrade()
        self.assertEqual(status, 2)
        self.assertIn("follows only stable", err)
        self.assert_unchanged()

    def test_the_bots_own_remote_is_refused(self):
        self.record(self.first, werkstatt_remote="https://github.com/egg-bot/werkstatt")
        status, out, err = self.upgrade()
        self.assertEqual(status, 2)
        self.assertIn("a repository of the bot", err)

    def test_a_record_without_bot_login_is_refused(self):
        # Review A: without bot_login the refusal of the bot's own remote could not fire
        self.record(self.first, bot_login=None)
        status, out, err = self.upgrade("--check")
        self.assertEqual(status, 2)
        self.assertIn("names no bot_login", err)
        self.assertNotIn("fetch", self.calls_made())

    def test_to_a_commit_that_is_no_longer_the_tip(self):
        # Scenario "stable moved after it was shown": the new tip's changes are shown (review A)
        newest = self.commit({"enrolment/instructions.d/10-werkstatt.md": "- NEWEST\n"}, "newest")
        status, out, err = self.upgrade("--to", self.later)
        self.assertEqual(status, 1)
        self.assertIn("+- NEWEST", out)
        # The hallway test: refused first and last, each time with the command to run after the yes
        refusal = err.splitlines()
        self.assertEqual(len(refusal), 2, err)
        self.assertEqual(refusal[0], refusal[1])
        self.assertIn(f"the tip is {newest}", refusal[0])
        self.assertTrue(refusal[0].endswith(f"werkstatt-upgrade --to {newest}"), refusal[0])
        # In one stream, as a terminal or a session's tool shows it: first line, then the preview, and the
        # refusal on a line of its own at the end
        harness = HARNESS.format(test=self.tmp, command=COMMAND, remote=REMOTE)
        both = subprocess.run(
            [sys.executable, "-I", "-c", harness, "--to", self.later],
            env=self.env(),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        ).stdout.decode()
        lines = both.splitlines()
        self.assertEqual(lines[0], refusal[0])
        self.assertEqual(lines[-1], refusal[0])
        self.assertEqual(lines[-2], "")
        self.assert_unchanged()

    def test_a_second_run_at_the_same_time_is_refused(self):
        # Scenario "Two runs at the same time" (review, finding 6): the first holds the lock on devvm's
        # folder of the enrolment until it ends; --check changes nothing and still answers
        folder = os.open(os.path.join(self.root, "var/lib/devvm/enrolment"), os.O_RDONLY | os.O_DIRECTORY)
        self.addCleanup(os.close, folder)
        fcntl.flock(folder, fcntl.LOCK_EX | fcntl.LOCK_NB)
        status, out, err = self.upgrade("--to", self.later)
        self.assertEqual(status, 1, out + err)
        self.assertIn("Another werkstatt-upgrade is running in this machine", err)
        self.assert_unchanged()
        status, out, err = self.upgrade("--check")
        self.assertEqual(status, 0, out + err)
        self.assertIn("a newer release exists", out)
        fcntl.flock(folder, fcntl.LOCK_UN)
        status, out, err = self.upgrade("--to", self.later)
        self.assertEqual(status, 0, out + err)

    def test_a_placed_list_naming_another_file_is_refused(self):
        for path in ("/home/egg/.bashrc", "/etc/werkstatt/../passwd", "/etc/werkstatt/.."):
            git(self.upstream, "checkout", "-q", "--detach", self.first)
            bad = self.commit({"enrolment/placed": f"{path}\n/usr/local/bin/werkstatt-old\n"}, "bad list")
            git(self.upstream, "branch", "-f", "stable", bad)
            git(self.upstream, "checkout", "-q", "stable")
            self.record(bad)
            later = self.commit({"enrolment/placed": "/usr/local/bin/werkstatt-done\n"}, "later")
            status, out, err = self.upgrade("--to", later)
            self.assertEqual(status, 2, path)
            self.assertIn("not a file the enrolment places", err)
            self.assertNotIn(f"enrol --vm egg-1 --commit {later}", self.calls_made())

    # --- the newer release ---

    def test_check_says_a_newer_release_exists(self):
        # Scenario "A newer release"
        status, out, err = self.upgrade("--check")
        self.assertEqual(status, 0, err)
        self.assertEqual(len(out.splitlines()), 1)
        self.assertIn(f"a newer release exists, {self.later}", out)
        self.assert_unchanged()

    def test_at_the_tip(self):
        # Scenario "Already at the tip"
        self.record(self.later)
        for args in ([], ["--check"]):
            status, out, err = self.upgrade(*args)
            self.assertEqual(status, 0, err)
            self.assertIn("at the release", out)
        # --check at the release reads stable's id alone, without fetching the history (review A)
        self.assertEqual(self.calls_made().count("fetch\n"), 1, self.calls_made())

    def test_the_scratch_repository_ignores_replace_refs(self):
        # Review B, N1
        upgrade = load(COMMAND, "upgrade")
        repo = upgrade.Repo(REMOTE)
        self.addCleanup(repo.close)
        self.assertEqual(repo.env.get("GIT_NO_REPLACE_OBJECTS"), "1")


class PlacedList(unittest.TestCase):
    def test_the_list_is_the_steps_own(self):
        # Requirement "The files the enrolment places are listed in its tree"
        place_d = os.path.join(REPO, "enrolment", "place.d")
        machine = load(os.path.join(place_d, "10-machine"), "machine")
        home = load(os.path.join(place_d, "30-claudes-home"), "home")
        helper = load(os.path.join(place_d, "40-reading-helper"), "helper")
        want = {
            machine.RECORD,
            machine.OWN_KEY,
            *machine.COMMANDS.values(),
            home.SETTINGS,
            home.INSTRUCTIONS,
            home.RECORD,
            *home.COMMANDS.values(),
            helper.SETTINGS,
            helper.ACCOUNTS,
            *helper.PROGRAMS.values(),
        }
        with open(os.path.join(REPO, "enrolment", "placed")) as f:
            listed = {line.strip() for line in f if line.strip() and not line.startswith("#")}
        self.assertEqual(listed, {"/" + p for p in want})
        upgrade = load(COMMAND, "upgrade")
        self.assertTrue(all(upgrade.REMOVABLE.fullmatch(p) for p in listed), listed)

    def test_every_command_in_enrolment_commands_is_placed(self):
        machine = load(os.path.join(REPO, "enrolment", "place.d", "10-machine"), "machine")
        tracked = subprocess.run(
            ["git", "-C", REPO, "ls-files", "enrolment/commands"],
            env=GIT_ENV,
            capture_output=True,
            check=True,
        ).stdout.decode()
        self.assertEqual(sorted(machine.COMMANDS), sorted(os.path.basename(p) for p in tracked.split()))


if __name__ == "__main__":
    unittest.main()
