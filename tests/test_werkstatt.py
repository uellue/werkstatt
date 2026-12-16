"""Tests of bin/werkstatt (init and create) against stand-ins for gh, devvm and git.

Scenarios cited are those of openspec/changes/w1-werkstatt-commands/specs/werkstatt-commands/spec.md.
Each test has its own HOME; the stand-ins (tests/werkstatt_fake.py) keep a small GitHub, the VMs
and the remotes in a JSON file and record every call with its arguments, environment and standard
input. The command is driven like a person at the terminal: each question carries its name in
brackets, and the driver answers by name. No test reads or writes the gh configuration of the
machine it runs on, and none reaches a network.
"""

import datetime
import json
import os
import pty
import re
import resource
import select
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.parse

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(REPO, "bin", "werkstatt")
FAKE = os.path.join(REPO, "tests", "werkstatt_fake.py")

ADMIN = "ghp_STUBADMINTOKEN0123456789abcdef"  # the bot's administrative token, a classic one
ME_TOKEN = "ghp_PRINCIPALSTOKEN0123456789abcdef"
GOOD = "github_pat_11GOOD_machine_token_0123456789"
STABLE = "a" * 40
_NOW = datetime.datetime.now(datetime.timezone.utc)
ENDS = (_NOW + datetime.timedelta(days=29)).strftime("%Y-%m-%d %H:%M:%S UTC")
ENDS_LATE = (_NOW + datetime.timedelta(days=60)).strftime("%Y-%m-%d %H:%M:%S UTC")
# A question carries its name, and for a step of one repository the repository: [fork egg-bot/lib]
PROMPT = re.compile(r"\[([a-z-]+)(?: ([A-Za-z0-9._/-]+))?\][^\n]*(?:\[y/N\] |\[Y/n\] |: )$")

SETTINGS = (
    "WERKSTATT_BOT_LOGIN='egg-bot'\nWERKSTATT_BOT_ID='222'\nWERKSTATT_BOT_NAME='Egg Bot'\n"
    "WERKSTATT_BOT_EMAIL='222+egg-bot@users.noreply.github.com'\nWERKSTATT_PRINCIPAL_LOGIN='me'\n"
    "WERKSTATT_PRINCIPAL_ID='111'\nWERKSTATT_ENROL_SOURCE='https://github.com/uellue/werkstatt@stable'\n"
)

ALL_YES = {
    "name": "",
    "from": "",
    "werkstatt": "",
    "claude-token": "",
    "rules": "",
    "fork": "y",
    "issues": "y",
    "invite": "y",
    "accept": "y",
    "limit": "y",
    "label": "y",
    "token": GOOD,
    "machine": "y",
    "add-work": "y",
    "enrol": "y",
    "token-in": "y",
    "delete-claude-token": "",
}
# [rules] is asked per repository since change w2-several-repositories (decision 10). [name] and [from]
# are not asked when -n and --from give them (the principal, 2026-12-07, issue 36: "VM name and upstream
# repo doesn't need to be repeated."), as the tests' create does
CREATE_ORDER = [
    "werkstatt",
    "claude-token",
    "rules",
    "fork",
    "issues",
    "invite",
    "accept",
    "limit",
    "label",
    "token",
    "machine",
    "enrol",
    "token-in",
]
STEPS_FROM = CREATE_ORDER.index("fork")


def base_state():
    return {
        "users": {
            "egg-bot": {"id": 222, "name": "Egg Bot", "email": None},
            "me": {"id": 111, "name": "Me"},
            "someone": {"id": 333},
        },
        "repos": {
            "me/project": {
                "id": 1000,
                "owner": "me",
                "name": "project",
                "private": False,
                "has_issues": True,
                "description": "The crawler",
            }
        },
        "tokens": {
            ADMIN: {"login": "egg-bot", "scopes": "repo"},
            ME_TOKEN: {"login": "me", "scopes": "repo"},
            "ghp_DELETE0123456789abcdef": {"login": "egg-bot", "scopes": "delete_repo, repo"},
            "ghp_ADMINORG0123456789abcdef": {"login": "egg-bot", "scopes": "admin:org, repo"},
            "ghp_PUBLIC0123456789abcdef": {"login": "egg-bot", "scopes": "public_repo"},
            "ghp_WORKFLOW0123456789abcdef": {"login": "egg-bot", "scopes": "gist, repo, workflow"},
            "ghp_PACKAGES0123456789abcdef": {"login": "egg-bot", "scopes": "delete:packages, repo, user"},
            GOOD: {"login": "egg-bot", "repos": ["egg-bot/project"], "expires": ENDS},
            "ghp_CLASSIC0123456789": {"login": "egg-bot", "repos": ["egg-bot/project"]},
            "github_pat_OTHER0123456789": {"login": "someone", "repos": []},
            "github_pat_NOWRITE0123456789": {"login": "egg-bot", "repos": []},
            "github_pat_LONG0123456789": {
                "login": "egg-bot",
                "repos": ["egg-bot/project"],
                "expires": ENDS_LATE,
            },
        },
        "admin_token": ADMIN,
        "principal_gh": "me",
        "browser_login": "egg-bot",
        "next_id": 5000,
        "limit_expires": "2027-06-04T12:00:00Z",
        "remotes": {
            "https://github.com/uellue/werkstatt": {"refs/heads/stable": STABLE, "refs/heads/main": "b" * 40}
        },
    }


class Session:
    """The command at a terminal: answers each named question, records what it printed."""

    def __init__(self, test, args, answers, env_extra=None, stop_at=None, interrupt_at=None, tty=False):
        self.test, self.answers = test, dict(answers)
        self.asked, self.asked_full, self.out = [], [], ""
        env = test.env(env_extra)

        def core_allowed():
            # A shell may start with no core files allowed; the command must not rely on that
            _, hard = resource.getrlimit(resource.RLIMIT_CORE)
            resource.setrlimit(resource.RLIMIT_CORE, (hard, hard))

        if tty:
            master, slave = pty.openpty()
            self.proc = subprocess.Popen(
                [SCRIPT, *args],
                stdin=slave,
                stdout=slave,
                stderr=slave,
                env=env,
                cwd=test.home,
                start_new_session=True,
                preexec_fn=core_allowed,
            )
            os.close(slave)
            self.read_fd, self.write_fd = master, master
        else:
            self.proc = subprocess.Popen(
                [SCRIPT, *args],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                env=env,
                cwd=test.home,
                preexec_fn=core_allowed,
            )
            self.read_fd, self.write_fd = self.proc.stdout.fileno(), self.proc.stdin.fileno()
        self.tty = tty
        deadline = time.monotonic() + 60
        pending = ""
        while True:
            ready, _, _ = select.select([self.read_fd], [], [], max(0.0, deadline - time.monotonic()))
            if not ready:
                self.proc.kill()
                test.fail(f"no answer within 60 s; output:\n{self.out}")
            try:
                data = os.read(self.read_fd, 65536)
            except OSError:
                data = b""
            if not data:
                break
            text = data.decode("utf-8", "replace")
            self.out += text
            pending += text
            m = PROMPT.search(pending)
            if m:
                name, full = m.group(1), f"{m.group(1)} {m.group(2)}" if m.group(2) else m.group(1)
                self.asked.append(name)
                self.asked_full.append(full)
                pending = ""
                if stop_at in (name, full):
                    self.close_input()
                    continue
                if interrupt_at in (name, full):
                    self.proc.send_signal(signal.SIGINT)
                    continue
                key = full if full in self.answers else name
                if key not in self.answers:
                    self.proc.kill()
                    test.fail(f"unexpected question [{full}]; output:\n{self.out}")
                answer = self.answers[key]
                if isinstance(answer, list):
                    answer = answer.pop(0) if len(answer) > 1 else answer[0]
                os.write(self.write_fd, (answer + "\n").encode())
        self.status = self.proc.wait(timeout=30)
        if tty:
            os.close(master)
        test.check_nothing_deleted()
        test.check_gh_token()

    def close_input(self):
        if self.tty:
            os.write(self.write_fd, b"\x04")
        else:
            self.proc.stdin.close()

    def last_lines(self, n=12):
        return "\n".join(self.out.rstrip("\n").split("\n")[-n:])


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="test-werkstatt-")
        self.addCleanup(shutil.rmtree, self.tmp)
        self.home = os.path.join(self.tmp, "home")
        self.conf = os.path.join(self.home, ".config", "werkstatt")
        os.makedirs(self.home)
        self.stubs = os.path.join(self.tmp, "stubs")
        os.mkdir(self.stubs)
        for name in ("gh", "devvm", "git", "curl", "podman", "docker"):
            path = os.path.join(self.stubs, name)
            with open(path, "w") as f:
                f.write(f'#!/bin/sh\nexec {sys.executable} -I {FAKE} {name} "$@"\n')
            os.chmod(path, 0o755)
        self.state_file = os.path.join(self.tmp, "state.json")
        self.record_file = os.path.join(self.tmp, "record.jsonl")
        self.set_state(base_state())
        # The stand-ins must be what the command finds, never the machine's own gh, podman or docker, nor a
        # curl that reaches the network
        for name in ("gh", "curl", "podman", "docker"):
            found = shutil.which(name, path=self.env()["PATH"])
            if found != os.path.join(self.stubs, name):
                raise RuntimeError(
                    f"the stand-in {name} is not found first on the test's PATH, but {found}; stopping"
                )

    def env(self, extra=None):
        env = {
            "HOME": self.home,
            "PATH": self.stubs + ":/usr/bin:/bin",
            "LANG": "C.UTF-8",
            "FAKE_STATE": self.state_file,
            "FAKE_RECORD": self.record_file,
            "TERM": "dumb",
        }
        if os.environ.get("TMPDIR"):  # the scratch space of the run, not /tmp (review of w1, finding 5)
            env["TMPDIR"] = os.environ["TMPDIR"]
        env.update(extra or {})
        return env

    def set_state(self, state):
        with open(self.state_file, "w") as f:
            json.dump(state, f)

    def state(self):
        with open(self.state_file) as f:
            return json.load(f)

    def change_state(self, fn):
        s = self.state()
        fn(s)
        self.set_state(s)

    def records(self):
        if not os.path.exists(self.record_file):
            return []
        with open(self.record_file) as f:
            return [json.loads(line) for line in f]

    def calls(self, prog):
        return [r for r in self.records() if r["prog"] == prog]

    def check_nothing_deleted(self):
        # Scenario "Nothing is deleted" (decision 10), after every run of every test.
        for r in self.records():
            self.assertNotIn("DELETE", r["args"], r["args"])
            if not getattr(self, "destroy_allowed", False):  # werkstatt tokens, after a [y/N] (#76)
                self.assertNotIn("destroy", r["args"], r["args"])
            self.assertNotIn("delete", r["args"], r["args"])

    def write_settings(self, text=SETTINGS, token=ADMIN):
        os.makedirs(self.conf, exist_ok=True)
        with open(os.path.join(self.conf, "site.env"), "w") as f:
            f.write(text)
        if token:
            path = os.path.join(self.conf, "bot-token")
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "w") as f:
                f.write(token + "\n")

    def create(self, answers=None, args=None, **kw):
        a = dict(ALL_YES)
        a.update(answers or {})
        return Session(
            self, args or ["create", "-n", "agent-1", "--from", "https://github.com/me/project"], a, **kw
        )

    def bot_calls(self):
        return [r for r in self.calls("gh") if r["env"].get("GH_TOKEN") == ADMIN]

    def check_gh_token(self):
        """The administrative token reaches only the bot's gh calls, as GH_TOKEN, with a GH_CONFIG_DIR of
        no stored login; never an argument, standard input, another variable or another program."""
        for r in self.records():
            self.assertNotIn(ADMIN, json.dumps(r["args"]) + r["stdin"], r["args"])
            where = [k for k, v in r["env"].items() if ADMIN in v]
            if where:
                self.assertEqual((r["prog"], where), ("gh", ["GH_TOKEN"]), r["args"])
                self.assertEqual(r["args"][0], "api", r["args"])
                folder = r["env"].get("GH_CONFIG_DIR", "")
                self.assertTrue(folder and not folder.startswith(self.home), folder)
        for r in self.calls("gh"):
            self.assertNotEqual(r["args"][:1], ["auth"], r["args"])


class Settings(Base):
    def test_a_setting_in_the_environment_does_not_count(self):
        self.write_settings()
        s = self.create(env_extra={"WERKSTATT_BOT_LOGIN": "other"})
        self.assertEqual(s.status, 0, s.out)
        self.assertIn("ignored WERKSTATT_BOT_LOGIN from the environment", s.out)
        self.assertIn("egg-bot/project", self.state()["repos"])
        self.assertNotIn("other", json.dumps([r["args"] for r in self.records()]))

    def test_a_line_that_is_not_a_setting(self):
        for line in [
            "WERKSTATT_BOT_LOGIN=$(touch /tmp/x)",
            "WERKSTATT_BOT_LOGIN='a'b'",
            "just words",
            "export WERKSTATT_BOT_LOGIN=x",
            "WERKSTATT_OTHER='x'",
        ]:
            target = os.path.join(self.tmp, "x")
            self.write_settings(
                SETTINGS.replace(
                    "WERKSTATT_BOT_ID='222'\n",
                    "WERKSTATT_BOT_ID='222'\n" + line.replace("/tmp/x", target) + "\n",
                )
            )
            s = self.create()
            self.assertEqual(s.status, 1, s.out)
            self.assertIn(os.path.join(self.conf, "site.env"), s.out)
            self.assertIn("line 3", s.out)
            self.assertFalse(os.path.exists(target))
            self.assertEqual(self.records(), [], line)

    def test_a_value_out_of_its_form(self):
        for old, new in (
            ("BOT_LOGIN='egg-bot'", "BOT_LOGIN='../x'"),
            ("PRINCIPAL_ID='111'", "PRINCIPAL_ID='1 1'"),
            ("werkstatt@stable'", "werkstatt@-x'"),
        ):
            self.write_settings(SETTINGS.replace(old, new))
            s = self.create()
            self.assertEqual(s.status, 1, s.out)
            self.assertIn("werkstatt init", s.out)
            self.assertEqual(self.records(), [], new)

    def test_no_system_is_refused_by_name(self):
        # The keyring work-around is gone with the token file (the principal, 2026-12-04), and with it
        # the refusal of systems other than Linux
        import contextlib
        import importlib.machinery
        import importlib.util
        import io
        from unittest import mock

        loader = importlib.machinery.SourceFileLoader("werkstatt_sys", SCRIPT)
        spec = importlib.util.spec_from_loader("werkstatt_sys", loader)
        module = importlib.util.module_from_spec(spec)
        loader.exec_module(module)
        module.PLATFORM = "darwin"
        err = io.StringIO()
        # Only the stand-ins and this test's HOME can be reached from this process
        with (
            mock.patch.dict(os.environ, self.env(), clear=True),
            mock.patch.object(sys, "stdin", io.StringIO("")),
            contextlib.redirect_stderr(err),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            module.main(["create", "--from", "https://github.com/me/project"])
        self.assertNotIn("Linux", err.getvalue())
        self.assertIn("werkstatt init", err.getvalue())

    def test_no_settings_yet(self):
        s = self.create()
        self.assertEqual(s.status, 1, s.out)
        self.assertIn("werkstatt init", s.out)
        self.assertEqual(s.asked, [])
        self.assertEqual(self.records(), [])


class Init(Base):
    # No question about account numbers (the principal, 2026-12-07, issue 35: "GitHub account number we
    # don't need to confirm with the user, I cannot really check that. The name counts")
    INIT_YES = {
        "bot-account": "",
        "bot-token": ADMIN,
        "bot-login": "",
        "bot-name": "",
        "bot-email": "",
        "principal-login": "",
        "enrol-source": "",
        "init": "y",
    }

    def init(self, answers=None, **kw):
        a = dict(self.INIT_YES)
        a.update(answers or {})
        return Session(self, ["init"], a, **kw)

    def principals_files(self):
        os.makedirs(os.path.join(self.home, ".config", "gh"))
        with open(os.path.join(self.home, ".gitconfig"), "w") as f:
            f.write("[user]\n\tname = Me\n")
        with open(os.path.join(self.home, ".config", "gh", "hosts.yml"), "w") as f:
            f.write("github.com:\n    user: me\n")

    def snapshot(self):
        out = {}
        for rel in (".gitconfig", ".config/gh/hosts.yml"):
            with open(os.path.join(self.home, rel)) as f:
                out[rel] = f.read()
        out["dir"] = sorted(os.listdir(os.path.join(self.home, ".config", "gh")))
        return out

    def test_a_first_init(self):
        s = self.init()
        self.assertEqual(s.status, 0, s.out)
        # The administrative token, pasted, kept in Werkstatt's own file (the principal, 2026-12-04)
        token = os.path.join(self.conf, "bot-token")
        self.assertEqual(stat.S_IMODE(os.lstat(token).st_mode), 0o600)
        with open(token) as f:
            self.assertEqual(f.read().strip(), ADMIN)
        self.assertFalse(os.path.exists(os.path.join(self.conf, "gh")))
        link = next(w for w in s.out.split() if w.startswith("https://github.com/settings/tokens/new?"))
        query = urllib.parse.parse_qs(urllib.parse.urlsplit(link).query)
        self.assertEqual(query["scopes"], ["repo"])
        self.assertIn("Werkstatt", query["description"][0])
        self.assertEqual(set(query), {"scopes", "description"})
        with open(os.path.join(self.conf, "site.env")) as f:
            site = f.read()
        for line in [
            "WERKSTATT_BOT_LOGIN='egg-bot'",
            "WERKSTATT_BOT_ID='222'",
            "WERKSTATT_BOT_NAME='Egg Bot'",
            "WERKSTATT_BOT_EMAIL='222+egg-bot@users.noreply.github.com'",
            "WERKSTATT_PRINCIPAL_LOGIN='me'",
            "WERKSTATT_PRINCIPAL_ID='111'",
            "WERKSTATT_ENROL_SOURCE='https://github.com/uellue/werkstatt@stable'",
        ]:
            self.assertIn(line + "\n", site)
        with open(os.path.join(self.conf, "enrol-params")) as f:
            params = f.read()
        self.assertEqual(
            sorted(line for line in params.splitlines() if line and not line.startswith("#")),
            sorted(
                [
                    "bot_name=Egg Bot",
                    "bot_email=222+egg-bot@users.noreply.github.com",
                    "bot_login=egg-bot",
                    "principal_id=111",
                    "principal_login=me",
                ]
            ),
        )
        self.assertIn("werkstatt create", s.last_lines(3))
        self.assertIn("repo", s.out)  # the scopes GitHub reports for the token
        self.assertEqual(s.asked, list(self.INIT_YES))
        self.assertFalse([r for r in self.calls("gh") if r["args"][:1] == ["auth"]])

    def test_no_question_about_account_numbers(self):
        # Issue 35: the numbers are looked up and kept, never asked
        for state in ("me", None):
            self.set_state(base_state())
            self.change_state(lambda st: st.update(principal_gh=state))
            answers = dict(self.INIT_YES, **({} if state else {"principal-login": "me", "principal": "y"}))
            s = Session(self, ["init"], answers)
            self.assertEqual(s.status, 0, s.out)
            self.assertNotIn("bot-id", s.asked)
            self.assertNotIn("principal-id", s.asked)
            with open(os.path.join(self.conf, "site.env")) as f:
                site = f.read()
            self.assertIn("WERKSTATT_BOT_ID='222'\n", site)
            self.assertIn("WERKSTATT_PRINCIPAL_ID='111'\n", site)

    def test_the_principals_own_account_is_refused_as_the_bot(self):
        s = self.init({"bot-token": [ME_TOKEN, ""]})
        self.assertEqual(s.status, 1, s.out)
        self.assertIn("your own account", s.out)
        self.assertEqual(s.asked.count("bot-token"), 2)
        for name in ("bot-token", "site.env", "enrol-params"):
            self.assertFalse(os.path.exists(os.path.join(self.conf, name)), name)
        self.assertNotIn(ME_TOKEN, s.out)

    def test_a_token_with_too_much_or_too_little_is_refused(self):
        # The principal, 2026-12-04: repo, and no delete_repo, admin:org or other admin scope; a
        # fine-grained token is refused (administering a repository allows deleting it)
        # The last look at c89925f: an allowed list, the scopes exactly repo
        for bad, said in (
            ("ghp_DELETE0123456789abcdef", "delete_repo"),
            ("ghp_ADMINORG0123456789abcdef", "admin:org"),
            ("ghp_WORKFLOW0123456789abcdef", "gist, workflow"),
            ("ghp_PACKAGES0123456789abcdef", "delete:packages, user"),
            ("ghp_PUBLIC0123456789abcdef", "lacks the scope repo"),
            (GOOD, "fine-grained"),
            ("gho_OAUTHAPP0123456789abcdef", "classic"),
        ):
            self.set_state(base_state())
            s = self.init({"bot-token": [bad, ADMIN]})
            self.assertEqual(s.status, 0, s.out)
            self.assertIn(said, s.out, bad)
            self.assertEqual(s.asked.count("bot-token"), 2, bad)
            self.assertNotIn(bad, s.out)
            with open(os.path.join(self.conf, "bot-token")) as f:
                self.assertEqual(f.read().strip(), ADMIN)

    def test_the_token_is_not_echoed_at_a_terminal(self):
        s = self.init(tty=True)
        self.assertEqual(s.status, 0, s.out)
        self.assertNotIn(ADMIN, s.out)

    def test_a_link_at_werkstatts_folder_or_the_token_file_is_refused(self):
        # The narrow look at the keyring fix, its low point: never through a link
        elsewhere = os.path.join(self.tmp, "elsewhere")
        os.makedirs(elsewhere)
        os.makedirs(os.path.dirname(self.conf), exist_ok=True)
        os.symlink(elsewhere, self.conf)
        s = self.init()
        self.assertEqual(s.status, 1, s.out)
        self.assertIn("symbolic link", s.out)
        self.assertEqual(os.listdir(elsewhere), [])
        os.unlink(self.conf)
        os.makedirs(self.conf)
        target = os.path.join(elsewhere, "target")
        with open(target, "w") as f:
            f.write("untouched\n")
        os.symlink(target, os.path.join(self.conf, "bot-token"))
        for run in (self.init, lambda: (self.write_settings(token=None), self.create())[1]):
            s = run()
            self.assertEqual(s.status, 1, s.out)
            self.assertIn("symbolic link", s.out)
            with open(target) as f:
                self.assertEqual(f.read(), "untouched\n")
        self.assertFalse(self.bot_calls())

    def test_a_second_init_keeps_the_token_on_enter(self):
        self.init()
        s = self.init({"bot-token": ""})
        self.assertEqual(s.status, 0, s.out)
        with open(os.path.join(self.conf, "bot-token")) as f:
            self.assertEqual(f.read().strip(), ADMIN)
        # ... and checks it again
        self.assertTrue([r for r in self.bot_calls() if r["args"][-1] == "user"])

    def test_nothing_of_the_principals_is_changed(self):
        self.principals_files()
        before = self.snapshot()
        for answers in ({}, {"init": "n"}):
            self.init(answers)
            self.assertEqual(self.snapshot(), before)
        # As the principal, gh only reads who is logged in, after its version; no gh auth command at all
        for r in self.calls("gh"):
            self.assertNotEqual(r["args"][:1], ["auth"], r["args"])
            if not r["env"].get("GH_TOKEN") and r["args"] != ["--version"]:
                self.assertEqual(r["args"], ["api", "--hostname", "github.com", "-i", "-X", "GET", "user"])
                self.assertNotIn("GH_CONFIG_DIR", r["env"])

    def test_the_logins_are_confirmed_not_edited(self):
        # Issue 45 (the principal, 2026-12-07: "it is good to confirm the login, it should just be clear that we
        # can't change it, so options are accept or abort"): the login comes from the token or your gh login
        s = self.init()
        self.assertEqual(s.status, 0, s.out)
        self.assertIn(
            "[bot-login] The token belongs to the GitHub account egg-bot. Is that the bot? [Y/n]", s.out
        )
        self.assertIn(
            "[principal-login] Your own gh is logged in as the GitHub account me. Is that you, the "
            "principal? [Y/n]",
            s.out,
        )
        for answers in ({"bot-login": "y"}, {"principal-login": "Y"}):
            shutil.rmtree(self.conf, ignore_errors=True)
            s = self.init(answers)
            self.assertEqual(s.status, 0, s.out)
        # Anything but Enter or y stops, writes nothing and says why; a typed login is no way out
        for name, said in (("bot-login", "logged in as the bot"), ("principal-login", "gh auth login")):
            for answer in ("n", "egg-bot", "someone"):
                shutil.rmtree(self.conf, ignore_errors=True)
                s = self.init({name: answer})
                self.assertEqual(s.status, 1, s.out)
                self.assertEqual(s.asked[-1], name, answer)
                self.assertIn(f"Stopped at [{name}]", s.out)
                self.assertIn("Nothing was written", s.out)
                self.assertIn(said, s.out)
                self.assertFalse(os.path.exists(self.conf), answer)

    def test_without_a_bot_account_the_steps_to_make_one(self):
        # Issue 44 (the principal, 2026-12-07: "how is the situation handled where users don't have a bot account
        # yet?"; the lean "Sounds good!"): asked before the token step; on no, the short steps and a stop
        s = self.init({"bot-account": "n"})
        self.assertEqual(s.status, 1, s.out)
        self.assertEqual(s.asked, ["bot-account"])
        self.assertIn("[bot-account] Does the bot have a GitHub account already? [Y/n]", s.out)
        for said in (
            "https://github.com/signup",
            "browser profile",
            "address of its own",
            "two-factor",
            "werkstatt init again",
            "Nothing was written",
        ):
            self.assertIn(said, s.out)
        self.assertFalse(os.path.exists(self.conf))
        self.assertFalse(self.bot_calls())
        # Enter or y goes on to the token; with a token kept, the question is not asked again
        s = self.init()
        self.assertEqual(s.status, 0, s.out)
        s = self.init({"bot-token": ""})
        self.assertEqual(s.status, 0, s.out)
        self.assertNotIn("bot-account", s.asked)

    def test_the_version_to_enrol_is_resolved(self):
        # Issue 43 (the principal, 2026-12-07: "I could tell it to enroll a non-existing branch. We need to
        # check that."): git ls-remote, as create's [werkstatt]; asked again, saying which part was not found
        s = self.init(
            {
                "enrol-source": [
                    "https://github.com/uellue-bot/werkstatt@try-this-asdf",
                    "https://github.com/nobody/nothing@main",
                    "https://github.com/uellue/werkstatt@main",
                ]
            }
        )
        self.assertEqual(s.status, 0, s.out)
        self.assertEqual(s.asked.count("enrol-source"), 3)
        self.assertRegex(
            s.out, r"\[enrol-source\][^\n]*https://github.com/uellue-bot/werkstatt[^\n]*not found"
        )
        self.assertRegex(s.out, r"\[enrol-source\][^\n]*https://github.com/nobody/nothing[^\n]*not found")
        with open(os.path.join(self.conf, "site.env")) as f:
            self.assertIn("WERKSTATT_ENROL_SOURCE='https://github.com/uellue/werkstatt@main'\n", f.read())
        self.assertEqual(len([r for r in self.calls("git") if "ls-remote" in r["args"]]), 3)

    def test_a_ref_that_is_not_found(self):
        self.change_state(lambda st: st["remotes"].update({"https://github.com/uellue-bot/werkstatt": {}}))
        s = self.init({"enrol-source": ["https://github.com/uellue-bot/werkstatt@try-this-asdf", ""]})
        self.assertEqual(s.status, 0, s.out)
        self.assertIn(
            "[enrol-source] https://github.com/uellue-bot/werkstatt has no branch or tag try-this-asdf", s.out
        )
        # A full commit id is taken as it is: git ls-remote lists refs only
        shutil.rmtree(self.conf)
        s = self.init({"enrol-source": "https://github.com/uellue-bot/werkstatt@" + "c" * 40})
        self.assertEqual(s.status, 0, s.out)
        self.assertEqual(s.asked.count("enrol-source"), 1)

    def test_the_default_while_there_is_no_release(self):
        self.change_state(
            lambda st: st["remotes"]["https://github.com/uellue/werkstatt"].pop("refs/heads/stable")
        )
        s = self.init({"enrol-source": ["", "https://github.com/uellue/werkstatt@main"]})
        self.assertEqual(s.status, 0, s.out)
        self.assertEqual(s.asked.count("enrol-source"), 2)
        said = re.search(r"\[enrol-source\] [^\n]*has no branch or tag stable[^\n]*", s.out).group(0)
        self.assertIn("no release yet", said)
        self.assertIn("candidate", said)
        self.assertIn("https://github.com/uellue-bot/werkstatt@FULL-COMMIT-ID", said)

    def test_enter_writes_at_the_confirmation(self):
        # [D 141: 395, 398]: Enter means yes at a step the person started
        s = self.init({"init": ""})
        self.assertEqual(s.status, 0, s.out)
        self.assertRegex(s.out, r"\[init\][^\n]*\[Y/n\] ")
        self.assertTrue(os.path.exists(os.path.join(self.conf, "site.env")))

    def test_the_end_of_input_at_the_confirmation_writes_nothing(self):
        s = self.init(stop_at="init")
        self.assertEqual(s.status, 1, s.out)
        for name in ("bot-token", "site.env", "enrol-params"):
            self.assertFalse(os.path.exists(os.path.join(self.conf, name)), name)

    def test_the_answer_no(self):
        s = self.init({"init": "n"})
        self.assertEqual(s.status, 1, s.out)
        for name in ("bot-token", "site.env", "enrol-params"):
            self.assertFalse(os.path.exists(os.path.join(self.conf, name)), name)
        self.assertIn("the token was not kept", s.out)

    def test_a_second_init_offers_the_files_values_and_names_changed_lines(self):
        self.init({"bot-name": "Egg the Bot"})
        s = self.init({"enrol-source": "https://github.com/uellue/werkstatt@main"})
        self.assertEqual(s.status, 0, s.out)
        self.assertIn("Egg the Bot", s.out)
        with open(os.path.join(self.conf, "site.env")) as f:
            site = f.read()
        self.assertIn("WERKSTATT_BOT_NAME='Egg the Bot'", site)
        self.assertIn("changed: WERKSTATT_ENROL_SOURCE", s.out)
        self.assertNotIn("changed: WERKSTATT_BOT_NAME", s.out)

    def test_a_line_added_by_hand_to_the_parameter_file_stays(self):
        self.init()
        with open(os.path.join(self.conf, "enrol-params"), "a") as f:
            f.write("plugin_dir=plugins/kaizen\n")
        s = self.init({"bot-name": "Egg the Bot"})
        with open(os.path.join(self.conf, "enrol-params")) as f:
            params = f.read()
        self.assertIn("plugin_dir=plugins/kaizen\n", params)
        self.assertIn("bot_name=Egg the Bot\n", params)
        # ... and shown at [init] (review of w1, finding 5)
        self.assertIn("kept in enrol-params: plugin_dir=plugins/kaizen", s.out)
        self.assertEqual(params.count("bot_name="), 1)

    def test_values_that_are_not_settings_are_asked_again(self):
        s = self.init(
            {
                "bot-email": ["not an address", ""],
                "enrol-source": ["http://x/y", ""],
                "bot-name": ["a\x1bb", ""],
            }
        )
        self.assertEqual(s.status, 0, s.out)
        self.assertEqual(s.asked.count("bot-email"), 2)
        self.assertEqual(s.asked.count("enrol-source"), 2)
        self.assertEqual(s.asked.count("bot-name"), 2)

    def test_where_the_token_is_not(self):
        s = self.init()
        self.assertEqual(s.status, 0, s.out)
        self.assertNotIn(ADMIN, s.out)
        self.check_gh_token()
        for root, _, files in os.walk(self.home):
            for name in files:
                path = os.path.join(root, name)
                if path != os.path.join(self.conf, "bot-token"):
                    with open(path, errors="replace") as f:
                        self.assertNotIn(ADMIN, f.read(), path)


class InitWithoutTheirGh(Base):
    """init when the principal's own gh is not logged in: asks the login, looks it up without a login,
    confirms (the principal, 2026-12-05: "Can it not ask me for my GitHub username in that case?")."""

    TYPED = {
        "bot-account": "",
        "bot-token": ADMIN,
        "bot-login": "",
        "bot-name": "",
        "bot-email": "",
        "principal-login": "me",
        "principal": "y",
        "enrol-source": "",
        "init": "y",
    }

    def setUp(self):
        super().setUp()
        self.change_state(lambda st: st.update(principal_gh=None))

    def typed(self, answers=None, **kw):
        a = dict(self.TYPED)
        a.update(answers or {})
        return Session(self, ["init"], a, **kw)

    def site(self):
        with open(os.path.join(self.conf, "site.env")) as f:
            return f.read()

    def test_asks_looks_up_and_confirms(self):
        s = self.typed()
        self.assertEqual(s.status, 0, s.out)
        self.assertEqual(s.asked, list(self.TYPED))
        self.assertIn("WERKSTATT_PRINCIPAL_LOGIN='me'\n", self.site())
        self.assertIn("WERKSTATT_PRINCIPAL_ID='111'\n", self.site())
        # No default at [principal-login]; the weaker check is said; the confirmation names the login
        # only (issue 35) and what the account's texts count as
        self.assertRegex(s.out, r"\[principal-login\] Your GitHub login \(the principal\): ")
        self.assertIn("weaker", s.out)
        self.assertIn("gh auth login", s.out)
        self.assertRegex(s.out, r"\[principal\][^\n]*me[^\n]*werkstatt-read[^\n]*\[y/N\]")
        confirmation = re.search(r"\[principal\][^\n]*?\[y/N\]", s.out).group(0)
        self.assertNotIn("111", confirmation)
        self.assertNotIn("number", confirmation)
        # One lookup, without a token, of GitHub's public answer for the login
        curls = self.calls("curl")
        self.assertEqual(len(curls), 1)
        self.assertEqual(curls[0]["args"][-1], "https://api.github.com/users/me")
        self.assertNotIn("Authorization", json.dumps(curls[0]["args"]))
        for var in ("GH_TOKEN", "GITHUB_TOKEN"):
            self.assertNotIn(var, curls[0]["env"])

    def test_an_unknown_login_is_refused(self):
        s = self.typed({"principal-login": ["nobody", "me"]})
        self.assertEqual(s.status, 0, s.out)
        self.assertEqual(s.asked.count("principal-login"), 2)
        self.assertIn("GitHub knows no account nobody", s.out)
        self.assertIn("WERKSTATT_PRINCIPAL_LOGIN='me'\n", self.site())

    def test_the_bots_login_is_refused(self):
        s = self.typed({"principal-login": ["egg-bot", "Egg-Bot", "me"]})
        self.assertEqual(s.status, 0, s.out)
        self.assertEqual(s.asked.count("principal-login"), 3)
        self.assertEqual(s.asked.count("principal"), 1)
        self.assertIn("the bot's account", s.out)
        self.assertIn("WERKSTATT_PRINCIPAL_ID='111'\n", self.site())

    def test_the_bots_number_is_refused(self):
        # GitHub gives an account that is the bot's by number under another login
        self.change_state(lambda st: st["users"].update({"egg-alias": {"id": 222}}))
        s = self.typed({"principal-login": ["egg-alias", "me"]})
        self.assertEqual(s.status, 0, s.out)
        self.assertIn("the bot's account", s.out)
        self.assertIn("WERKSTATT_PRINCIPAL_ID='111'\n", self.site())

    def test_a_malformed_login_is_refused_without_the_network(self):
        bad = ["-me", "me-", "m--e", "a" * 40, "me/../x", "me?x=1", "m e", ""]
        s = self.typed({"principal-login": bad + ["me"]})
        self.assertEqual(s.status, 0, s.out)
        self.assertEqual(s.asked.count("principal-login"), len(bad) + 1)
        self.assertEqual([c["args"][-1] for c in self.calls("curl")], ["https://api.github.com/users/me"])

    def test_the_answer_no_at_the_confirmation(self):
        s = self.typed({"principal": "n"})
        self.assertEqual(s.status, 1, s.out)
        self.assertNotIn("init", s.asked)
        for name in ("bot-token", "site.env", "enrol-params"):
            self.assertFalse(os.path.exists(os.path.join(self.conf, name)), name)
        self.assertIn("Nothing was written", s.out)

    def test_enter_at_the_confirmation_stops(self):
        # [D 141: 398]: the account that counts as the principal's stays Enter = no
        s = self.typed({"principal": ""})
        self.assertEqual(s.status, 1, s.out)
        self.assertNotIn("init", s.asked)
        self.assertFalse(os.path.exists(os.path.join(self.conf, "site.env")))
        self.assertIn("Nothing was written", s.out)

    def test_github_cannot_be_asked(self):
        self.change_state(lambda st: st.update(curl_status=6))
        s = self.typed()
        self.assertEqual(s.status, 1, s.out)
        self.assertFalse(os.path.exists(os.path.join(self.conf, "site.env")))
        self.assertIn("Nothing was written", s.out)

    def test_the_lookup_is_bounded(self):
        s = self.typed()
        self.assertEqual(s.status, 0, s.out)
        args = self.calls("curl")[0]["args"]
        self.assertEqual(args[0], "-q")  # no ~/.curlrc; curl takes -q only first
        for flag, value in (
            ("--proto", "=https"),
            ("--max-redirs", "0"),
            ("--max-time", "60"),
            ("--max-filesize", str(1024 * 1024)),
        ):
            self.assertEqual(args[args.index(flag) + 1], value, flag)

    def test_the_bots_login_is_confirmed_here_too(self):
        # Issue 45: without your gh login, [bot-login] is still a confirmation; only [principal-login] is typed
        s = self.typed()
        self.assertEqual(s.status, 0, s.out)
        self.assertIn(
            "[bot-login] The token belongs to the GitHub account egg-bot. Is that the bot? [Y/n]", s.out
        )
        shutil.rmtree(self.conf)
        s = self.typed({"bot-login": "n"})
        self.assertEqual(s.status, 1, s.out)
        self.assertNotIn("principal-login", s.asked)
        self.assertFalse(os.path.exists(self.conf))

    def test_github_names_another_login(self):
        # Review of 603b122, finding 3
        self.change_state(lambda st: st.update(public_answers={"me-old": {"login": "someone", "id": 333}}))
        s = self.typed({"principal-login": ["me-old", "me"]})
        self.assertEqual(s.status, 0, s.out)
        self.assertEqual(s.asked.count("principal-login"), 2)
        self.assertEqual(s.asked.count("principal"), 1)
        self.assertIn("GitHub names another login, someone, for https://api.github.com/users/me-old", s.out)
        self.assertIn("WERKSTATT_PRINCIPAL_LOGIN='me'\n", self.site())

    def test_an_error_of_their_gh_is_not_a_missing_login(self):
        # Review of 603b122, finding 1: only "no login" (gh's exit 4) or 401 falls back
        for status in (502, 403):
            self.change_state(lambda st: st.update(principal_gh="me", principal_gh_status=status))
            s = Session(self, ["init"], {})
            self.assertEqual(s.status, 1, s.out)
            self.assertEqual(s.asked, [])
            self.assertIn(f"Your own gh answered {status}", s.out)
            self.assertIn("Try again", s.out)
            self.assertNotIn("not logged in", s.out)
            self.assertFalse(os.path.exists(self.conf))
        self.change_state(lambda st: st.update(principal_gh_status=401))
        s = self.typed()
        self.assertEqual(s.status, 0, s.out)
        self.assertIn("principal-login", s.asked)

    def test_an_account_number_that_is_not_one(self):
        # Review of 603b122, finding 2
        for odd in (True, -4, 0, "111", 1.5, None):
            self.set_state(base_state())
            self.change_state(
                lambda st: st.update(principal_gh=None, public_answers={"me": {"login": "me", "id": odd}})
            )
            s = self.typed()
            self.assertEqual(s.status, 1, f"{odd!r}: {s.out}")
            self.assertIn("no account number", s.out)
            self.assertFalse(os.path.exists(os.path.join(self.conf, "site.env")), odd)

    def test_with_their_gh_logged_in_nothing_changes(self):
        self.change_state(lambda st: st.update(principal_gh="me"))
        s = Session(self, ["init"], Init.INIT_YES)
        self.assertEqual(s.status, 0, s.out)
        self.assertEqual(s.asked, list(Init.INIT_YES))
        self.assertEqual(self.calls("curl"), [])
        self.assertNotIn("weaker", s.out)


class InitChecksDependencies(Base):
    """werkstatt init checks what init and create need before its first question (the principal, 2026-12-07,
    issue 38: "Generally, `werkstatt init` should check for all dependencies being in place, first"; a missing
    Claude Code: "Yes, it should name the mising Claude and point out that some Claude somewhere will be needed
    to create the token -- doesn't have to be on that machine.")."""

    def only_these(self, *names):
        """A PATH of python3 and the stand-ins NAMES, and nothing else."""
        folder = os.path.join(self.tmp, "only")
        os.mkdir(folder)
        os.symlink(sys.executable, os.path.join(folder, "python3"))
        for name in names:
            os.symlink(os.path.join(self.stubs, name), os.path.join(folder, name))
        return {"PATH": folder}

    def add_claude(self):
        path = os.path.join(self.stubs, "claude")
        with open(path, "w") as f:
            f.write("#!/bin/sh\nexit 0\n")
        os.chmod(path, 0o755)

    def test_everything_missing_is_listed_and_nothing_written(self):
        s = Session(self, ["init"], {}, env_extra=self.only_these())
        self.assertEqual(s.status, 1, s.out)
        self.assertEqual(s.asked, [])
        # The host's package tool (CI runs on several families): install_line below
        self.assertIn(" install git curl", s.out)
        self.assertIn(
            "gh, from GitHub's packages: https://github.com/cli/cli/blob/trunk/docs/install_linux.md", s.out
        )
        self.assertIn(
            "git clone --no-checkout https://github.com/modama-rdm/devvm ~/.local/share/devvm", s.out
        )
        self.assertIn("Claude Code", s.out)
        self.assertIn("Nothing was written", s.out)
        self.assertFalse(os.path.exists(self.conf))
        self.assertEqual(self.records(), [])

    def test_only_what_is_missing_is_named(self):
        self.add_claude()
        s = Session(self, ["init"], {}, env_extra=self.only_these("git", "devvm", "claude"))
        self.assertEqual(s.status, 1, s.out)
        self.assertIn(" install curl", s.out)
        self.assertIn("gh, from GitHub's packages", s.out)
        self.assertNotIn("modama-rdm/devvm", s.out)
        self.assertNotIn("Claude Code", s.out)
        self.assertEqual(s.asked, [])

    def test_a_git_older_than_the_minimum_is_named(self):
        # Change distros: git 2.34 is the oldest of the supported set (Ubuntu 22.04), and the oldest tested
        self.add_claude()
        path = self.only_these("git", "devvm", "claude")
        for version, named in (("2.30.2", True), ("2.34.1", False), ("2.53.0", False)):
            self.change_state(lambda st: st.update(git_version=version))
            s = Session(self, ["init"], {}, env_extra=path)
            self.assertEqual(s.status, 1, s.out)
            if named:
                self.assertIn(f"git 2.34 or newer (this git is {version}):", s.out)
            else:
                self.assertNotIn("git 2.34 or newer", s.out)

    def test_a_gh_older_than_the_minimum_is_named(self):
        # Change distros, decision 13 and E83: gh 2.97.0 is the oldest with the fixes sessions need (gh's release
        # notes: issue and pull request commands after Projects (classic) in 2.71 to 2.82.1; gh auth status printing
        # part of a github_pat_ token, fixed in 2.97.0); Debian's own form of the version line included
        self.add_claude()
        path = self.only_these("git", "gh", "devvm", "claude")
        for version, named in (
            ("2.46.0 (2025-01-13 Debian 2.46.0-3)", "2.46.0"),
            ("2.96.0 (2026-07-02)", "2.96.0"),
            ("2.97.0 (2026-07-31)", None),
            ("2.104.0 (2026-11-04)", None),
            ("2.107.0 (2026-12-10)", None),
        ):
            self.change_state(lambda st: st.update(gh_version=version))
            s = Session(self, ["init"], {}, env_extra=path)
            if named:
                self.assertEqual(s.status, 1, s.out)
                self.assertIn(f"gh 2.97 or newer (this gh is {named}), from GitHub's packages:", s.out)
                self.assertIn("Nothing was written", s.out)
            else:
                self.assertNotIn("gh 2.97 or newer", s.out)

    def test_the_install_line_follows_the_hosts_family(self):
        # E80/E83, change distros (decision 12): apt on Debian and Ubuntu, dnf on Rocky, Debian's said as such else
        import importlib.machinery
        import importlib.util

        loader = importlib.machinery.SourceFileLoader("werkstatt_family", SCRIPT)
        spec = importlib.util.spec_from_loader("werkstatt_family", loader)
        module = importlib.util.module_from_spec(spec)
        loader.exec_module(module)
        cases = {
            'ID=debian\nVERSION_ID="13"\n': "sudo apt install git curl",
            "ID=ubuntu\nID_LIKE=debian\n": "sudo apt install git curl",
            'ID="rocky"\nID_LIKE="rhel centos fedora"\n': "sudo dnf install git curl",
            "ID=arch\n": "on Debian: sudo apt install git curl",
        }
        path = os.path.join(self.home, "os-release")
        for text, line in cases.items():
            with open(path, "w") as f:
                f.write(text)
            self.assertEqual(module.install_line(["git", "curl"], path), line, text)
        self.assertEqual(
            module.install_line(["git"], os.path.join(self.home, "none")), "on Debian: sudo apt install git"
        )

    def test_devvms_own_report_is_shown(self):
        self.add_claude()
        hints = [
            "devvm needs libvirt, virt-install and qemu-img, which are not all installed (missing: virsh).",
            "    sudo apt install qemu-system-x86 libvirt-daemon-system virtinst virtiofsd",
            "then add dev to the libvirt group: sudo usermod -aG libvirt dev,",
        ]
        self.change_state(lambda st: st.update(devvm_missing=hints))
        s = Session(self, ["init"], {})
        self.assertEqual(s.status, 1, s.out)
        self.assertEqual(s.asked, [])
        for line in hints:
            self.assertIn(line.strip(), s.out)
        self.assertFalse(os.path.exists(self.conf))
        probe = [r for r in self.calls("devvm")]
        self.assertEqual([r["args"] for r in probe], [["ls", "-a"]])
        self.assertEqual(probe[0]["cwd"], "/")  # no project's .devvm/ is read
        self.assertEqual([r["args"] for r in self.calls("gh")], [["--version"]])  # nothing asked of GitHub

    def test_an_ssh_key_is_named_before_devvm_setup(self):
        # Issue 43 and uellue-bot/devvm#18: devvm setup asks for a public key and stops without one
        self.add_claude()
        self.change_state(lambda st: st.update(devvm_missing=["devvm setup has not run yet."]))
        # devvm's prerequisites missing, devvm missing, a key there
        for without_devvm, key, named in ((False, False, True), (True, False, True), (False, True, False)):
            if key:
                os.makedirs(os.path.join(self.home, ".ssh"))
                with open(os.path.join(self.home, ".ssh", "id_ed25519.pub"), "w") as f:
                    f.write("ssh-ed25519 AAAA me@here\n")
            env = self.only_these("git", "gh", "curl", "claude") if without_devvm else None
            s = Session(self, ["init"], {}, env_extra=env)
            self.assertEqual(s.status, 1, s.out)
            self.assertEqual("ssh-keygen -t ed25519" in s.out, named, s.out)
            if named:
                self.assertRegex(s.out, r"- an SSH key[^\n]*devvm setup")
        # devvm setup offers only ~/.ssh/id_*.pub (review of batch A, point 4): another key does not count
        os.rename(
            os.path.join(self.home, ".ssh", "id_ed25519.pub"), os.path.join(self.home, ".ssh", "work.pub")
        )
        s = Session(self, ["init"], {})
        self.assertIn("ssh-keygen -t ed25519", s.out)
        self.assertIn("~/.ssh/id_*.pub", s.out)
        # With devvm set up, no key is looked for
        self.change_state(lambda st: st.pop("devvm_missing"))
        shutil.rmtree(os.path.join(self.home, ".ssh"))
        s = Session(self, ["init"], Init.INIT_YES)
        self.assertEqual(s.status, 0, s.out)
        self.assertNotIn("ssh-keygen", s.out)

    def test_the_probe_gets_no_git_variable(self):
        # Review of the field-test fixes, finding 2: devvm finds its project with git rev-parse, which GIT_DIR
        # and GIT_WORK_TREE would point at a project whose .devvm/ then runs
        self.add_claude()
        project = os.path.join(self.tmp, "project")
        s = Session(
            self,
            ["init"],
            Init.INIT_YES,
            env_extra={
                "GIT_DIR": os.path.join(project, ".git"),
                "GIT_WORK_TREE": project,
                "GIT_CONFIG_GLOBAL": "/x",
            },
        )
        self.assertEqual(s.status, 0, s.out)
        probe = [r for r in self.calls("devvm") if r["args"] == ["ls", "-a"]]
        self.assertEqual(len(probe), 1)
        self.assertEqual([k for k in probe[0]["env"] if k.startswith("GIT_")], [])

    def test_a_missing_claude_code_is_named_and_init_goes_on(self):
        s = Session(self, ["init"], Init.INIT_YES, env_extra=self.only_these("git", "gh", "curl", "devvm"))
        self.assertEqual(s.status, 0, s.out)
        before = s.out[: s.out.index("[bot-token]")]
        self.assertIn("Claude Code", before)
        self.assertIn("claude setup-token", before)
        self.assertIn("another machine", before)
        self.assertTrue(os.path.exists(os.path.join(self.conf, "site.env")))

    def test_with_everything_in_place_nothing_is_said(self):
        self.add_claude()
        s = Session(self, ["init"], Init.INIT_YES)
        self.assertEqual(s.status, 0, s.out)
        self.assertTrue(s.out.startswith("[bot-account]"), s.out[:300])


class Version(Base):
    """werkstatt --version (issue 34): the commit it runs from, release or candidate as werkstatt-update
    --status judges it, from local refs only, and the commit's date. A clone of two commits holds the
    command under test; the machine's own git, no stand-in, and no network."""

    def setUp(self):
        super().setUp()
        self.clone = os.path.join(self.tmp, "clone")
        os.makedirs(os.path.join(self.clone, "bin"))
        shutil.copy(SCRIPT, os.path.join(self.clone, "bin", "werkstatt"))
        for n, date in ((1, "2026-12-01T10:00:00Z"), (2, "2026-12-02T10:00:00Z")):
            if n == 1:
                self.git("init", "-q", "-b", "main")
                self.git("add", "bin/werkstatt")
            self.git(
                "-c",
                "user.name=T",
                "-c",
                "user.email=t@example.invalid",
                "commit",
                "-q",
                "--allow-empty",
                "-m",
                str(n),
                env={"GIT_COMMITTER_DATE": date},
            )
        self.git("checkout", "-q", "--detach")
        self.head = self.git("rev-parse", "HEAD").strip()

    def git(self, *args, env=None):
        return subprocess.run(
            ["git", "-C", self.clone, *args],
            check=True,
            capture_output=True,
            text=True,
            env={"PATH": "/usr/bin:/bin", "HOME": self.home, **(env or {})},
        ).stdout

    def version(self, *extra):
        return subprocess.run(
            [os.path.join(self.clone, "bin", "werkstatt"), "--version", *extra],
            capture_output=True,
            text=True,
            env={"PATH": "/usr/bin:/bin", "HOME": self.home, "LANG": "C.UTF-8"},
        )

    def test_a_release(self):
        self.git("update-ref", "refs/remotes/origin/stable", "HEAD")
        out = self.version()
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn(f"werkstatt {self.head}", out.stdout)
        self.assertIn("2026-12-02", out.stdout)
        self.assertIn("a release", out.stdout)
        self.assertIn("werkstatt-update --status", out.stdout)
        self.git("checkout", "-q", "--detach", "HEAD~1")  # an older release is a release too
        self.assertIn("a release", self.version().stdout)

    def test_a_candidate(self):
        self.git("update-ref", "refs/remotes/origin/stable", "HEAD~1")
        self.assertIn("a candidate", self.version().stdout)
        self.git(
            "update-ref", "refs/werkstatt-update/release", "HEAD"
        )  # the release update took counts first
        self.assertIn("a release", self.version().stdout)

    def test_no_stable_branch(self):
        self.assertIn("not known", self.version().stdout)

    def test_no_arguments(self):
        self.assertEqual(self.version("x").returncode, 2)


class AdministrativeToken(Base):
    def test_a_token_in_the_principals_environment_is_not_used_as_the_bots(self):
        self.write_settings()
        self.change_state(lambda s: s["tokens"].update({"gho_MEINENV": {"login": "me"}}))
        s = self.create(
            env_extra={
                "GH_TOKEN": "gho_MEINENV",
                "GITHUB_TOKEN": "gho_MEINENV",
                "GH_HOST": "evil.example",
                "GH_ENTERPRISE_TOKEN": "x",
                "GITHUB_ENTERPRISE_TOKEN": "x",
            }
        )
        self.assertEqual(s.status, 0, s.out)
        self.assertEqual(self.state()["repos"]["egg-bot/project"]["owner"], "egg-bot")
        self.assertTrue(self.bot_calls())
        principal = 0
        for r in self.calls("gh"):
            if r["env"].get("GH_TOKEN") in (ADMIN, GOOD):
                for var in ("GITHUB_TOKEN", "GH_ENTERPRISE_TOKEN", "GITHUB_ENTERPRISE_TOKEN", "GH_HOST"):
                    self.assertNotIn(var, r["env"], r["args"])
            else:
                # Your own gh, uellue-bot/werkstatt#82: on github.com, not on the host of GH_HOST
                principal += 1
                for var in ("GH_ENTERPRISE_TOKEN", "GITHUB_ENTERPRISE_TOKEN", "GH_HOST"):
                    self.assertNotIn(var, r["env"], r["args"])
        self.assertTrue(principal)

    def test_a_gh_configuration_of_another_host_does_not_redirect_your_gh(self):
        # uellue-bot/werkstatt#82: a gh configuration naming one host only makes it gh's default host
        self.write_settings()
        self.change_state(lambda s: s.update(principal_gh_host="ghe.example"))
        s = self.create()
        self.assertEqual(s.status, 0, s.out)
        self.assertNotIn("someone-else", s.out)
        for r in self.calls("gh"):
            self.assertEqual(r["args"][1:3], ["--hostname", "github.com"], r["args"])

    def test_where_the_token_is_not(self):
        self.write_settings()
        s = self.create()
        self.assertEqual(s.status, 0, s.out)
        self.assertNotIn(ADMIN, s.out)
        self.check_gh_token()
        for r in self.calls("devvm") + self.calls("git"):
            self.assertNotIn("GH_CONFIG_DIR", r["env"], r["args"])
            self.assertNotIn("GH_TOKEN", r["env"], r["args"])

    def test_the_bots_gh_reads_and_writes_no_stored_login(self):
        # Every gh call as the bot gets GH_TOKEN and a GH_CONFIG_DIR of its own, empty
        self.write_settings()
        s = self.create()
        self.assertEqual(s.status, 0, s.out)
        folders = {r["env"]["GH_CONFIG_DIR"] for r in self.bot_calls()}
        self.assertTrue(folders)
        for folder in folders:
            self.assertFalse(folder.startswith(self.home), folder)
            self.assertFalse(os.path.exists(folder), folder)  # removed after the call

    def test_another_account_is_logged_in(self):
        # The number and, since the review of w1 (finding 5), the login too
        for settings, numbers in (
            (SETTINGS.replace("BOT_ID='222'", "BOT_ID='999'"), ("999", "222")),
            (SETTINGS.replace("PRINCIPAL_ID='111'", "PRINCIPAL_ID='998'"), ("998", "111")),
            (SETTINGS.replace("BOT_LOGIN='egg-bot'", "BOT_LOGIN='old-bot'"), ("old-bot", "egg-bot")),
            (SETTINGS.replace("PRINCIPAL_LOGIN='me'", "PRINCIPAL_LOGIN='you'"), ("you", "111")),
        ):
            self.write_settings(settings)
            s = self.create()
            self.assertEqual(s.status, 1, s.out)
            self.assertEqual(s.asked, [])
            for n in numbers:
                self.assertIn(n, s.out)
            self.assertIn("werkstatt init", s.out)
            self.assertNotIn("egg-bot/project", self.state()["repos"])

    def test_no_token_kept_yet(self):
        self.write_settings(token=None)
        s = self.create()
        self.assertEqual(s.status, 1, s.out)
        self.assertIn("werkstatt init", s.out)
        self.assertEqual(s.asked, [])


class Steps(Base):
    def setUp(self):
        super().setUp()
        self.write_settings()

    def test_the_parameters_and_steps_of_create(self):
        s = self.create()
        self.assertEqual(s.status, 0, s.out)
        self.assertEqual(s.asked, CREATE_ORDER)
        st = self.state()
        fork = st["repos"]["egg-bot/project"]
        self.assertTrue(fork["has_issues"])
        self.assertIn("me", fork["collaborators"])
        self.assertEqual(fork["limit"]["limit"], "collaborators_only")
        self.assertEqual(fork["labels"], ["idea"])
        self.assertEqual(st["vms"]["agent-1"]["remote"], "https://github.com/me/project")
        self.assertEqual(st["vms"]["agent-1"]["gh_token"], GOOD)
        enrol = st["vms"]["agent-1"]["enrolled"]
        self.assertEqual(enrol[enrol.index("--enrol-commit") + 1], STABLE)
        self.assertEqual(enrol[enrol.index("--enrol-remote") + 1], "https://github.com/uellue/werkstatt")
        self.assertEqual(enrol[enrol.index("--enrol-script") + 1], "enrolment/enrol")
        # The machine's own parameter file (change w2-several-repositories, decision 10)
        self.assertEqual(
            enrol[enrol.index("--enrol-params") + 1], os.path.join(self.conf, "machines", "agent-1.params")
        )
        self.assertNotIn("--claude-token-file", enrol)
        ssh = [r for r in self.calls("devvm") if "ssh" in r["args"]]
        self.assertEqual(ssh[-1]["args"], ["-n", "agent-1", "ssh", "werkstatt-done"])
        # Each step says as which account, and names its repository
        self.assertRegex(s.out, r"\[fork egg-bot/project\][^\n]*as egg-bot")
        self.assertRegex(s.out, r"\[accept egg-bot/project\][^\n]*as me")

    def test_parameters_take_a_typed_value(self):
        token_file = os.path.join(self.tmp, "claude-token")
        with open(token_file, "w") as f:
            f.write("sk-ant-x\n")
        os.chmod(token_file, 0o600)
        s = self.create(
            {"name": "agent-2", "claude-token": token_file},
            args=["create", "--from", "https://github.com/me/project"],
        )
        self.assertEqual(s.status, 0, s.out)
        st = self.state()
        self.assertIn("agent-2", st["vms"])
        enrol = st["vms"]["agent-2"]["enrolled"]
        self.assertEqual(enrol[enrol.index("--claude-token-file") + 1], token_file)

    def test_the_default_name_is_the_repository_s(self):
        s = self.create(args=["create", "--from", "https://github.com/me/project"])
        self.assertEqual(s.status, 0, s.out)
        self.assertIn("project", self.state()["vms"])
        self.assertEqual(s.asked[:2], ["name", "werkstatt"])

    def test_a_value_given_as_an_option_is_not_asked(self):
        # Issue 36 (the principal, 2026-12-07): asked only for what was not given; the summary before the
        # first act shows every value
        token_file = os.path.join(self.tmp, "claude-token")
        with open(token_file, "w") as f:
            f.write("sk-ant-x\n")
        os.chmod(token_file, 0o600)
        s = self.create(
            args=[
                "create",
                "-n",
                "agent-2",
                "--from",
                "https://github.com/me/project",
                "--werkstatt",
                "https://github.com/uellue/werkstatt@main",
                "--claude-token-file",
                token_file,
            ]
        )
        self.assertEqual(s.status, 0, s.out)
        self.assertEqual(
            [a for a in s.asked if a != "delete-claude-token"], CREATE_ORDER[CREATE_ORDER.index("rules") :]
        )
        before = s.out[: s.out.index("[rules")]
        for word in (
            "agent-2",
            "https://github.com/me/project",
            "https://github.com/uellue/werkstatt",
            "b" * 40,
            token_file,
        ):
            self.assertIn(word, before)
        enrol = self.state()["vms"]["agent-2"]["enrolled"]
        self.assertEqual(enrol[enrol.index("--enrol-commit") + 1], "b" * 40)
        self.assertEqual(enrol[enrol.index("--claude-token-file") + 1], token_file)

    def test_the_summary_says_no_claude_token(self):
        s = self.create()
        self.assertEqual(s.status, 0, s.out)
        before = s.out[: s.out.index("[rules")]
        self.assertIn("agent-1", before)
        self.assertIn("https://github.com/me/project", before)
        self.assertRegex(before, r"Claude token: +none")

    def test_the_claude_token_prompt_says_what_and_how(self):
        # Issue 37 (the principal, 2026-12-07: "The claude auth prompt I am at right now is cryptic")
        s = self.create()
        self.assertEqual(s.status, 0, s.out)
        prompt = "[claude-token] Path of the file with the Claude token (Enter: none for now): "
        self.assertIn(prompt, s.out)
        lines = s.out[: s.out.index(prompt)].split("Claude token: none")[0]
        lines = lines[lines.index("[claude-token]") :]
        for words in (
            "Claude Code",
            "logs in",
            "claude setup-token",
            "any machine with Claude Code",
            "logged in to the Claude account",
            "recording",
            "into a file",
            "Enter goes on without",
            "werkstatt-claude",
        ):
            self.assertIn(words, lines)
        self.assertLessEqual(len(lines.strip().splitlines()), 3)

    def test_a_given_file_that_cannot_be_read_is_asked_for(self):
        s = self.create(
            args=[
                "create",
                "-n",
                "agent-1",
                "--from",
                "https://github.com/me/project",
                "--claude-token-file",
                os.path.join(self.tmp, "nosuch"),
            ]
        )
        self.assertEqual(s.status, 0, s.out)
        self.assertIn("cannot read the file", s.out)
        self.assertEqual(s.asked.count("claude-token"), 1)

    def test_a_wrong_answer_makes_nothing(self):
        s = self.create({"fork": "n"})
        self.assertEqual(s.status, 1, s.out)
        self.assertNotIn("egg-bot/project", self.state()["repos"])
        self.assertEqual(s.asked[-1], "fork")
        self.assertIn("Nothing was made", s.last_lines())
        self.assertIn("werkstatt create -n agent-1 --from https://github.com/me/project", s.last_lines())
        self.assertEqual(self.calls("devvm"), [])

    def test_no_at_each_question_stops_there(self):
        for i, name in enumerate(CREATE_ORDER[STEPS_FROM:], STEPS_FROM):
            self.set_state(base_state())
            answer = "" if name == "token" else "n"
            s = self.create({name: answer})
            self.assertEqual(s.status, 1, f"{name}: {s.out}")
            self.assertEqual(s.asked, CREATE_ORDER[: i + 1], name)
            self.assertIn("werkstatt create -n agent-1", s.last_lines())
            self.assertIn("exists", s.last_lines())

    def test_enter_goes_on_at_each_step(self):
        # [D 141: 395, 398]: Enter means yes at a step the person started, shown [Y/n]
        steps = [n for n in CREATE_ORDER[STEPS_FROM:] if n != "token"]
        s = self.create({name: "" for name in steps})
        self.assertEqual(s.status, 0, s.out)
        self.assertEqual(s.asked, CREATE_ORDER)
        for name in steps:
            self.assertRegex(s.out, rf"\[{name}[^\]]*\][^\n]*\[Y/n\] ", name)
        self.assertIn("agent-1", self.state()["vms"])

    def test_the_end_of_input_at_each_step_stops_there(self):
        for i, name in enumerate(CREATE_ORDER[STEPS_FROM:], STEPS_FROM):
            if name == "token":
                continue
            self.set_state(base_state())
            s = self.create(stop_at=name)
            self.assertEqual(s.status, 1, f"{name}: {s.out}")
            self.assertEqual(s.asked, CREATE_ORDER[: i + 1], name)
            self.assertIn("werkstatt create -n agent-1", s.last_lines())

    def test_enter_keeps_a_limit_found(self):
        # [D 141: 398]: setting a new token limit stays Enter = no
        self.change_state(
            lambda st: st["repos"].update(
                {
                    "egg-bot/project": {
                        "id": 2000,
                        "owner": "egg-bot",
                        "name": "project",
                        "fork": True,
                        "parent": "me/project",
                        "has_issues": True,
                        "collaborators": ["me"],
                        "labels": ["idea"],
                        "limit": {"limit": "collaborators_only", "expires_at": "2027-05-01T00:00:00Z"},
                    }
                }
            )
        )
        s = self.create({"limit": "", "token": ""})
        self.assertRegex(s.out, r"\[limit egg-bot/project\] Set a new limit[^\n]*\[y/N\] ")
        self.assertIn("The current limit stays", s.out)
        self.assertEqual(
            self.state()["repos"]["egg-bot/project"]["limit"]["expires_at"], "2027-05-01T00:00:00Z"
        )

    def test_found_done(self):
        def done(st):
            st["repos"]["egg-bot/project"] = {
                "id": 2000,
                "owner": "egg-bot",
                "name": "project",
                "fork": True,
                "parent": "me/project",
                "has_issues": True,
                "collaborators": ["me"],
                "labels": ["idea"],
                "limit": {"limit": "collaborators_only", "expires_at": "2027-05-01T00:00:00Z"},
            }

        self.change_state(done)
        # At [limit], n keeps the current limit and goes on (review of w1, finding 5)
        s = self.create({"limit": "n", "token": ""})
        self.assertEqual(s.status, 1, s.out)
        self.assertEqual(s.asked, ["werkstatt", "claude-token", "rules", "limit", "token"])
        self.assertIn("2027-05-01T00:00:00Z", s.out)
        self.assertIn("The current limit stays", s.out)
        self.assertEqual(
            self.state()["repos"]["egg-bot/project"]["limit"]["expires_at"], "2027-05-01T00:00:00Z"
        )
        for word in ("fork", "issues", "invite", "accept", "label"):
            self.assertRegex(s.out, rf"\[{word} egg-bot/project\][^\n]*(done|already)")

    def test_issues_and_label_say_what_was_done(self):
        # The hallway test of 2026-12-05, point 3: after y, one line each, as the other steps
        s = self.create()
        self.assertEqual(s.status, 0, s.out)
        self.assertIn("[issues egg-bot/project] Issues switched on in egg-bot/project.\n", s.out)
        self.assertIn(
            '[label egg-bot/project] The label "idea" made in egg-bot/project; no issue was opened.\n', s.out
        )

    def test_the_label_step_says_what_the_label_is_for(self):
        # Issue 40 (the principal, 2026-12-07: "Make the label idea on uellue-bot/devvm is worded in a confusing
        # way. I thought it was picking up an issue to implement.")
        s = self.create()
        self.assertEqual(s.status, 0, s.out)
        question = re.search(r"\[label egg-bot/project\][^\n]*?\[Y/n\] ", s.out).group(0)
        for words in (
            'the label "idea"',
            "egg-bot/project",
            "parking ideas",
            "no issue is opened",
            "as egg-bot",
        ):
            self.assertIn(words, question)

    def test_the_label_is_found_done_in_github_s_list_of_labels(self):
        # The hallway test of 2026-12-05, point 3: a second run does not ask [label] again
        s = self.create()
        self.assertEqual(s.status, 0, s.out)
        self.change_state(lambda st: st["repos"]["egg-bot/project"].update(labels=["bug", "Idea"]))
        before = len(self.bot_calls())
        s = self.create()
        self.assertEqual(s.status, 0, s.out)
        self.assertNotIn("label", s.asked)
        self.assertIn('[label egg-bot/project] The label "idea" exists in egg-bot/project: done.', s.out)
        paths = [r["args"] for r in self.bot_calls()[before:]]
        self.assertIn(
            [
                "api",
                "--hostname",
                "github.com",
                "-i",
                "-X",
                "GET",
                "repos/egg-bot/project/labels?per_page=100",
            ],
            paths,
        )
        self.assertFalse([p for p in paths if "repos/egg-bot/project/labels/idea" in p], paths)

    def write_params(self, text):
        with open(os.path.join(self.conf, "enrol-params"), "w") as f:
            f.write(text)

    def test_the_parameter_file_must_match_the_settings(self):
        # Review of w1, finding 5
        self.write_params(
            "bot_name=Egg Bot\nbot_email=222+egg-bot@users.noreply.github.com\nbot_login=other\n"
            "principal_id=111\n"
        )
        s = self.create()
        self.assertEqual(s.status, 1, s.out)
        self.assertIn("bot_login", s.out)
        self.assertIn("principal_login", s.out)
        self.assertNotIn("bot_name", s.out.split("does not match")[1].split("\n")[0])
        self.assertEqual(s.asked, [])
        self.assertEqual(self.records(), [])

    def test_lines_kept_in_the_parameter_file_are_shown_at_enrol(self):
        # Review of w1, finding 5
        self.write_params(
            "bot_name=Egg Bot\nbot_email=222+egg-bot@users.noreply.github.com\nbot_login=egg-bot\n"
            "principal_id=111\nprincipal_login=me\nplugin_dir=plugins/kaizen\n"
        )
        s = self.create()
        self.assertEqual(s.status, 0, s.out)
        self.assertRegex(s.out, r"\[enrol\][^\n]*plugin_dir=plugins/kaizen")

    def test_no_core_file_can_hold_a_token(self):
        # Review of w1, finding 5: RLIMIT_CORE 0 in werkstatt, inherited by every child
        s = self.create()
        self.assertEqual(s.status, 0, s.out)
        for r in self.records():
            self.assertEqual(r["core"][0], 0, r["args"])

    def test_a_second_start_goes_on(self):
        s = self.create(stop_at="enrol")
        self.assertEqual(s.status, 1, s.out)
        self.assertIn("agent-1", self.state()["vms"])
        s = self.create()
        self.assertEqual(s.status, 0, s.out)
        # The steps on GitHub are found done; the limit is shown and asked again (scenario "Found done")
        self.assertEqual(
            s.asked, ["werkstatt", "claude-token", "rules", "limit", "machine", "token", "enrol", "token-in"]
        )
        self.assertIn("agent-1 exists", s.out)
        self.assertIn("made from https://github.com/me/project", s.out)
        self.assertIn("not kept", s.out)
        self.assertIn("https://github.com/settings/personal-access-tokens", s.out)
        self.assertEqual(len([r for r in self.calls("devvm") if "create" in r["args"]]), 1)

    def test_a_second_start_with_another_remote_stops(self):
        self.change_state(lambda st: st.update(vms={"agent-1": {"remote": "https://github.com/me/other"}}))
        s = self.create()
        self.assertEqual(s.status, 1, s.out)
        self.assertIn("https://github.com/me/other", s.out)
        self.assertNotIn("token", s.asked)

    def test_an_interrupt_at_each_question_then_a_second_start(self):
        for name in CREATE_ORDER[STEPS_FROM - 1 :]:
            self.set_state(base_state())
            s = self.create(interrupt_at=name)
            self.assertNotEqual(s.status, 0, f"{name}: {s.out}")
            self.assertIn("werkstatt create -n agent-1", s.last_lines(), name)
            s = self.create()
            self.assertEqual(s.status, 0, f"after an interrupt at {name}: {s.out}")
            self.assertIn("agent-1", self.state()["vms"])


class Upstream(Base):
    def setUp(self):
        super().setUp()
        self.write_settings()

    def test_a_name_that_is_not_a_repositorys(self):
        x = os.path.join(self.home, "x")
        for url in [
            "https://github.com/me/project;touch x",
            "https://github.com/me/../egg-bot/project",
            "https://github.com/me/-x",
            "git@github.com:me/project",
            "https://www.github.com/me/project",
            "https://github.com/me/project//",
            "https://github.com/me/project/.git",
            "https://github.com/.me/project",
        ]:
            s = self.create(args=["create", "-n", "agent-1", "--from", url])
            self.assertNotEqual(s.status, 0, url)
            self.assertIn("https://github.com/OWNER/REPO", s.out, url)
            self.assertEqual(self.calls("gh") + self.calls("devvm"), [], url)
            self.assertFalse(os.path.exists(x))

    def test_a_typed_upstream_is_checked_too(self):
        s = self.create(
            {"from": ["https://github.com/me/project;touch x", "https://github.com/me/project"]},
            args=["create", "-n", "agent-1"],
        )
        self.assertEqual(s.status, 0, s.out)
        self.assertEqual(s.asked.count("from"), 2)
        self.assertNotIn("name", s.asked)

    def test_with_dot_git(self):
        s = self.create(args=["create", "-n", "agent-1", "--from", "https://github.com/me/project.git"])
        self.assertEqual(s.status, 0, s.out)

    def test_a_typo(self):
        s = self.create(args=["create", "-n", "agent-1", "--from", "https://github.com/me/projetc"])
        self.assertEqual(s.status, 1, s.out)
        self.assertIn("GitHub knows no such repository, as seen by the bot", s.out)
        self.assertNotIn("fork", s.asked)
        self.assertEqual(self.calls("devvm"), [])

    def test_a_private_upstream(self):
        self.change_state(
            lambda st: (st["repos"]["me/project"].update(private=True), st.update(private_visible=True))
        )
        s = self.create()
        self.assertEqual(s.status, 1, s.out)
        self.assertIn("uellue-bot/werkstatt#29", s.out)
        self.assertNotIn("fork", s.asked)

    def test_a_second_from(self):
        # Change w2-several-repositories, scenario "A second --from" (question 3); it replaces w1's
        # scenario "Two upstreams"
        s = self.create(
            args=[
                "create",
                "--from",
                "https://github.com/me/project",
                "--from",
                "https://github.com/me/notes",
            ]
        )
        self.assertNotEqual(s.status, 0, s.out)
        self.assertEqual(s.asked, [])
        self.assertIn("primary repository, whose .devvm/ defines the machine", s.out)
        self.assertIn("--add-repo", s.out)
        self.assertEqual(self.records(), [])

    def test_help_fits_one_screen_and_names_the_next_command(self):
        for args, nxt in (
            (["--help"], "werkstatt init"),
            (["init", "--help"], "werkstatt create"),
            (["create", "--help"], "werkstatt-claude"),
        ):
            out = subprocess.run([SCRIPT, *args], env=self.env(), capture_output=True, text=True)
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertLessEqual(len(out.stdout.splitlines()), 24, out.stdout)
            self.assertLessEqual(max(len(line) for line in out.stdout.splitlines()), 100)
            self.assertIn(nxt, out.stdout)
        self.assertEqual(self.records(), [])


class Fork(Base):
    def setUp(self):
        super().setUp()
        self.write_settings()

    def test_a_repository_of_that_name_that_is_not_the_fork(self):
        for repo in (
            {"fork": False, "description": "egg: not a fork"},
            {"fork": True, "parent": "someone/project", "description": "egg: not a fork"},
        ):
            st = base_state()
            st["repos"]["someone/project"] = {"id": 3000, "owner": "someone", "name": "project"}
            st["repos"]["egg-bot/project"] = dict({"id": 2000, "owner": "egg-bot", "name": "project"}, **repo)
            self.set_state(st)
            s = self.create()
            self.assertEqual(s.status, 1, s.out)
            self.assertIn("egg-bot/project", s.out)
            self.assertIn("egg: not a fork", s.out)
            self.assertIn("someone/project" if repo["fork"] else "no parent", s.out)
            self.assertEqual(s.asked, ["werkstatt", "claude-token"])
            self.assertEqual(self.calls("devvm"), [])
            self.assertFalse([r for r in self.calls("gh") if {"POST", "PATCH", "PUT"} & set(r["args"])])

    def test_a_hostile_answer_is_shown_as_data(self):
        st = base_state()
        st["repos"]["egg-bot/project"] = {
            "id": 2000,
            "owner": "egg-bot",
            "name": "project",
            "fork": False,
            "description": "a\x1b[2J\nb\x07c‮",
        }
        self.set_state(st)
        s = self.create()
        self.assertEqual(s.status, 1, s.out)
        self.assertNotIn("\x1b", s.out)
        self.assertNotIn("\x07", s.out)
        self.assertNotIn("‮", s.out)
        line = next(line for line in s.out.splitlines() if "a?[2J" in line or "a\\x1b" in line)
        self.assertIn("b", line)

    def test_the_fork_is_new(self):
        self.change_state(lambda st: st.update(fork_delay=2))
        s = self.create()
        self.assertEqual(s.status, 0, s.out)
        fork = self.state()["repos"]["egg-bot/project"]
        self.assertTrue(fork["fork"])
        posts = [
            r
            for r in self.bot_calls()
            if r["args"][-1:] == ["repos/me/project/forks"] or "repos/me/project/forks" in r["args"]
        ]
        self.assertEqual(len(posts), 1)

    def test_upstream_is_the_bots_own_repository(self):
        st = base_state()
        st["repos"]["egg-bot/project"] = {
            "id": 2000,
            "owner": "egg-bot",
            "name": "project",
            "fork": True,
            "parent": "me/project",
            "has_issues": True,
        }
        self.set_state(st)
        s = self.create(args=["create", "-n", "agent-1", "--from", "https://github.com/egg-bot/project"])
        self.assertEqual(s.status, 0, s.out)
        self.assertNotIn("fork", s.asked)
        self.assertIn("upstream and the work repository are one", s.out)


class Prepare(Base):
    def setUp(self):
        super().setUp()
        self.write_settings()

    def test_the_limit_waits_for_the_invitation(self):
        s = self.create({"accept": "n"})
        self.assertEqual(s.status, 1, s.out)
        self.assertNotIn("limit", self.state()["repos"]["egg-bot/project"])
        self.assertIn("invitation is open", s.last_lines())
        self.assertIn("limit comes after", s.last_lines())

    def test_an_open_invitation_is_found_and_accepted(self):
        self.create({"accept": "n"})
        s = self.create()
        self.assertEqual(s.status, 0, s.out)
        self.assertNotIn("invite", s.asked)
        self.assertIn("accept", s.asked)

    def test_the_limits_date(self):
        s = self.create()
        self.assertEqual(s.status, 0, s.out)
        self.assertIn(
            "egg-bot/project: comments limited to collaborators until 2027-06-04T12:00:00Z", s.last_lines(15)
        )

    def test_the_account_has_a_limit_of_its_own(self):
        self.change_state(lambda st: st.update(account_limit=True))
        s = self.create()
        self.assertEqual(s.status, 0, s.out)
        self.assertIn("a limit set on the bot's account covers the fork", s.out)

    def test_the_invitation_is_accepted_as_the_principal(self):
        self.create()
        accept = [
            r
            for r in self.calls("gh")
            if any(a.startswith("user/repository_invitations/") for a in r["args"])
        ]
        self.assertEqual(len(accept), 1)
        self.assertNotIn("GH_CONFIG_DIR", accept[0]["env"])

    def test_only_the_invitation_to_the_fork_is_accepted(self):
        # Review of w1, finding 3: the principal has another open invitation, listed first; only the
        # one whose repository is the fork, by number, is accepted.
        def other(st):
            st["repos"]["someone/other"] = {
                "id": 4000,
                "owner": "someone",
                "name": "other",
                "invitations": [{"id": 4001, "invitee": "me"}],
            }

        self.change_state(other)
        s = self.create()
        self.assertEqual(s.status, 0, s.out)
        st = self.state()
        self.assertIn("me", st["repos"]["egg-bot/project"]["collaborators"])
        self.assertEqual(st["repos"]["someone/other"]["invitations"], [{"id": 4001, "invitee": "me"}])
        self.assertNotIn("collaborators", st["repos"]["someone/other"])


class AcceptWithoutTheirGh(Base):
    """[accept] when the principal's own gh is not logged in: the link, a confirmation, a check as the
    bot (the principal, 2026-12-05)."""

    LINK = "https://github.com/egg-bot/project/invitations"

    def setUp(self):
        super().setUp()
        self.write_settings()
        self.change_state(lambda st: st.update(principal_gh=None, browser_accepts_after=1))

    def principal_calls(self):
        return [r for r in self.calls("gh") if not r["env"].get("GH_TOKEN")]

    def test_the_link_a_confirmation_and_a_check_as_the_bot(self):
        s = self.create()
        self.assertEqual(s.status, 0, s.out)
        self.assertEqual(s.asked, CREATE_ORDER)
        self.assertIn(self.LINK, s.out)
        self.assertIn("me", self.state()["repos"]["egg-bot/project"]["collaborators"])
        # Your own gh was asked only who is logged in; the check is the bot's
        self.assertEqual(
            {tuple(r["args"]) for r in self.principal_calls()},
            {("api", "--hostname", "github.com", "-i", "-X", "GET", "user")},
        )
        checks = [r for r in self.bot_calls() if r["args"][-1] == "repos/egg-bot/project/collaborators/me"]
        self.assertGreaterEqual(len(checks), 2)  # at [invite], and after the confirmation
        self.assertIn("not logged in", s.out)

    def test_asks_again_while_not_yet_a_collaborator(self):
        self.change_state(lambda st: st.update(browser_accepts_after=2))
        s = self.create()
        self.assertEqual(s.status, 0, s.out)
        self.assertEqual(s.asked.count("accept"), 2)
        self.assertIn("not as a collaborator", s.out)
        self.assertLess(s.asked.index("accept"), s.asked.index("limit"))

    def test_the_answer_no_leaves_the_invitation_open(self):
        s = self.create({"accept": "n"})
        self.assertEqual(s.status, 1, s.out)
        self.assertNotIn("limit", self.state()["repos"]["egg-bot/project"])
        self.assertIn("invitation is open", s.last_lines())

    def test_found_done_when_already_a_collaborator(self):
        self.create({"accept": "n"})
        self.change_state(
            lambda st: st["repos"]["egg-bot/project"].update(invitations=[], collaborators=["me"])
        )
        s = self.create()
        self.assertEqual(s.status, 0, s.out)
        self.assertNotIn("accept", s.asked)
        self.assertIn("[accept egg-bot/project] done.", s.out)

    def test_the_settings_principal_is_checked_as_the_bot(self):
        for settings, words in (
            (SETTINGS.replace("PRINCIPAL_ID='111'", "PRINCIPAL_ID='998'"), ("998", "111")),
            (SETTINGS.replace("PRINCIPAL_LOGIN='me'", "PRINCIPAL_LOGIN='nobody'"), ("nobody",)),
        ):
            self.write_settings(settings)
            s = self.create()
            self.assertEqual(s.status, 1, s.out)
            self.assertEqual(s.asked, [])
            for w in words:
                self.assertIn(w, s.out)
            self.assertIn("werkstatt init", s.out)
            self.assertNotIn("egg-bot/project", self.state()["repos"])

    def test_the_bot_is_never_the_principal(self):
        # With the principal's gh away, a check as the bot would find the bot a "collaborator" of its own fork;
        # by number alone, by login alone (in any case), and both
        for principal_gh in (None, "me"):
            for login, number in (("egg-bot", "222"), ("me", "222"), ("egg-bot", "111"), ("Egg-Bot", "111")):
                self.change_state(lambda st: st.update(principal_gh=principal_gh))
                self.write_settings(
                    SETTINGS.replace("PRINCIPAL_LOGIN='me'", f"PRINCIPAL_LOGIN='{login}'").replace(
                        "PRINCIPAL_ID='111'", f"PRINCIPAL_ID='{number}'"
                    )
                )
                s = self.create()
                self.assertEqual(s.status, 1, s.out)
                self.assertEqual(s.asked, [])
                self.assertIn("names the bot", s.out, (principal_gh, login, number))
                self.assertNotIn("egg-bot/project", self.state()["repos"])

    def test_an_error_of_their_gh_does_not_switch_to_the_browser(self):
        # Review of 603b122, finding 1
        for status in (502, 403):
            self.change_state(lambda st: st.update(principal_gh="me", principal_gh_status=status))
            s = self.create()
            self.assertEqual(s.status, 1, s.out)
            self.assertEqual(s.asked, [])
            self.assertIn(f"Your own gh answered {status}", s.out)
            self.assertNotIn(self.LINK, s.out)
            self.assertNotIn("egg-bot/project", self.state()["repos"])
        self.change_state(lambda st: st.update(principal_gh_status=401))
        s = self.create()
        self.assertEqual(s.status, 0, s.out)
        self.assertIn(self.LINK, s.out)

    def test_an_account_number_that_is_not_one(self):
        # Review of 603b122, finding 2: the bot's lookup of site.env's login
        for odd in (True, -4):
            self.change_state(lambda st: st.update(public_answers={"me": {"login": "me", "id": odd}}))
            s = self.create()
            self.assertEqual(s.status, 1, s.out)
            self.assertEqual(s.asked, [])
            self.assertNotIn("egg-bot/project", self.state()["repos"])

    def test_with_their_gh_logged_in_nothing_changes(self):
        self.change_state(lambda st: st.update(principal_gh="me", browser_accepts_after=None))
        s = self.create()
        self.assertEqual(s.status, 0, s.out)
        self.assertEqual(s.asked, CREATE_ORDER)
        self.assertNotIn(self.LINK, s.out)
        self.assertEqual(
            len(
                [
                    r
                    for r in self.principal_calls()
                    if any(a.startswith("user/repository_invitations/") for a in r["args"])
                ]
            ),
            1,
        )


class Token(Base):
    def setUp(self):
        super().setUp()
        self.write_settings()

    def link(self, out):
        return next(
            w for w in out.split() if w.startswith("https://github.com/settings/personal-access-tokens/new")
        )

    def test_the_link_holds_no_secret(self):
        s = self.create()
        link = self.link(s.out)
        query = urllib.parse.parse_qs(urllib.parse.urlsplit(link).query)
        self.assertEqual(query["name"], ["agent-1"])
        self.assertEqual(query["target_name"], ["egg-bot"])
        self.assertEqual(query["expires_in"], ["30"])
        for p in ("contents", "issues", "pull_requests", "workflows"):
            self.assertEqual(query[p], ["write"])
        for p in (
            "actions",
            "code_quality",
            "statuses",
            "vulnerability_alerts",
            "deployments",
            "security_events",
            "repository_advisories",
        ):
            self.assertEqual(query[p], ["read"])
        self.assertEqual(
            set(query),
            {
                "name",
                "description",
                "target_name",
                "expires_in",
                "contents",
                "issues",
                "pull_requests",
                "workflows",
                "actions",
                "code_quality",
                "statuses",
                "vulnerability_alerts",
                "deployments",
                "security_events",
                "repository_advisories",
            },
        )
        self.assertNotIn(ADMIN, link)
        # Issue 67: one token for every repository of the bot; GitHub's form takes no parameter for the
        # repository access ("Managing your personal access tokens", read 2026-12-07), so create says what to choose
        self.assertIn('choose "All repositories"', s.out)
        self.assertNotIn("Only select repositories", s.out)
        self.assertIn("can push to every fork of egg-bot", s.out)
        self.assertIn(
            "an upstream that egg-bot owns is one of its repositories, and it can write there too", s.out
        )

    def test_the_token_is_pasted_once(self):
        s = self.create()
        self.assertEqual(s.status, 0, s.out)
        self.assertNotIn(GOOD, s.out)
        for r in self.records():
            self.assertNotIn(GOOD, json.dumps(r["args"]), r["args"])
            env = {k: v for k, v in r["env"].items() if v == GOOD or GOOD in v}
            if env:
                # Only the checks of the token, by gh in a scratch configuration, get it, as GH_TOKEN
                self.assertEqual(list(env), ["GH_TOKEN"], r["args"])
                self.assertEqual(r["prog"], "gh")
                self.assertEqual(r["args"][0], "api")
                self.assertNotEqual(r["env"].get("GH_CONFIG_DIR"), os.path.join(self.conf, "gh"))
            if GOOD in r["stdin"]:
                self.assertEqual(r["args"][:3], ["-n", "agent-1", "ssh"])
                self.assertIn("gh auth login", " ".join(r["args"]))
        self.assertEqual(self.state()["vms"]["agent-1"]["gh_token"], GOOD)
        self.assertIn("snapshots", s.out)
        self.assertNotIn(GOOD, json.dumps(self.state()["vms"]["agent-1"]["enrolled"]))
        for root, _, files in os.walk(self.home):
            for name in files:
                with open(os.path.join(root, name), errors="replace") as f:
                    self.assertNotIn(GOOD, f.read(), name)

    def test_the_token_is_not_echoed_at_a_terminal(self):
        s = self.create(tty=True)
        self.assertEqual(s.status, 0, s.out)
        self.assertNotIn(GOOD, s.out)
        self.assertEqual(self.state()["vms"]["agent-1"]["gh_token"], GOOD)

    def test_a_token_that_is_not_the_machines(self):
        for bad, said in (
            ("ghp_CLASSIC0123456789", "not a fine-grained token"),
            ("github_pat_OTHER0123456789", "not a token of egg-bot"),
            ("github_pat_NOWRITE0123456789", "no write access to egg-bot/project"),
        ):
            self.set_state(base_state())
            s = self.create({"token": [bad, GOOD]})
            self.assertEqual(s.status, 0, s.out)
            self.assertIn(said, s.out)
            self.assertEqual(s.asked.count("token"), 2)
            self.assertNotIn(bad, s.out)
            self.assertEqual(self.state()["vms"]["agent-1"]["gh_token"], GOOD)

    def test_what_the_token_check_proves_is_said(self):
        # Review of w1, finding 4: permissions.push may be the account's role, not the token's grant
        # (GitHub's documentation of "Get a repository" does not say, read 2026-12-04); the output
        # says so and names werkstatt-done's push to the fork as the check of the grant.
        s = self.create()
        self.assertEqual(s.status, 0, s.out)
        self.assertIn("may be the bot's role on the fork, not what the token grants", s.out)
        self.assertIn("werkstatt-done", s.out[: s.out.index("[machine]")])

    def test_an_empty_line_stops(self):
        s = self.create({"token": ""})
        self.assertEqual(s.status, 1, s.out)
        # devvm was asked only whether the machine exists
        self.assertEqual([r["args"] for r in self.calls("devvm")], [["-n", "agent-1", "status"]])

    def test_the_end_date(self):
        s = self.create()
        self.assertIn(ENDS, s.out)
        self.assertNotIn("more than 30 days", s.out)
        self.set_state(base_state())
        s = self.create({"token": "github_pat_LONG0123456789"})
        self.assertIn(ENDS_LATE, s.out)
        self.assertIn("more than 30 days", s.out)

    # Issue 83 (the principal, 2026-12-08: "we don't flat out refuse, but we DO warn if the token has
    # 'dangerous' capabilities or also missing core capabilities such as issues, push, etc."): a finding is
    # named per fork and asked about once more; only y goes on.
    def token_with(self, perms):
        token = "github_pat_PERMS0123456789"
        self.change_state(
            lambda st: st["tokens"].update(
                {token: {"login": "egg-bot", "repos": ["egg-bot/project"], "perms": perms}}
            )
        )
        return token

    def test_a_token_with_administration(self):
        token = self.token_with(
            {"contents": "write", "issues": "write", "pull_requests": "write", "administration": "write"}
        )
        saved = self.state()
        s = self.create({"token": token, "token-permissions": "y"})
        self.assertEqual(s.status, 0, s.out)
        self.assertEqual(s.asked[s.asked.index("token") + 1], "token-permissions")
        self.assertIn("[token]   egg-bot/project: has Administration (to read, and perhaps to write", s.out)
        self.assertIn("lift the limit on comments", s.out)
        self.assertNotIn("lacks", s.out)
        self.assertIn("Not checked:", s.out[: s.out.index("[token-permissions]")])
        self.assertEqual(self.state()["vms"]["agent-1"]["gh_token"], token)
        # Enter stops before the machine is made; the token is not sent ([D 141: 398]: Enter = no here)
        self.set_state(saved)
        s = self.create({"token": token, "token-permissions": ""})
        self.assertEqual(s.status, 1, s.out)
        self.assertRegex(s.out, r"\[token-permissions\][^\n]*\[y/N\] ")
        self.assertIn("Stopped at [token-permissions]", s.out)
        self.assertNotIn("machine", s.asked)
        self.assertEqual([r["args"] for r in self.calls("devvm")][-1], ["-n", "agent-1", "status"])
        self.assertNotIn("vms", self.state())
        self.assertIn("A token pasted in this run was not kept here", s.out)

    def test_a_token_without_issues(self):
        token = self.token_with({"contents": "write", "pull_requests": "write"})
        s = self.create({"token": token, "token-permissions": "y"})
        self.assertEqual(s.status, 0, s.out)
        self.assertIn("[token]   egg-bot/project: lacks write access to issues", s.out)
        self.assertNotIn("pull requests;", s.out)
        self.assertNotIn(
            "has ", s.out[s.out.index("[token] The token's permissions") : s.out.index("[token-permissions]")]
        )

    def test_a_token_check_github_did_not_answer(self):
        # A 403 for a rate limit is no "has not" and no "lacks"; another answer is said as it is
        self.change_state(
            lambda st: st.update(
                {"rate_limited": ["repos/egg-bot/project/hooks", "repos/egg-bot/project/pulls"]}
            )
        )
        s = self.create({"token-permissions": "y"})
        self.assertEqual(s.status, 0, s.out)
        self.assertIn(
            "[token]   egg-bot/project: whether it has Webhooks could not be checked (GitHub answered 403)",
            s.out,
        )
        self.assertIn(
            "[token]   egg-bot/project: write access to pull requests could not be checked "
            "(GitHub answered 403)",
            s.out,
        )
        self.assertNotIn("lacks", s.out)

    def test_a_token_with_the_links_permissions(self):
        s = self.create()
        self.assertEqual(s.status, 0, s.out)
        self.assertNotIn("token-permissions", s.asked)
        # Nothing more is said than without the check: the lines of [token] are those of before issue 83
        step = s.out[s.out.index("[token]") : s.out.index("[machine]")]
        self.assertEqual(
            re.findall(r"^\[token\] (\S+ \S+)", step, re.MULTILINE),
            ["Open this", "There, under", "The token", "Paste the", "The token"],
        )  # "Checked" follows the prompt
        # The probes were made, each a read or a POST without a body, which GitHub refuses without acting
        probes = [r["args"][4:] for r in self.calls("gh") if r["env"].get("GH_TOKEN") == GOOD]
        for want in (
            ["-X", "GET", "repos/egg-bot/project/interaction-limits"],
            ["-X", "GET", "repos/egg-bot/project/actions/secrets"],
            ["-X", "GET", "repos/egg-bot/project/hooks"],
            ["-X", "POST", "repos/egg-bot/project/issues"],
            ["-X", "POST", "repos/egg-bot/project/pulls"],
            ["-X", "GET", "user/keys"],
            ["-X", "GET", "user/gpg_keys"],
        ):
            self.assertIn(want, probes)
        for p in probes:
            self.assertEqual(len(p), 3, p)
            self.assertIn(p[1], ("GET", "POST"), p)


class Machine(Base):
    def setUp(self):
        super().setUp()
        self.write_settings()

    def test_a_branch_is_resolved_before_anything_runs(self):
        s = self.create(
            args=[
                "create",
                "-n",
                "agent-1",
                "--from",
                "https://github.com/me/project",
                "--werkstatt",
                "https://github.com/uellue/werkstatt@main",
            ]
        )
        self.assertEqual(s.status, 0, s.out)
        # --werkstatt is not asked (issue 36); the summary before the first step shows the commit
        self.assertNotIn("werkstatt", s.asked)
        self.assertRegex(s.out[: s.out.index("[rules")], r"Werkstatt: [^\n]*" + "b" * 40)
        enrol = self.state()["vms"]["agent-1"]["enrolled"]
        self.assertEqual(enrol[enrol.index("--enrol-commit") + 1], "b" * 40)

    def test_the_bots_own_werkstatt_is_said(self):
        self.change_state(
            lambda st: st["remotes"].update(
                {"https://github.com/egg-bot/werkstatt": {"refs/heads/build": "c" * 40}}
            )
        )
        s = self.create({"werkstatt": "https://github.com/egg-bot/werkstatt@build"})
        self.assertEqual(s.status, 0, s.out)
        self.assertIn("agents write", s.out)

    def test_a_reference_that_does_not_exist(self):
        s = self.create(
            args=[
                "create",
                "-n",
                "agent-1",
                "--from",
                "https://github.com/me/project",
                "--werkstatt",
                "https://github.com/uellue/werkstatt@nosuch",
            ]
        )
        self.assertEqual(s.status, 1, s.out)
        self.assertNotIn("fork", s.asked)
        self.assertNotIn("egg-bot/project", self.state()["repos"])

    def test_devvm_stops(self):
        self.change_state(lambda st: st.update(devvm_create_status=1))
        s = self.create()
        self.assertEqual(s.status, 1, s.out)
        self.assertEqual(s.asked[-1], "machine")
        self.assertFalse([r for r in self.calls("devvm") if "setup-dev" in r["args"]])
        self.assertIn("egg-bot/project", s.last_lines())

    def test_the_enrolment_fails(self):
        self.change_state(lambda st: st.update(enrol_status=3))
        s = self.create()
        self.assertEqual(s.status, 3, s.out)
        self.assertNotIn("token-in", s.asked)

    def test_devvm_gets_no_token_variable(self):
        self.change_state(lambda st: st["tokens"].update({"gho_x": {"login": "me"}}))
        s = self.create(env_extra={"GH_TOKEN": "gho_x", "GH_CONFIG_DIR": "/elsewhere"})
        self.assertEqual(s.status, 0, s.out)
        for r in self.calls("devvm"):
            for var in ("GH_CONFIG_DIR", "GH_TOKEN", "GITHUB_TOKEN"):
                self.assertNotIn(var, r["env"])


class Backend(Base):
    """werkstatt create --backend libvirt|podman|docker (change containers, decision 13; E96): passed to devvm
    create, and for a container the tool and devvm checked before any step on GitHub."""

    ARGS = ["create", "-n", "agent-1", "--from", "https://github.com/me/project"]

    def setUp(self):
        super().setUp()
        self.write_settings()

    def no_github_step(self, s):
        self.assertNotIn("fork", s.asked)
        self.assertNotIn("egg-bot/project", self.state()["repos"])
        self.assertFalse([r for r in self.calls("devvm") if "create" in r["args"]])

    def test_the_backend_reaches_devvm_create(self):
        for backend in ("podman", "docker", "libvirt"):
            with self.subTest(backend=backend):
                self.set_state(base_state())
                s = self.create(args=self.ARGS + ["--backend", backend])
                self.assertEqual(s.status, 0, s.out)
                self.assertEqual(s.asked, CREATE_ORDER)
                self.assertEqual(
                    self.state()["vms"]["agent-1"]["create_args"],
                    ["--agent", "--from", "https://github.com/me/project", "--backend", backend],
                )
                self.assertRegex(s.out[: s.out.index("[rules")], rf"Backend: +{backend}\n")
                self.assertRegex(s.out, rf"\[machine\][^\n]*create --agent --from \S+ --backend {backend}")
                checked = [r["args"] for r in self.calls(backend)]
                self.assertEqual(checked, [] if backend == "libvirt" else [["ps", "-q"]])

    def test_the_gpu_reaches_devvm_create(self):
        """--gpu for a container agent machine (the principal, 2026-12-14, items 111, 115, 116): passed to devvm
        create, shown in the summary and kept in the command to run again."""
        for backend in ("podman", "docker"):
            with self.subTest(backend=backend):
                self.set_state(base_state())
                s = self.create(args=self.ARGS + ["--backend", backend, "--gpu"])
                self.assertEqual(s.status, 0, s.out)
                self.assertEqual(
                    self.state()["vms"]["agent-1"]["create_args"],
                    ["--agent", "--from", "https://github.com/me/project", "--backend", backend, "--gpu"],
                )
                self.assertRegex(s.out[: s.out.index("[rules")], r"GPU: +all of the host's NVIDIA GPUs\n")

    def test_the_gpu_is_refused_for_libvirt_and_twice(self):
        for extra, why in (
            (["--backend", "libvirt", "--gpu"], "--gpu is for a container"),
            (["--backend", "podman", "--gpu", "--gpu"], "takes --gpu once"),
        ):
            with self.subTest(extra=extra):
                s = self.create(args=self.ARGS + extra)
                self.assertEqual(s.status, 2, s.out)
                self.assertEqual(s.asked, [])
                self.assertIn(why, s.out)
                self.assertIn("Nothing was made", s.out)
                self.assertEqual(self.records(), [])

    def test_without_gpu_none_is_asked_for(self):
        s = self.create(args=self.ARGS + ["--backend", "podman"])
        self.assertEqual(s.status, 0, s.out)
        self.assertNotIn("--gpu", self.state()["vms"]["agent-1"]["create_args"])
        self.assertNotIn("GPU:", s.out)

    def test_without_backend_devvm_chooses(self):
        s = self.create()
        self.assertEqual(s.status, 0, s.out)
        self.assertEqual(
            self.state()["vms"]["agent-1"]["create_args"],
            ["--agent", "--from", "https://github.com/me/project"],
        )
        self.assertRegex(
            s.out[: s.out.index("[rules")], r"Backend: +devvm's default \(DEVVM_BACKEND, else libvirt\)"
        )
        self.assertEqual(self.calls("podman") + self.calls("docker"), [])

    def test_an_unknown_or_repeated_backend_is_refused(self):
        for extra, why in (
            (["--backend", "lxc"], "--backend takes libvirt, podman or docker"),
            (["--backend", "podman", "--backend", "docker"], "takes --backend once"),
        ):
            with self.subTest(extra=extra):
                s = self.create(args=self.ARGS + extra)
                self.assertEqual(s.status, 2, s.out)
                self.assertEqual(s.asked, [])
                self.assertIn(why, s.out)
                self.assertIn("Nothing was made", s.out)
                self.assertEqual(self.records(), [])

    def test_a_tool_that_is_not_installed(self):
        os.remove(os.path.join(self.stubs, "docker"))
        folder = os.path.join(self.tmp, "only")
        os.mkdir(folder)
        os.symlink(sys.executable, os.path.join(folder, "python3"))
        for name in ("gh", "devvm", "git", "curl", "podman"):
            os.symlink(os.path.join(self.stubs, name), os.path.join(folder, name))
        s = self.create(args=self.ARGS + ["--backend", "docker"], env_extra={"PATH": folder})
        self.assertEqual(s.status, 1, s.out)
        self.assertIn("Docker is not installed", s.out)
        self.assertIn("sudo apt install docker.io", s.out)
        self.no_github_step(s)
        self.assertIn("--backend docker", s.last_lines())  # the command to run again

    def test_a_tool_that_does_not_answer(self):
        said = "permission denied while trying to connect to the Docker daemon socket"
        self.change_state(lambda st: st.update(tool_fails={"docker": [1, said]}))
        s = self.create(args=self.ARGS + ["--backend", "docker"])
        self.assertEqual(s.status, 1, s.out)
        self.assertIn("Docker does not answer", s.out)
        self.assertIn(said, s.out)
        self.assertIn("usermod -aG docker", s.out)
        self.assertIn("as good as root", s.out)
        self.no_github_step(s)
        # Podman's words are shown too, without the group's hint
        self.set_state(base_state())
        self.change_state(
            lambda st: st.update(tool_fails={"podman": [125, "Error: cannot set up namespace"]})
        )
        s = self.create(args=self.ARGS + ["--backend", "podman"])
        self.assertEqual(s.status, 1, s.out)
        self.assertIn("Podman does not answer", s.out)
        self.assertIn("cannot set up namespace", s.out)
        self.assertNotIn("usermod", s.out)
        self.no_github_step(s)

    def test_a_devvm_without_backends(self):
        self.change_state(lambda st: st.update(devvm_without_backends=True))
        s = self.create(args=self.ARGS + ["--backend", "podman"])
        self.assertEqual(s.status, 1, s.out)
        self.assertIn("this devvm makes no containers", s.out)
        self.no_github_step(s)
        probe = [r for r in self.calls("devvm") if r["args"] == ["ls", "-a"]]
        self.assertEqual(len(probe), 1)
        self.assertEqual(probe[0]["cwd"], "/")
        self.assertEqual([k for k in probe[0]["env"] if k.startswith("GIT_")], [])

    def test_a_devvm_whose_ls_fails_is_quoted(self):
        """devvm's ls -a lists what answered and fails while libvirt does not answer (rebase onto distros): its
        words, not "makes no containers", as devvm create would refuse with them too."""
        said = [
            "libvirt is installed but not running: qemu:///system does not answer. Start it:",
            "    sudo systemctl start libvirtd",
        ]
        self.change_state(lambda st: st.update(devvm_ls_fails=said))
        s = self.create(args=self.ARGS + ["--backend", "podman"])
        self.assertEqual(s.status, 1, s.out)
        self.assertNotIn("makes no containers", s.out)
        self.assertIn("devvm ls -a failed", s.out)
        self.assertIn("    sudo systemctl start libvirtd", s.out)
        self.no_github_step(s)

    def test_a_devvm_whose_ls_fails_with_words_on_stdout_is_quoted(self):
        """ls prints its notes below the table, to stdout; a libvirt that fails otherwise than "not running" (an
        authentication error, say) leaves stderr empty (review 4 of the change, finding 1)."""
        note = (
            "libvirt (qemu:///system) did not answer, so its VMs are not listed: error: authentication failed"
        )
        self.change_state(lambda st: st.update(devvm_ls_notes=[note], devvm_ls_fails=[]))
        s = self.create(args=self.ARGS + ["--backend", "podman"])
        self.assertEqual(s.status, 1, s.out)
        self.assertIn("devvm ls -a failed", s.out)
        self.assertIn("error: authentication failed", s.out)
        self.no_github_step(s)

    def test_a_second_start_names_the_backend(self):
        s = self.create(args=self.ARGS + ["--backend", "podman"], stop_at="machine")
        self.assertIn("--backend podman", s.last_lines())
        s = self.create(args=self.ARGS + ["--backend", "podman"])
        self.assertEqual(s.status, 0, s.out)
        self.assertEqual(self.state()["vms"]["agent-1"]["create_args"][-2:], ["--backend", "podman"])


class Mutants(Base):
    """Tests for mutants that survived the review of w1."""

    def setUp(self):
        super().setUp()
        self.write_settings()

    def test_the_principals_gh_gets_no_gh_config_dir_of_the_environment(self):
        s = self.create(env_extra={"GH_CONFIG_DIR": os.path.join(self.tmp, "elsewhere")})
        self.assertEqual(s.status, 0, s.out)
        for r in self.calls("gh"):
            if r["env"].get("GH_TOKEN") not in (GOOD, ADMIN):  # the bot's calls have a scratch folder
                self.assertIsNone(r["env"].get("GH_CONFIG_DIR"), r["args"])
            else:
                self.assertNotEqual(r["env"].get("GH_CONFIG_DIR"), os.path.join(self.tmp, "elsewhere"))

    def test_what_comes_back_at_token_in_is_printable(self):
        self.change_state(lambda st: st.update(token_in_output="from the machine \x1b]0;title\x07\x1b[2J\n"))
        s = self.create()
        self.assertEqual(s.status, 0, s.out)
        self.assertIn("from the machine ?]0;title??[2J", s.out)
        self.assertNotIn("\x1b", s.out)

    # Issue 39 (the principal, 2026-12-07): "Yes, offering to make it readable for user only is friendlier";
    # "~" is expanded; "it would be nice to offer deleting the file. In many cases it will just be a
    # temporary file."

    def claude_token_file(self, mode=0o600, name="claude-token"):
        f = os.path.join(self.home, name)
        with open(f, "w") as fh:
            fh.write("sk-ant-x\n")
        os.chmod(f, mode)
        return f

    def enrolled_token_file(self):
        enrol = self.state()["vms"]["agent-1"]["enrolled"]
        return enrol[enrol.index("--claude-token-file") + 1] if "--claude-token-file" in enrol else None

    def test_a_file_others_can_read_is_made_yours_only_on_yes(self):
        for mode in (0o640, 0o604, 0o644):
            for answer in ("", "y"):
                self.set_state(base_state())
                f = self.claude_token_file(mode)
                s = self.create({"claude-token": f, "claude-token-mode": answer})
                self.assertEqual(s.status, 0, s.out)
                self.assertRegex(
                    s.out, r"\[claude-token-mode\][^\n]*readable for you only \(chmod 600\)\? \[Y/n\] "
                )
                self.assertEqual(stat.S_IMODE(os.stat(f).st_mode), 0o600, oct(mode))
                self.assertEqual(s.asked.count("claude-token"), 1)
                self.assertEqual(self.enrolled_token_file(), f)

    def test_the_answer_no_asks_for_another_file(self):
        f = self.claude_token_file(0o644)
        s = self.create({"claude-token": [f, ""], "claude-token-mode": "n"})
        self.assertEqual(s.status, 0, s.out)
        self.assertEqual(s.asked.count("claude-token"), 2)
        self.assertEqual(stat.S_IMODE(os.stat(f).st_mode), 0o644)
        self.assertIsNone(self.enrolled_token_file())

    def test_a_given_file_others_can_read_is_offered_too(self):
        f = self.claude_token_file(0o640)
        s = self.create(
            {"claude-token-mode": ""},
            args=[
                "create",
                "-n",
                "agent-1",
                "--from",
                "https://github.com/me/project",
                "--claude-token-file",
                f,
            ],
        )
        self.assertEqual(s.status, 0, s.out)
        self.assertNotIn("claude-token", s.asked)
        self.assertEqual(stat.S_IMODE(os.stat(f).st_mode), 0o600)
        self.assertEqual(self.enrolled_token_file(), f)

    def test_a_tilde_is_expanded(self):
        f = self.claude_token_file()
        for typed in ("~/claude-token", "~"):
            self.set_state(base_state())
            if typed == "~":  # ~ alone is the home folder, which is no file: asked again
                s = self.create({"claude-token": [typed, ""]})
                self.assertEqual(s.status, 0, s.out)
                self.assertIn(f"cannot read the file {self.home}", s.out)
                continue
            s = self.create({"claude-token": typed})
            self.assertEqual(s.status, 0, s.out)
            self.assertEqual(self.enrolled_token_file(), f)
        self.set_state(base_state())
        s = self.create(
            args=[
                "create",
                "-n",
                "agent-1",
                "--from",
                "https://github.com/me/project",
                "--claude-token-file",
                "~/claude-token",
            ]
        )
        self.assertEqual(s.status, 0, s.out)
        self.assertEqual(self.enrolled_token_file(), f)

    def test_the_file_is_offered_for_deletion_after_the_enrolment(self):
        f = self.claude_token_file()
        s = self.create({"claude-token": f, "delete-claude-token": "y"})
        self.assertEqual(s.status, 0, s.out)
        self.assertFalse(os.path.exists(f))
        self.assertLess(s.asked.index("enrol"), s.asked.index("delete-claude-token"))
        offer = re.search(r"([^\n]*\n)?[^\n]*\[delete-claude-token\][^\n]*\[y/N\] ", s.out).group(0)
        self.assertIn("agent-1", offer)
        self.assertIn(f, offer)
        self.set_state(base_state())
        f = self.claude_token_file()
        s = self.create({"claude-token": f})  # Enter keeps it
        self.assertEqual(s.status, 0, s.out)
        self.assertTrue(os.path.exists(f))
        self.assertIn("delete-claude-token", s.asked)

    def test_no_deletion_is_offered_without_a_file_or_after_a_failed_enrolment(self):
        s = self.create()
        self.assertNotIn("delete-claude-token", s.asked)
        self.set_state(base_state())
        self.change_state(lambda st: st.update(enrol_status=3))
        f = self.claude_token_file()
        s = self.create({"claude-token": f})
        self.assertNotIn("delete-claude-token", s.asked)
        self.assertTrue(os.path.exists(f))

    # Review of the field-test fixes, finding 1: never through a link, and only the file that was chosen

    def test_a_link_is_refused_and_its_target_left_alone(self):
        target = self.claude_token_file(0o644, "target")
        link = os.path.join(self.home, "link")
        os.symlink(target, link)
        for args in (
            None,
            [
                "create",
                "-n",
                "agent-1",
                "--from",
                "https://github.com/me/project",
                "--claude-token-file",
                link,
            ],
        ):
            self.set_state(base_state())
            s = self.create({"claude-token": [link, ""] if args is None else ""}, args=args)
            self.assertEqual(s.status, 0, s.out)
            self.assertIn("symbolic link", s.out)
            self.assertNotIn("claude-token-mode", s.asked)
            self.assertEqual(stat.S_IMODE(os.stat(target).st_mode), 0o644)
            self.assertIsNone(self.enrolled_token_file())

    def test_a_file_put_at_the_path_meanwhile_is_not_deleted(self):
        for swap in ("file", "link"):
            self.set_state(base_state())
            f = self.claude_token_file()
            other = self.claude_token_file(name="other")
            self.change_state(lambda st: st.update(swap_token_file=[f, "file" if swap == "file" else other]))
            s = self.create({"claude-token": f, "delete-claude-token": "y"})
            self.assertEqual(s.status, 0, s.out)
            self.assertTrue(os.path.lexists(f), swap)
            self.assertTrue(os.path.exists(other), swap)
            self.assertIn("not the file chosen", s.out)
            self.assertNotIn(f"{f} deleted", s.out)
            os.unlink(f)

    def test_the_scratch_folder_of_the_token_check_is_removed(self):
        scratch = os.path.join(self.tmp, "scratch")
        os.mkdir(scratch)
        s = self.create(env_extra={"TMPDIR": scratch})
        self.assertEqual(s.status, 0, s.out)
        used = {r["env"]["GH_CONFIG_DIR"] for r in self.calls("gh") if r["env"].get("GH_TOKEN") == GOOD}
        self.assertTrue(used and all(u.startswith(scratch) for u in used), used)
        self.assertEqual(os.listdir(scratch), [])

    def test_the_wait_for_the_fork_ends(self):
        # In this process, with the wait shortened: GitHub never reports the fork
        import contextlib
        import importlib.machinery
        import importlib.util
        import io

        loader = importlib.machinery.SourceFileLoader("werkstatt_wait", SCRIPT)
        spec = importlib.util.spec_from_loader("werkstatt_wait", loader)
        m = importlib.util.module_from_spec(spec)
        loader.exec_module(m)
        self.assertEqual(m.FORK_WAIT, 300)  # five minutes
        m.FORK_WAIT, m.FORK_POLL = 0.3, 0.05
        calls = []

        def gh_api(who, path, method="GET", fields=(), token=None):
            calls.append((method, path))
            return (202, {}, {}) if method == "POST" else (404, {}, {"message": "Not Found"})

        m.gh_api = gh_api
        m.confirm = lambda name, text: None
        c = m.Create(
            {
                "WERKSTATT_BOT_LOGIN": "egg-bot",
                "WERKSTATT_BOT_ID": "222",
                "WERKSTATT_PRINCIPAL_LOGIN": "me",
                "WERKSTATT_PRINCIPAL_ID": "111",
            }
        )
        r = m.Repo("https://github.com/me/project")
        r.own, r.fork, r.fork_full, r.up_id = False, None, "egg-bot/project", 1000
        with contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(m.Stop) as stop:
                c.step_fork(r)
        self.assertIn("within", str(stop.exception))
        self.assertGreater(len(calls), 2)
        self.assertLess(len(calls), 40)


class Questions(unittest.TestCase):
    """yes and confirm, in this process, with standard input given as text."""

    @classmethod
    def setUpClass(cls):
        import importlib.machinery
        import importlib.util

        loader = importlib.machinery.SourceFileLoader("werkstatt_questions", SCRIPT)
        spec = importlib.util.spec_from_loader("werkstatt_questions", loader)
        cls.m = importlib.util.module_from_spec(spec)
        loader.exec_module(cls.m)

    def answer(self, call, text):
        import contextlib
        import io
        from unittest import mock

        with mock.patch.object(sys, "stdin", io.StringIO(text)), contextlib.redirect_stdout(io.StringIO()):
            return call()

    def test_yes_takes_only_y(self):
        self.assertTrue(self.answer(lambda: self.m.yes("q", "Go?"), "y\n"))
        for typed in ("\n", "Y\n", "yes\n", "n\n"):
            with self.subTest(typed=typed):
                self.assertFalse(self.answer(lambda: self.m.yes("q", "Go?"), typed))

    def test_confirm_with_why_stops_with_it_at_the_end_of_the_input(self):
        for typed in ("", "n\n"):
            with self.subTest(typed=typed):
                with self.assertRaises(self.m.Stop) as stop:
                    self.answer(
                        lambda: self.m.confirm("principal", "Take it?", "Nothing was written."), typed
                    )
                self.assertEqual(str(stop.exception), "Stopped at [principal]. Nothing was written.")

    def test_confirm_without_why_at_the_end_of_the_input(self):
        with self.assertRaises(self.m.Stop) as stop:
            self.answer(lambda: self.m.confirm("machine", "Make it?"), "")
        self.assertEqual(str(stop.exception), "The input ended.")


class Done(Base):
    def setUp(self):
        super().setUp()
        self.write_settings()

    def test_the_last_step_is_werkstatt_done(self):
        s = self.create()
        self.assertEqual(s.status, 0, s.out)
        self.assertIn("passed  a push to upstream is refused", s.out)
        self.assertIn("passed  a push to the fork is allowed", s.out)
        tail = s.last_lines(15)
        for word in (
            "agent-1",
            "https://github.com/me/project",
            "egg-bot/project",
            STABLE,
            "2027-06-04T12:00:00Z",
            ENDS,
            "werkstatt-claude",
            "Not checked",
        ):
            self.assertIn(word, tail)

    def test_the_check_fails(self):
        self.change_state(
            lambda st: st.update(done_status=1, done_lines=["FAILED  a push to upstream \x1b[31m"])
        )
        s = self.create()
        self.assertEqual(s.status, 1, s.out)
        self.assertIn("exists and is not ready", s.last_lines())
        self.assertNotIn("\x1b", s.out)


# Change w2-several-repositories: create with --add-repo, and werkstatt add. Scenarios cited are
# those of openspec/changes/w2-several-repositories/specs/several-repositories/spec.md.

BOTH = "github_pat_11BOTH_machine_token_0123456789"
PROJECT, LIB = "https://github.com/me/project", "https://github.com/me/lib"


def several_state():
    st = base_state()
    st["users"]["other"] = {"id": 444}
    for owner, name, rid in (
        ("me", "lib", 1001),
        ("someone", "lib", 1002),
        ("me", "utils", 1003),
        ("other", "utils", 1004),
        ("me", "crawler", 1005),
    ):
        st["repos"][f"{owner}/{name}"] = {
            "id": rid,
            "owner": owner,
            "name": name,
            "private": False,
            "has_issues": True,
            "description": name,
        }
    st["tokens"][BOTH] = {"login": "egg-bot", "repos": ["egg-bot/project", "egg-bot/lib"], "expires": ENDS}
    st["tokens"]["github_pat_11SOMEONE_lib_token_0123456789"] = {
        "login": "egg-bot",
        "repos": ["egg-bot/project", "egg-bot/lib"],
        "expires": ENDS,
    }
    return st


class SeveralRepositories(Base):
    def setUp(self):
        super().setUp()
        self.write_settings()
        self.set_state(several_state())

    def create_two(self, answers=None, add=LIB, **kw):
        a = {"token": BOTH}
        a.update(answers or {})
        return self.create(a, args=["create", "-n", "agent-1", "--from", PROJECT, "--add-repo", add], **kw)

    def machine_params(self, name="agent-1"):
        with open(os.path.join(self.conf, "machines", f"{name}.params")) as f:
            return f.read()

    def test_devvm_gives_no_next_hints_in_the_middle_of_create(self):
        # Issue 46: create runs setup-dev itself, so devvm's "Next: ... setup-dev" would read like an instruction
        s = self.create_two()
        self.assertEqual(s.status, 0, s.out)
        made = [r for r in self.calls("devvm") if r["args"][2:3] in (["create"], ["add-work"], ["setup-dev"])]
        self.assertEqual(len(made), 3, [r["args"] for r in made])
        for r in made:
            self.assertEqual(r["env"].get("DEVVM_NEXT_HINTS"), "0", r["args"])

    def test_two_repositories(self):
        s = self.create_two()
        self.assertEqual(s.status, 0, s.out)
        st = self.state()
        for fork in ("egg-bot/project", "egg-bot/lib"):
            self.assertTrue(st["repos"][fork]["has_issues"], fork)
            self.assertIn("me", st["repos"][fork]["collaborators"], fork)
            self.assertEqual(st["repos"][fork]["labels"], ["idea"], fork)
        link = next(line for line in s.out.splitlines() if line.startswith("https://github.com/settings/"))
        self.assertIn(
            "egg-bot/project, egg-bot/lib",
            urllib.parse.parse_qs(urllib.parse.urlparse(link).query)["description"][0],
        )
        self.assertIn("not only egg-bot/project, egg-bot/lib", s.out)
        devvm = [
            r["args"] for r in self.calls("devvm") if r["args"][2] in ("create", "add-work", "setup-dev")
        ]
        self.assertEqual([a[2] for a in devvm], ["create", "add-work", "setup-dev"])
        self.assertEqual(devvm[0], ["-n", "agent-1", "create", "--agent", "--from", PROJECT])
        self.assertEqual(devvm[1], ["-n", "agent-1", "add-work", LIB])
        self.assertEqual(st["vms"]["agent-1"]["gh_token"], BOTH)
        # The steps per repository, the primary first, each question naming its repository
        self.assertLess(
            s.asked_full.index("fork egg-bot/project"), s.asked_full.index("label egg-bot/project")
        )
        self.assertLess(s.asked_full.index("label egg-bot/project"), s.asked_full.index("fork egg-bot/lib"))
        self.assertIn(f"rules_1={PROJECT} yes\nrules_2={LIB} yes\n", self.machine_params())

    def test_a_trailing_slash_is_left_out(self):
        # uellue-bot/werkstatt#96: a URL copied from the browser's address bar ends in a slash
        s = self.create(
            {"token": BOTH},
            args=["create", "-n", "agent-1", "--from", PROJECT + "/", "--add-repo", LIB + "/"],
        )
        self.assertEqual(s.status, 0, s.out)
        devvm = [r["args"] for r in self.calls("devvm") if r["args"][2] in ("create", "add-work")]
        self.assertEqual(
            devvm,
            [["-n", "agent-1", "create", "--agent", "--from", PROJECT], ["-n", "agent-1", "add-work", LIB]],
        )
        self.assertIn(f"rules_1={PROJECT} yes\nrules_2={LIB} yes\n", self.machine_params())
        self.assertIn("bot_login=egg-bot", self.machine_params())
        self.assertIn(f"Added:     {LIB}, checkout ~/lib, fork https://github.com/egg-bot/lib", s.out)

    def test_image_goes_to_devvm_unchanged(self):
        # E82, change distros (decision 15): --image SPEC reaches devvm create as given, unchecked by werkstatt
        spec = "https://example.org/x.qcow2#sha256=" + "0" * 64 + "&family=ubuntu"
        for image in ("ubuntu:24.04", spec):
            with self.subTest(image=image):
                self.set_state(several_state())
                s = self.create(
                    {"token": BOTH},
                    args=["create", "-n", "agent-1", "--from", PROJECT, "--add-repo", LIB, "--image", image],
                )
                self.assertEqual(s.status, 0, s.out)
                made = [r["args"] for r in self.calls("devvm") if r["args"][2:3] == ["create"]]
                self.assertEqual(
                    made[-1], ["-n", "agent-1", "create", "--agent", "--from", PROJECT, "--image", image]
                )
        s = self.create(
            {}, args=["create", "-n", "agent-1", "--from", PROJECT, "--image", "a", "--image", "b"]
        )
        self.assertEqual(s.status, 2, s.out)
        self.assertIn("--image once", s.out)

    def test_an_image_devvm_refuses_stops_before_anything(self):
        # Review 1 of change distros, finding 3: devvm checks the SPEC (devvm images SPEC, which makes nothing)
        # before the first step, so that a typo does not stop the run after a fork, an invitation and a pasted token
        self.set_state(several_state())
        s = self.create({}, args=["create", "-n", "agent-1", "--from", PROJECT, "--image", "ubuntu:24.4"])
        self.assertEqual(s.status, 2, s.out)
        self.assertIn(
            "devvm does not take --image ubuntu:24.4 (devvm images ubuntu:24.4):\n"
            "    Unknown image ubuntu:24.4; the short names are: debian:13 ubuntu:24.04 rocky:9\n",
            s.out,
        )
        self.assertIn("Nothing was made.", s.out)
        self.assertEqual([r["args"] for r in self.calls("devvm")], [["images", "ubuntu:24.4"]])
        self.assertEqual(self.calls("gh"), [])
        self.assertNotIn("[token]", s.out)
        # A SPEC devvm takes is checked the same way, first
        s = self.create(
            {"token": BOTH}, args=["create", "-n", "agent-1", "--from", PROJECT, "--image", "rocky:9"]
        )
        self.assertEqual(s.status, 0, s.out)
        checks = [
            i for i, r in enumerate(self.records()) if r["prog"] == "devvm" and r["args"][:1] == ["images"]
        ]
        self.assertEqual(len(checks), 2)
        self.assertLess(checks[1], min(i for i, r in enumerate(self.records()) if r["prog"] == "gh"))

    def test_only_the_primary_definition_runs(self):
        s = self.create_two()
        self.assertEqual(s.status, 0, s.out)
        for r in self.calls("devvm"):
            if "--from" in r["args"]:
                self.assertEqual(r["args"][r["args"].index("--from") + 1], PROJECT)

    def test_the_same_name_twice(self):
        s = self.create(
            args=[
                "create",
                "-n",
                "agent-1",
                "--from",
                "https://github.com/me/utils",
                "--add-repo",
                "https://github.com/other/utils",
            ]
        )
        self.assertNotEqual(s.status, 0)
        self.assertEqual(s.asked, [])
        for word in (
            "https://github.com/me/utils",
            "https://github.com/other/utils",
            "would both be utils",
            "Two machines, each with its own name",
        ):
            self.assertIn(word, s.out)
        self.assertEqual(self.records(), [])
        # The primary typed at [from]: refused before any step
        s = self.create(
            {"from": "https://github.com/other/utils"},
            args=["create", "-n", "agent-1", "--add-repo", "https://github.com/me/utils"],
        )
        self.assertNotEqual(s.status, 0)
        self.assertNotIn("rules", s.asked)
        self.assertIn("would both be utils", s.out)

    def test_a_strangers_rules_are_asked_for(self):
        s = self.create_two(
            {"token": "github_pat_11SOMEONE_lib_token_0123456789"}, add="https://github.com/someone/lib"
        )
        self.assertEqual(s.status, 0, s.out)
        self.assertRegex(s.out, r"\[rules me/project\][^\n]*\(yes\): ")
        self.assertRegex(s.out, r"\[rules someone/lib\][^\n]*\(no\): ")
        self.assertIn(
            f"rules_1={PROJECT} yes\nrules_2=https://github.com/someone/lib no\n", self.machine_params()
        )

    def test_the_token_must_reach_every_fork(self):
        s = self.create_two({"token": [GOOD, BOTH]})
        self.assertEqual(s.status, 0, s.out)
        self.assertEqual(s.asked.count("token"), 2)
        self.assertIn("no write access to egg-bot/lib for this token", s.out)
        self.assertEqual(self.state()["vms"]["agent-1"]["gh_token"], BOTH)

    def test_a_second_start_finds_the_clone_done(self):
        s = self.create_two(stop_at="enrol")
        self.assertEqual(s.status, 1, s.out)
        s = self.create_two()
        self.assertEqual(s.status, 0, s.out)
        self.assertNotIn("add-work", s.asked)
        self.assertRegex(s.out, r"\[add-work me/lib\][^\n]*done")
        self.assertEqual(len([r for r in self.calls("devvm") if r["args"][2] == "add-work"]), 1)


class AddCommand(Base):
    ADD_ORDER = ["rules", "fork", "issues", "invite", "accept", "limit", "label", "add-work", "enrol"]

    def setUp(self):
        super().setUp()
        self.write_settings()
        self.set_state(several_state())
        s = self.create()  # agent-1 from me/project, with the token GOOD (egg-bot/project only)
        self.assertEqual(s.status, 0, s.out)

    def add(self, answers=None, args=None, **kw):
        a = {
            "rules": "",
            "fork": "y",
            "issues": "y",
            "invite": "y",
            "accept": "y",
            "limit": "y",
            "label": "y",
            "add-work": "y",
            "enrol": "y",
            "token": BOTH,
            "token-in": "y",
        }
        a.update(answers or {})
        return Session(self, args or ["add", "-n", "agent-1", "--add-repo", LIB], a, **kw)

    def reach_lib(self, st):
        st["tokens"][GOOD]["repos"].append("egg-bot/lib")

    def test_a_fix_somewhere_else(self):
        self.change_state(self.reach_lib)
        s = self.add()
        self.assertEqual(s.status, 0, s.out)
        self.assertEqual(s.asked, self.ADD_ORDER)
        self.assertNotIn("token", s.asked)
        self.assertIn("says its token can push to egg-bot/lib", s.out)
        vm = self.state()["vms"]["agent-1"]
        self.assertEqual(vm["added"], [LIB])
        self.assertIn(f"rules_1={PROJECT} yes\nrules_2={LIB} yes\n", vm["params_text"])
        enrol = vm["enrolled"]
        self.assertEqual(enrol[enrol.index("--enrol-commit") + 1], STABLE)
        self.assertEqual(
            enrol[enrol.index("--enrol-params") + 1], os.path.join(self.conf, "machines", "agent-1.params")
        )
        self.assertNotIn("--claude-token-file", enrol)
        self.assertEqual(self.calls("devvm")[-1]["args"], ["-n", "agent-1", "ssh", "werkstatt-done"])

    def test_add_keeps_where_werkstatt_came_from(self):
        # Change machine-upgrade, requirement "The machine's parameter file names where Werkstatt came from"
        source = "werkstatt_remote=https://github.com/uellue/werkstatt\nwerkstatt_ref=stable\n"
        with open(os.path.join(self.conf, "machines", "agent-1.params")) as f:
            self.assertIn(source, f.read())
        self.change_state(self.reach_lib)
        s = self.add()
        self.assertEqual(s.status, 0, s.out)
        params = self.state()["vms"]["agent-1"]["params_text"]
        self.assertIn(source, params)
        self.assertEqual(params.count("werkstatt_remote="), 1)

    def test_a_trailing_slash_is_left_out(self):
        # uellue-bot/werkstatt#96
        self.change_state(self.reach_lib)
        s = self.add(args=["add", "-n", "agent-1", "--add-repo", LIB + "/"])
        self.assertEqual(s.status, 0, s.out)
        self.assertEqual(self.state()["vms"]["agent-1"]["added"], [LIB])

    def test_add_started_again(self):
        self.change_state(self.reach_lib)
        s = self.add(stop_at="enrol")
        self.assertEqual(s.status, 1, s.out)
        self.assertIn("werkstatt add -n agent-1 --add-repo https://github.com/me/lib", s.last_lines())
        s = self.add()
        self.assertEqual(s.status, 0, s.out)
        # The steps on GitHub and the clone are found done and named; the limit is shown and asked, as in w1
        self.assertEqual(s.asked, ["limit", "enrol"])
        for word in ("fork", "issues", "invite", "label", "add-work"):
            self.assertRegex(s.out, rf"\[{word} [^\]]*lib\][^\n]*done")
        self.assertEqual(self.state()["vms"]["agent-1"]["added"], [LIB])

    def test_no_such_machine(self):
        s = self.add(args=["add", "-n", "agent-9", "--add-repo", LIB])
        self.assertEqual(s.status, 1, s.out)
        self.assertEqual(s.asked, [])
        self.assertIn("werkstatt create", s.out)
        self.change_state(lambda st: st["vms"].update({"agent-9": {"remote": PROJECT}}))
        s = self.add(args=["add", "-n", "agent-9", "--add-repo", LIB])
        self.assertEqual(s.status, 1, s.out)
        self.assertEqual(s.asked, [])
        self.assertIn("not enrolled by Werkstatt", s.out)
        self.assertNotIn("egg-bot/lib", self.state()["repos"])

    def test_a_new_token_for_all_forks(self):
        s = self.add({"token": [GOOD, BOTH]})
        self.assertEqual(s.status, 0, s.out)
        self.assertIn("does not reach egg-bot/lib", s.out)
        self.assertIn("A new token for all repositories of egg-bot replaces it", s.out)
        self.assertIn('choose "All repositories"', s.out)
        self.assertEqual(s.asked.count("token"), 2)
        self.assertIn("no write access to egg-bot/lib for this token", s.out)
        self.assertIn("still works until the bot deletes it", s.out)
        self.assertEqual(self.state()["vms"]["agent-1"]["gh_token"], BOTH)
        self.assertLess(s.asked.index("token-in"), s.asked.index("add-work"))

    def test_the_machines_answer_is_not_trusted_alone(self):
        self.change_state(
            lambda st: st.update(
                machine_says="true",
                done_status=1,
                done_lines=[
                    "passed  a push to the fork (/home/egg/project): https://github.com/egg-bot/project allows it",
                    "FAILED  a push to the fork (/home/egg/lib): https://github.com/egg-bot/lib does not allow it",
                ],
            )
        )
        s = self.add()
        self.assertEqual(s.status, 1, s.out)
        self.assertNotIn("token", s.asked)
        self.assertIn("FAILED  a push to the fork (/home/egg/lib)", s.out)
        self.assertIn("not ready", s.last_lines())

    def test_an_upstream_or_a_name_the_machine_has_is_refused(self):
        for url, words in (
            (PROJECT, "primary repository"),
            ("https://github.com/someone/project", "same name"),
        ):
            s = self.add(args=["add", "-n", "agent-1", "--add-repo", url])
            self.assertEqual(s.status, 1, s.out)
            self.assertIn(words, s.out)
            self.assertEqual(s.asked, [])
        self.assertNotIn("added", self.state()["vms"]["agent-1"])

    def test_a_stop_at_each_question(self):
        self.change_state(self.reach_lib)
        saved = self.state()
        params = os.path.join(self.conf, "machines", "agent-1.params")
        with open(params) as f:
            saved_params = f.read()
        for i, name in enumerate(self.ADD_ORDER[1:], 1):
            self.set_state(json.loads(json.dumps(saved)))
            with open(params, "w") as f:  # the answer at [rules] of an earlier run is kept there
                f.write(saved_params)
            s = self.add({name: "n"})
            self.assertEqual(s.status, 1, f"{name}: {s.out}")
            self.assertEqual(s.asked, self.ADD_ORDER[: i + 1], name)
            self.assertIn("werkstatt add -n agent-1 --add-repo https://github.com/me/lib", s.last_lines())

    def test_the_limit_counts_every_repository_of_the_machine(self):
        # Review of w2, finding 5: 32 are allowed; add counts the machine's repositories too, before
        # anything is made
        many = [f"https://github.com/me/r{n}" for n in range(30)]
        self.change_state(lambda st: st["vms"]["agent-1"].update(added=many))
        args = ["add", "-n", "agent-1", "--add-repo", LIB, "--add-repo", "https://github.com/me/crawler"]
        s = self.add(args=args)
        self.assertEqual(s.status, 1, s.out)
        self.assertIn("at most 32 repositories", s.out)
        self.assertEqual(s.asked, [])
        self.assertNotIn("egg-bot/lib", self.state()["repos"])
        s = self.add(args=args[:5])  # 32 in all: not refused for the number
        self.assertNotIn("at most 32", s.out)
        self.assertEqual(s.status, 1, s.out)  # the stand-in GitHub knows no me/r0
        create_32 = ["create", "-n", "agent-2", "--from", PROJECT] + [
            a for n in range(31) for a in ("--add-repo", f"https://github.com/me/x{n}")
        ]
        s = self.create(args=create_32)
        self.assertNotIn("at most 32", s.out)
        s = self.create(args=create_32 + ["--add-repo", "https://github.com/me/x31"])
        self.assertIn("at most 32 repositories", s.out)
        self.assertEqual(s.asked, [])

    def test_accept_without_their_gh(self):
        # The principal, 2026-12-05: the invitation accepted in the browser, checked as the bot
        self.change_state(self.reach_lib)
        self.change_state(lambda st: st.update(principal_gh=None, browser_accepts_after=2))
        before = len(self.records())  # the calls of create in setUp, with your gh logged in
        s = self.add()
        self.assertEqual(s.status, 0, s.out)
        self.assertEqual(s.asked.count("accept"), 2)
        self.assertIn("https://github.com/egg-bot/lib/invitations", s.out)
        self.assertIn("me", self.state()["repos"]["egg-bot/lib"]["collaborators"])
        self.assertFalse(
            [
                r
                for r in self.records()[before:]
                if r["prog"] == "gh"
                and not r["env"].get("GH_TOKEN")
                and r["args"] != ["api", "--hostname", "github.com", "-i", "-X", "GET", "user"]
            ]
        )

    def test_help(self):
        out = subprocess.run([SCRIPT, "add", "--help"], env=self.env(), capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertLessEqual(len(out.stdout.splitlines()), 24, out.stdout)
        self.assertLessEqual(max(len(line) for line in out.stdout.splitlines()), 100)
        self.assertIn("werkstatt-claude", out.stdout)


class CurrentFolder(Base):
    """uellue-bot/werkstatt#82: devvm runs the .devvm/config.env of the checkout it is started in, so create
    and add start it in / and without GIT_*; git ls-remote would read the config of the clone it is started in."""

    GIT = {
        "GIT_DIR": "/nonexistent/.git",
        "GIT_WORK_TREE": "/nonexistent",
        "GIT_CONFIG_PARAMETERS": "'a.b=c'",
    }
    # Set by werkstatt itself for git ls-remote
    LS_REMOTE_GIT = ("GIT_TERMINAL_PROMPT", "GIT_CONFIG_NOSYSTEM", "GIT_CONFIG_GLOBAL", "GIT_ASKPASS")

    def setUp(self):
        super().setUp()
        self.write_settings()
        self.set_state(several_state())

    def test_devvm_runs_in_root_without_git_variables(self):
        s = self.create(env_extra=self.GIT)
        self.assertEqual(s.status, 0, s.out)
        self.change_state(lambda st: st["tokens"][GOOD]["repos"].append("egg-bot/lib"))
        s = AddCommand.add(self, env_extra=self.GIT)
        self.assertEqual(s.status, 0, s.out)
        calls = self.calls("devvm")
        self.assertIn(["-n", "agent-1", "add-work", LIB], [r["args"] for r in calls])
        for r in calls:
            self.assertEqual(r["cwd"], "/", r["args"])
            self.assertEqual([k for k in r["env"] if k.startswith("GIT_")], [], r["args"])

    def test_a_relative_claude_token_file_reaches_devvm_absolute(self):
        f = os.path.join(self.home, "claude-token")  # the command is started in self.home
        with open(f, "w") as fh:
            fh.write("sk-ant-x\n")
        os.chmod(f, 0o600)
        s = self.create(
            args=["create", "-n", "agent-1", "--from", PROJECT, "--claude-token-file", "claude-token"]
        )
        self.assertEqual(s.status, 0, s.out)
        enrol = self.state()["vms"]["agent-1"]["enrolled"]
        self.assertEqual(enrol[enrol.index("--claude-token-file") + 1], f)

    def test_ls_remote_runs_in_root(self):
        s = self.create(
            args=[
                "create",
                "-n",
                "agent-1",
                "--from",
                PROJECT,
                "--werkstatt",
                "https://github.com/uellue/werkstatt@main",
            ],
            env_extra=self.GIT,
        )
        self.assertEqual(s.status, 0, s.out)
        calls = [r for r in self.calls("git") if "ls-remote" in r["args"]]
        self.assertTrue(calls)
        for r in calls:
            self.assertEqual(r["cwd"], "/", r["args"])
            self.assertEqual(
                [k for k in r["env"] if k.startswith("GIT_") and k not in self.LS_REMOTE_GIT], [], r["args"]
            )


PROJECT_TOKEN = "ghp_PROJECTONLY0123456789abcdef"


CLAUDE_TOKEN = "sk-ant-oat01-STUBCLAUDETOKEN_0123456789-abcdef"
TOKEN_NAMES = {
    "claude": "CLAUDE_CODE_OAUTH_TOKEN",
    "github": "GH_TOKEN",
    "project": "WERKSTATT_PROJECT_TOKEN",
}
TOKENS = {"claude": CLAUDE_TOKEN, "github": GOOD, "project": PROJECT_TOKEN}


class Disponent(Base):
    """werkstatt disponent; scenarios of openspec/changes/disponent/specs/disponent/spec.md and the
    board's token of openspec/changes/board-reading/specs/board/spec.md, which moved here (decision 8)."""

    def setUp(self):
        super().setUp()
        self.write_settings()
        self.folder = os.path.join(self.conf, "disponent")

        def tokens(s):
            s["tokens"][PROJECT_TOKEN] = {"login": "egg-bot", "scopes": "project"}
            s["tokens"]["ghp_PROJECTREPO0123456789abcdef"] = {"login": "egg-bot", "scopes": "project, repo"}
            s["tokens"]["ghp_READPROJECT0123456789abcdef"] = {"login": "egg-bot", "scopes": "read:project"}
            s["tokens"]["ghp_SOMEONES0123456789abcdef"] = {"login": "someone", "scopes": "project"}

        self.change_state(tokens)

    def run_it(self, args, answers=None, **kw):
        return Session(self, ["disponent", *args], answers or {}, **kw)

    def token_file(self, kind):
        return os.path.join(self.folder, f"{kind}-token")

    def place_tokens(self, kinds=("claude", "github", "project"), mode=0o600):
        os.makedirs(self.folder, mode=0o700, exist_ok=True)
        for kind in kinds:
            fd = os.open(self.token_file(kind), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode)
            with os.fdopen(fd, "w") as f:
                f.write(TOKENS[kind] + "\n")
            os.chmod(self.token_file(kind), mode)

    def check_tokens_kept_in(self, out):
        """No token in any argument, standard input or output; in an environment only as gh's GH_TOKEN
        (the check) and as the three variables of podman run."""
        self.assertFalse(any(t in out for t in TOKENS.values()), out)
        for r in self.records():
            text = json.dumps(r["args"]) + r["stdin"]
            self.assertFalse(any(t in text for t in TOKENS.values()), r["args"])
            for kind, token in TOKENS.items():
                where = sorted(k for k, v in r["env"].items() if token in v)
                if not where:
                    continue
                if r["prog"] == "podman":
                    self.assertEqual(r["args"][0], "run", r["args"])
                    self.assertEqual(where, [TOKEN_NAMES[kind]], r["args"])
                else:
                    self.assertEqual((r["prog"], where, r["args"][0]), ("gh", ["GH_TOKEN"], "api"), r["args"])

    # --- werkstatt disponent token ---

    def test_a_project_token_with_only_project_is_kept(self):
        # Scenario "A token with only `project`" of board-reading, now kept for the Disponent
        s = self.run_it(["token", "project"], {"project-token": PROJECT_TOKEN, "write": "y"})
        self.assertEqual(s.status, 0, s.out)
        with open(self.token_file("project")) as f:
            self.assertEqual(f.read().strip(), PROJECT_TOKEN)
        self.assertEqual(stat.S_IMODE(os.stat(self.token_file("project")).st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(os.stat(self.folder).st_mode), 0o700)
        self.assertIn("scopes=project", s.out)
        self.assertIn("werkstatt disponent start", s.last_lines(3))
        self.check_tokens_kept_in(s.out)
        self.assertEqual(self.calls("podman"), [])

    def test_a_project_token_with_more_scopes_is_refused(self):
        # Scenario "A token with more scopes"
        s = self.run_it(["token", "project"], {"project-token": ["ghp_PROJECTREPO0123456789abcdef", ""]})
        self.assertNotEqual(s.status, 0, s.out)
        self.assertFalse(os.path.exists(self.token_file("project")))
        self.assertIn("the scopes project, repo", s.out)
        self.assertIn("with the scope project and nothing more", s.out)
        self.assertEqual(s.asked, ["project-token", "project-token"])

    def test_project_tokens_of_other_kinds_are_refused(self):
        why = {}
        for token in ("ghp_READPROJECT0123456789abcdef", "ghp_SOMEONES0123456789abcdef", GOOD, CLAUDE_TOKEN):
            s = self.run_it(["token", "project"], {"project-token": [token, ""]})
            self.assertNotEqual(s.status, 0, (token, s.out))
            self.assertFalse(os.path.exists(self.token_file("project")), token)
            why[token] = s.out
        self.assertIn("not the bot's", why["ghp_SOMEONES0123456789abcdef"])
        self.assertIn("fine-grained", why[GOOD])

    def test_a_github_token_of_the_bot_is_kept(self):
        s = self.run_it(["token", "github"], {"github-token": GOOD, "write": "y"})
        self.assertEqual(s.status, 0, s.out)
        with open(self.token_file("github")) as f:
            self.assertEqual(f.read().strip(), GOOD)
        self.assertEqual(stat.S_IMODE(os.stat(self.token_file("github")).st_mode), 0o600)
        link = next(
            w for w in s.out.split() if w.startswith("https://github.com/settings/personal-access-tokens/new")
        )
        query = urllib.parse.parse_qs(urllib.parse.urlsplit(link).query)
        # The form filled in by the link, as werkstatt create does (the principal, 2026-12-10)
        self.assertEqual(query["target_name"], ["egg-bot"])
        self.assertEqual(
            (query["issues"], query["pull_requests"], query["contents"], query["metadata"]),
            (["write"], ["write"], ["read"], ["read"]),
        )
        self.assertEqual(
            set(query)
            - {"name", "description", "target_name", "issues", "pull_requests", "contents", "metadata"},
            set(),
        )
        self.assertIn("All repositories", s.out)
        self.check_tokens_kept_in(s.out)

    def test_github_tokens_of_other_kinds_are_refused(self):
        s = self.run_it(["token", "github"], {"github-token": ["github_pat_OTHER0123456789", ""]})
        self.assertNotEqual(s.status, 0, s.out)
        self.assertIn("not the bot's", s.out)
        self.assertFalse(os.path.exists(self.token_file("github")))
        before = len(self.calls("gh"))
        for token in (PROJECT_TOKEN, CLAUDE_TOKEN):
            s = self.run_it(["token", "github"], {"github-token": [token, ""]})
            self.assertNotEqual(s.status, 0, (token, s.out))
            self.assertIn("fine-grained", s.out)
        self.assertEqual(len(self.calls("gh")), before)  # refused by its form, before GitHub is asked
        self.assertFalse(os.path.exists(self.token_file("github")))

    def test_a_claude_token_is_kept(self):
        s = self.run_it(["token", "claude"], {"claude-token": CLAUDE_TOKEN, "write": "y"})
        self.assertEqual(s.status, 0, s.out)
        with open(self.token_file("claude")) as f:
            self.assertEqual(f.read().strip(), CLAUDE_TOKEN)
        self.assertIn("claude setup-token", s.out)
        self.check_tokens_kept_in(s.out)

    def test_claude_tokens_of_other_kinds_are_refused(self):
        for token in (PROJECT_TOKEN, GOOD, "sk-ant-api03-STUBAPIKEY_0123456789abcdef"):
            s = self.run_it(["token", "claude"], {"claude-token": [token, ""]})
            self.assertNotEqual(s.status, 0, (token, s.out))
            self.assertIn("claude setup-token", s.out)
        self.assertFalse(os.path.exists(self.token_file("claude")))
        self.assertEqual(self.calls("gh"), [])

    def test_the_answer_no_writes_nothing(self):
        s = self.run_it(["token", "project"], {"project-token": PROJECT_TOKEN, "write": "n"})
        self.assertNotEqual(s.status, 0, s.out)
        self.assertFalse(os.path.exists(self.token_file("project")))
        self.check_tokens_kept_in(s.out)

    def test_a_new_token_replaces_the_old_one(self):
        self.place_tokens(("claude",))
        other = "sk-ant-oat01-ANOTHERCLAUDETOKEN_0123456789"
        s = self.run_it(["token", "claude"], {"claude-token": other, "write": "y"})
        self.assertEqual(s.status, 0, s.out)
        with open(self.token_file("claude")) as f:
            self.assertEqual(f.read().strip(), other)
        self.assertEqual(os.listdir(self.folder), ["claude-token"])

    def test_enter_keeps_a_token_file_that_is_there(self):
        # Replacing a file guards data: Enter stays no there, yes only for a new file (review of the
        # branch for uellue-bot/werkstatt#114, finding 3)
        self.place_tokens(("claude",))
        with open(self.token_file("claude")) as f:
            before = f.read()
        other = "sk-ant-oat01-ANOTHERCLAUDETOKEN_0123456789"
        s = self.run_it(["token", "claude"], {"claude-token": other, "write": ""})
        self.assertNotEqual(s.status, 0, s.out)
        self.assertIn("replacing the one there? [y/N]", s.out)
        with open(self.token_file("claude")) as f:
            self.assertEqual(f.read(), before)
        s = self.run_it(["token", "project"], {"project-token": PROJECT_TOKEN, "write": ""})
        self.assertEqual(s.status, 0, s.out)
        self.assertIn("(mode 600)? [Y/n]", s.out)

    def test_the_token_is_not_echoed_at_a_terminal(self):
        s = self.run_it(["token", "project"], {"project-token": PROJECT_TOKEN, "write": "y"}, tty=True)
        self.assertEqual(s.status, 0, s.out)
        self.assertNotIn(PROJECT_TOKEN, s.out)

    def test_a_linked_token_folder_is_refused(self):
        elsewhere = os.path.join(self.tmp, "elsewhere")
        os.mkdir(elsewhere)
        os.symlink(elsewhere, self.folder)
        s = self.run_it(["token", "claude"], {"claude-token": CLAUDE_TOKEN, "write": "y"})
        self.assertNotEqual(s.status, 0, s.out)
        self.assertEqual(os.listdir(elsewhere), [])

    # --- werkstatt disponent start, stop, attach, status ---

    def test_start_refuses_without_the_tokens(self):
        self.place_tokens(("github",))
        s = self.run_it(["start"])
        self.assertNotEqual(s.status, 0, s.out)
        self.assertIn("werkstatt disponent token claude", s.out)
        self.assertIn("werkstatt disponent token project", s.out)
        self.assertNotIn("werkstatt disponent token github", s.out)
        self.assertEqual(self.calls("podman"), [])

    def test_start_refuses_a_token_file_others_can_read(self):
        self.place_tokens()
        os.chmod(self.token_file("github"), 0o644)
        s = self.run_it(["start"])
        self.assertNotEqual(s.status, 0, s.out)
        self.assertIn("github-token", s.out)
        self.assertEqual(self.calls("podman"), [])

    def test_start_builds_and_runs_with_the_tokens_in_the_environment_only(self):
        self.place_tokens()
        s = self.run_it(["start"])
        self.assertEqual(s.status, 0, s.out)
        calls = [r["args"] for r in self.calls("podman")]
        build = next(a for a in calls if a[0] == "build")
        self.assertIn("PRINCIPAL_ID=111", build)
        self.assertIn("PRINCIPAL_LOGIN=me", build)
        self.assertEqual(
            build[build.index("-f") + 1], os.path.join(REPO, "enrolment", "disponent", "Containerfile")
        )
        self.assertEqual(build[build.index("-t") + 1], "werkstatt-disponent")
        self.assertEqual(build[-1], REPO)
        run = next(r for r in self.calls("podman") if r["args"][0] == "run")
        self.assertEqual(
            run["args"],
            [
                "run",
                "--rm",
                "-d",
                "--name",
                "werkstatt-disponent",
                "-e",
                "CLAUDE_CODE_OAUTH_TOKEN",
                "-e",
                "GH_TOKEN",
                "-e",
                "WERKSTATT_PROJECT_TOKEN",
                "-e",
                "TERM",
                "--cap-drop=all",
                "--security-opt",
                "no-new-privileges",
                "-v",
                "werkstatt-disponent-home:/home/disponent",
                "werkstatt-disponent",
            ],
        )
        for kind, name in TOKEN_NAMES.items():
            self.assertEqual(run["env"][name], TOKENS[kind])
        self.assertLess(calls.index(build), calls.index(run["args"]))
        self.assertTrue(self.state()["podman"]["running"])
        # Review, finding 2: the start report reaches the principal, as status prints it
        self.assertIn(["exec", "werkstatt-disponent", "disponent-start", "--status"], calls)
        self.assertIn("Full login: none", s.out)
        self.assertIn("werkstatt disponent attach", s.last_lines(3))
        self.check_tokens_kept_in(s.out)

    def test_a_container_that_stops_at_once_shows_its_log(self):
        # Review, finding 5
        self.place_tokens()
        self.change_state(
            lambda st: st.update(
                podman={
                    "stops_at_once": True,
                    "start_log": ["Full login: none", "claude ended with status 1"],
                }
            )
        )
        s = self.run_it(["start"])
        self.assertNotEqual(s.status, 0, s.out)
        self.assertIn("claude ended with status 1", s.out)
        self.assertIn("stopped", s.out)
        reader = [r for r in self.calls("podman") if "--entrypoint" in r["args"]]
        self.assertEqual(len(reader), 1)
        self.assertIn("werkstatt-disponent-home:/home/disponent", reader[0]["args"])
        self.assertFalse(any(name in reader[0]["env"] for name in TOKEN_NAMES.values()))
        self.check_tokens_kept_in(s.out)

    def test_start_when_it_runs_already(self):
        self.place_tokens()
        self.change_state(lambda st: st.update(podman={"running": True}))
        s = self.run_it(["start"])
        self.assertEqual(s.status, 0, s.out)
        self.assertIn("is already running", s.out)
        self.assertIn("werkstatt disponent attach", s.out)
        self.assertEqual([r["args"][0] for r in self.calls("podman")], ["ps"])

    def test_a_failed_build_runs_nothing(self):
        self.place_tokens()
        self.change_state(lambda st: st.update(podman_build_status=1))
        s = self.run_it(["start"])
        self.assertNotEqual(s.status, 0, s.out)
        self.assertNotIn("run", [r["args"][0] for r in self.calls("podman")])
        self.check_tokens_kept_in(s.out)

    def test_a_failed_run_says_so_without_the_tokens(self):
        self.place_tokens()
        self.change_state(lambda st: st.update(podman_run_status=126))
        s = self.run_it(["start"])
        self.assertNotEqual(s.status, 0, s.out)
        self.assertIn("cannot start", s.out)
        self.check_tokens_kept_in(s.out)

    def test_stop(self):
        self.change_state(lambda st: st.update(podman={"running": True}))
        s = self.run_it(["stop"])
        self.assertEqual(s.status, 0, s.out)
        self.assertFalse(self.state()["podman"]["running"])
        self.assertIn(["stop", "werkstatt-disponent"], [r["args"] for r in self.calls("podman")])
        s = self.run_it(["stop"])
        self.assertEqual(s.status, 0, s.out)
        self.assertIn("not running", s.out)

    def test_attach(self):
        self.change_state(lambda st: st.update(podman={"running": True}))
        s = self.run_it(["attach"], tty=True)
        self.assertEqual(s.status, 0, s.out)
        # Review, finding 10: the terminal of the attach, not of the start; TERM=dumb cannot attach
        self.assertIn(
            [
                "exec",
                "-it",
                "-e",
                "TERM=xterm-256color",
                "werkstatt-disponent",
                "tmux",
                "-f",
                "/dev/null",
                "attach",
                "-t",
                "disponent",
            ],
            [r["args"] for r in self.calls("podman")],
        )
        s = Session(self, ["disponent", "attach"], {}, env_extra={"TERM": "screen-256color"}, tty=True)
        self.assertEqual(s.status, 0, s.out)
        self.assertIn("TERM=screen-256color", self.calls("podman")[-1]["args"])
        self.change_state(lambda st: st.update(podman={"running": False}))
        s = self.run_it(["attach"], tty=True)
        self.assertNotEqual(s.status, 0, s.out)
        self.assertIn("werkstatt disponent start", s.out)

    def test_attach_without_a_terminal_is_refused(self):
        # Hallway test, finding 2
        self.change_state(lambda st: st.update(podman={"running": True}))
        s = self.run_it(["attach"])
        self.assertEqual(s.status, 2, s.out)
        self.assertIn("terminal", s.out)
        self.assertEqual(self.calls("podman"), [])

    def test_status_without_a_login(self):
        self.change_state(lambda st: st.update(podman={"running": True}))
        s = self.run_it(["status"])
        self.assertEqual(s.status, 0, s.out)
        self.assertIn("runs", s.out)
        self.assertIn("Claude credential: the Claude token", s.out)
        self.assertIn("Full login: none", s.out)
        self.assertNotIn("/logout", s.out)
        self.assertIn(
            ["exec", "werkstatt-disponent", "disponent-start", "--status"],
            [r["args"] for r in self.calls("podman")],
        )

    def test_status_reports_a_full_login(self):
        # Scenario "A login left in"
        # The starter's own wording is tested against FULL_LOGIN in tests/test_disponent.py
        lines = [
            "Claude credential: a full login; the running session uses it",
            "Full login: yes, /home/disponent/.claude/.credentials.json exists.",
            "Memory: none yet.",
        ]
        self.change_state(lambda st: st.update(podman={"running": True, "status_lines": lines}))
        s = self.run_it(["status"])
        self.assertEqual(s.status, 0, s.out)
        self.assertIn("Full login: yes", s.out)
        self.assertEqual(s.out.count("/logout"), 1, s.out)  # hallway test, finding 5: said once
        self.assertIn("Remote Control", s.out)

    def test_status_when_not_running(self):
        s = self.run_it(["status"])
        self.assertEqual(s.status, 0, s.out)
        self.assertIn("not running", s.out)
        self.assertEqual([r["args"][0] for r in self.calls("podman")], ["ps"])

    def test_without_podman(self):
        only_python = os.path.join(self.tmp, "only-python")
        os.mkdir(only_python)
        os.symlink(sys.executable, os.path.join(only_python, "python3"))
        s = Session(self, ["disponent", "status"], {}, env_extra={"PATH": only_python})
        self.assertNotEqual(s.status, 0, s.out)
        self.assertIn("podman", s.out)

    def test_arguments(self):
        for args in (
            [],
            ["token"],
            ["token", "other"],
            ["token", "claude", "x"],
            ["start", "x"],
            ["begin"],
            ["stop", "--force"],
            ["status", "x"],
            ["attach", "x"],
        ):
            s = self.run_it(args)
            self.assertEqual(s.status, 2, (args, s.out))
            self.assertEqual(s.asked, [], args)
        # Hallway test, finding 3: --help after any subcommand prints the help
        for args in (
            ["--help"],
            ["-h"],
            ["start", "--help"],
            ["token", "--help"],
            ["token", "claude", "--help"],
            ["status", "-h"],
        ):
            s = self.run_it(args)
            self.assertEqual(s.status, 0, (args, s.out))
            self.assertIn("werkstatt disponent token claude|github|project", s.out)
            self.assertIn("Exit status", s.out)
        self.assertEqual(self.records(), [])

    def test_a_github_token_github_rejects(self):
        s = self.run_it(["token", "github"], {"github-token": ["github_pat_UNKNOWN0123456789", ""]})
        self.assertNotEqual(s.status, 0, s.out)
        self.assertIn("GitHub rejects the token (HTTP 401)", s.out)

    def test_start_shows_an_authentication_error_on_the_screen(self):
        # Hallway test, finding 1
        self.place_tokens()
        line = "Session screen: an authentication error. Its Claude token may be expired"
        self.change_state(
            lambda st: st.update(
                podman={"screen": ["Session screen: still starting", line], "status_lines": [line]}
            )
        )
        s = self.run_it(["start"])
        self.assertEqual(s.status, 0, s.out)
        self.assertIn(line, s.out)
        screens = [r for r in self.calls("podman") if r["args"][-1:] == ["--screen"]]
        self.assertEqual(len(screens), 2)
        self.check_tokens_kept_in(s.out)

    def test_project_token_is_no_command_any_more(self):
        # Decision 8: the board's token goes to the Disponent, not to an agent machine
        s = Session(self, ["project-token", "-n", "agent-1"], {})
        self.assertEqual(s.status, 2, s.out)
        self.assertIn("werkstatt disponent token project", s.out)
        self.assertEqual(self.records(), [])


NEW_MACHINE_TOKEN = "github_pat_11NEW_machine_token_0123456789"
NEW_ADMIN = "ghp_NEWADMINTOKEN0123456789abcdef"
DISPONENT_GH = "github_pat_11DISPONENT_token_0123456789"
SOON = (_NOW + datetime.timedelta(days=3)).strftime("%Y-%m-%d %H:%M:%S UTC")
PAST = (_NOW - datetime.timedelta(days=2)).strftime("%Y-%m-%d %H:%M:%S UTC")


class Tokens(Base):
    """werkstatt tokens (uellue-bot/werkstatt#76): every token is checked, and per machine the token is
    replaced or the machine deleted. agent-1 is made by create with the token GOOD (29 days)."""

    SECRETS = (ADMIN, GOOD, NEW_MACHINE_TOKEN, NEW_ADMIN, DISPONENT_GH, PROJECT_TOKEN, CLAUDE_TOKEN)

    def setUp(self):
        super().setUp()
        self.write_settings()

        def tokens(s):
            s["tokens"][NEW_MACHINE_TOKEN] = {
                "login": "egg-bot",
                "repos": ["egg-bot/project"],
                "expires": ENDS,
            }
            s["tokens"][NEW_ADMIN] = {"login": "egg-bot", "scopes": "repo"}
            s["tokens"][DISPONENT_GH] = {"login": "egg-bot", "repos": [], "expires": ENDS_LATE}
            s["tokens"][PROJECT_TOKEN] = {"login": "egg-bot", "scopes": "project"}

        self.change_state(tokens)
        s = self.create()
        self.assertEqual(s.status, 0, s.out)
        self.ends = os.path.join(self.conf, "token-ends")

    def run_it(self, args=(), answers=None, **kw):
        s = Session(self, ["tokens", *args], answers or {}, **kw)
        # No token, nor any part of one, in the output or in any argument
        for secret in self.SECRETS:
            self.assertNotIn(secret[-12:], s.out)
            for r in self.records():
                self.assertNotIn(secret[-12:], json.dumps(r["args"]), r["args"])
        return s

    def token(self, token, **values):
        self.change_state(lambda s: s["tokens"][token].update(values))

    def machine(self, **values):
        self.change_state(lambda s: s["vms"]["agent-1"].update(values))

    def line(self, out, start):
        found = [line for line in out.splitlines() if line.startswith(start)]
        self.assertEqual(len(found), 1, out)
        return found[0]

    def test_create_records_the_end_date(self):
        with open(self.ends) as f:
            self.assertIn(f"machine:agent-1 {ENDS}\n", f.read())

    def test_every_token_is_listed_without_a_terminal(self):
        os.makedirs(os.path.join(self.conf, "disponent"), mode=0o700)
        for kind, token in (("github", DISPONENT_GH), ("project", PROJECT_TOKEN), ("claude", CLAUDE_TOKEN)):
            fd = os.open(
                os.path.join(self.conf, "disponent", f"{kind}-token"), os.O_WRONLY | os.O_CREAT, 0o600
            )
            with os.fdopen(fd, "w") as f:
                f.write(token + "\n")
        s = self.run_it()
        self.assertEqual(s.status, 0, s.out)
        self.assertEqual(s.asked, [])
        self.assertIn("works, no end date", self.line(s.out, "The administrative token"))
        self.assertRegex(self.line(s.out, "The Disponent's GitHub token"), r"works, ends .*, 5[89] days left")
        self.assertIn("works, no end date", self.line(s.out, "The Disponent's board token"))
        self.assertIn("not checked", self.line(s.out, "The Disponent's Claude token"))
        line = self.line(s.out, "agent-1, GitHub token")
        self.assertRegex(line, rf"works, ends {ENDS}, 2[89] days left")
        self.assertIn("not checked", self.line(s.out, "agent-1, Claude token"))
        self.assertIn("devvm -n agent-1 setup-dev --claude-token-file FILE", s.out)
        self.assertIn("Without a terminal", s.out)
        # The machine's token is asked of the machine, never brought to the workstation
        self.assertIn(
            ["-n", "agent-1", "ssh", "gh api --hostname github.com -i user"],
            [r["args"] for r in self.calls("devvm")],
        )

    def test_a_token_that_ends_soon(self):
        self.token(GOOD, expires=SOON)
        s = self.run_it()
        self.assertEqual(s.status, 0, s.out)
        self.assertRegex(self.line(s.out, "agent-1, GitHub token"), r"[23] days left: it ends within 7 days")

    def test_an_expired_token_is_named_to_act_on(self):
        self.token(GOOD, refused=True)
        with open(self.ends, "w") as f:
            f.write(f"machine:agent-1 {PAST}\n")
        s = self.run_it()
        self.assertEqual(s.status, 1, s.out)
        line = self.line(s.out, "agent-1, GitHub token")
        self.assertIn(f"EXPIRED on {PAST}", line)
        self.assertNotIn("WARNING", line)

    def test_a_revoked_token_is_flagged(self):
        self.token(GOOD, refused=True)  # refused before the end date recorded at create
        s = self.run_it()
        self.assertEqual(s.status, 1, s.out)
        line = self.line(s.out, "agent-1, GitHub token")
        self.assertIn("WARNING", line)
        self.assertIn(f"revoked: GitHub refuses it before its end date {ENDS}", line)

    def test_a_refused_token_without_an_end_date(self):
        self.token(ADMIN, refused=True)
        s = self.run_it()
        self.assertEqual(s.status, 1, s.out)
        line = self.line(s.out, "The administrative token")
        self.assertIn("WARNING", line)
        self.assertIn("revoked, or ended (no end date recorded)", line)

    def test_a_machine_that_does_not_run(self):
        self.machine(state="shut off")
        s = self.run_it()
        self.assertEqual(s.status, 0, s.out)
        line = self.line(s.out, "agent-1, GitHub token")
        self.assertIn("not checked: agent-1 is shut off", line)
        self.assertRegex(line, rf"recorded end date {ENDS}, 2[89] days left")

    def test_one_machine(self):
        s = self.run_it(["-n", "agent-1"])
        self.assertEqual(s.status, 0, s.out)
        self.assertNotIn("administrative token", s.out)
        self.assertIn("works", self.line(s.out, "agent-1, GitHub token"))
        s = self.run_it(["-n", "agent-9"])
        self.assertEqual(s.status, 1, s.out)
        self.assertIn("No agent machine agent-9", s.out)

    def test_wrong_usage(self):
        for args in (["-n"], ["-n", "agent-1", "-n", "agent-2"], ["--all"], ["-n", "-x"]):
            s = self.run_it(args)
            self.assertEqual(s.status, 2, (args, s.out))
        s = self.run_it(["--help"])
        self.assertEqual(s.status, 0, s.out)
        self.assertIn("werkstatt tokens [-n NAME]", s.out)

    def test_enter_leaves_the_machine(self):
        s = self.run_it(answers={"machine": ""}, tty=True)
        self.assertEqual(s.status, 0, s.out)
        self.assertEqual(s.asked, ["machine"])
        self.assertEqual(self.state()["vms"]["agent-1"]["gh_token"], GOOD)

    def test_the_machine_token_is_replaced(self):
        self.token(GOOD, refused=True)
        s = self.run_it(answers={"machine": "r", "token": NEW_MACHINE_TOKEN, "token-in": "y"}, tty=True)
        self.assertEqual(s.status, 0, s.out)
        self.assertEqual(s.asked, ["machine", "token", "token-in"])
        self.assertEqual(self.state()["vms"]["agent-1"]["gh_token"], NEW_MACHINE_TOKEN)
        self.assertIn("name=agent-1", s.out)  # the link of create's [token]
        with open(self.ends) as f:
            self.assertIn(f"machine:agent-1 {ENDS}\n", f.read())
        self.assertNotIn("destroy", json.dumps([r["args"] for r in self.records()]))

    def test_the_machine_is_deleted_only_at_y(self):
        self.destroy_allowed = True
        s = self.run_it(answers={"machine": "d", "destroy": ""}, tty=True)
        self.assertEqual(s.asked, ["machine", "destroy"])
        self.assertIn("agent-1", self.state()["vms"])
        s = self.run_it(answers={"machine": "d", "destroy": "y"}, tty=True)
        self.assertEqual(s.status, 0, s.out)
        self.assertNotIn("agent-1", self.state()["vms"])
        self.assertEqual(self.calls("devvm")[-1]["args"], ["-n", "agent-1", "destroy", "-y"])
        self.assertIn("personal-access-tokens", s.out)  # the token on GitHub is the bot's to delete

    def test_the_administrative_token_is_replaced(self):
        self.token(ADMIN, refused=True)
        s = self.run_it(answers={"replace": "", "bot-token": NEW_ADMIN, "machine": ""}, tty=True)
        self.assertEqual(s.asked, ["replace", "bot-token", "machine"], s.out)
        with open(os.path.join(self.conf, "bot-token")) as f:
            self.assertEqual(f.read().strip(), NEW_ADMIN)
        self.assertEqual(s.status, 0, s.out)

    def test_an_impossible_end_date_is_not_recorded(self):
        # Review of the branch, finding 1: the machine's answer is data; a date strptime refuses counts as none
        self.token(GOOD, expires="2027-13-40 25:61:61 UTC")
        s = self.run_it()
        self.assertIn("works, no end date", self.line(s.out, "agent-1, GitHub token"))
        self.token(GOOD, refused=True)
        self.machine(state="shut off")
        s = self.run_it()
        self.assertNotIn("Traceback", s.out)
        self.assertIn("not checked", self.line(s.out, "agent-1, GitHub token"))

    def test_a_machine_without_a_token(self):
        self.machine(gh_token="")
        s = self.run_it()
        self.assertEqual(s.status, 1, s.out)
        self.assertIn("no GitHub token in agent-1", self.line(s.out, "agent-1, GitHub token"))

    def test_a_missing_administrative_token_is_offered(self):
        # Review of the branch, finding 4
        os.unlink(os.path.join(self.conf, "bot-token"))
        s = self.run_it()
        self.assertEqual(s.status, 1, s.out)
        self.assertIn("not kept", self.line(s.out, "The administrative token"))
        s = self.run_it(answers={"replace": "", "bot-token": NEW_ADMIN, "machine": ""}, tty=True)
        self.assertEqual(s.asked, ["replace", "bot-token", "machine"], s.out)

    def test_the_end_of_the_input_stops(self):
        s = self.run_it(stop_at="machine", tty=True)
        self.assertEqual(s.out.count("The input ended"), 1, s.out)
        self.assertNotIn("Going on", s.out)

    def test_a_working_host_token_is_not_offered(self):
        s = self.run_it(answers={"machine": ""}, tty=True)
        self.assertNotIn("replace", s.asked)


if __name__ == "__main__":
    unittest.main()
