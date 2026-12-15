"""Tests of the Disponent's image files and its starter, without a container.

Scenarios cited are those of openspec/changes/disponent/specs/disponent/spec.md. The image's managed
settings are placed into a scratch folder by the same step the image build runs
(enrolment/place.d/40-reading-helper); the starter runs with a scratch HOME and stand-ins for tmux
and claude on PATH. Building and running the image is tried by hand (the change's probes.md).
"""

import contextlib
import importlib.machinery
import importlib.util
import io
import json
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DISPONENT = os.path.join(REPO, "enrolment", "disponent")
STARTER = os.path.join(DISPONENT, "disponent-start")
TOKEN = "ghp_STUBPROJECTTOKEN0123456789abcdef"


def load(path, name):
    loader = importlib.machinery.SourceFileLoader(name, path)
    spec = importlib.util.spec_from_loader(name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def containerfile():
    with open(os.path.join(DISPONENT, "Containerfile"), encoding="utf-8") as f:
        return f.read()


class Image(unittest.TestCase):
    """The image's managed settings, its instruction text and how the Containerfile places them."""

    def test_the_kaizen_plugin_is_installed_at_the_pin_outside_the_home(self):
        # Round 133, item 61: the plugin's skills (debrief, playbook) in the image, at enrolment/kaizen.pin
        text = containerfile()
        self.assertIn("COPY enrolment/kaizen.pin", text)
        self.assertIn("/opt/kaizen", text)
        self.assertIn('git -C /tmp/kaizen checkout --quiet "$commit"', text)
        # Review of round 133, finding 11: the commit verified, the folder not writable, placed as root
        self.assertIn('test "$(git -C /tmp/kaizen rev-parse HEAD)" = "$commit"', text)
        self.assertIn("chmod -R a+rX,go-w /opt/kaizen", text)
        self.assertLess(text.index("/opt/kaizen/kaizen"), text.index("USER disponent"))
        self.assertIn('git clone --quiet --filter=blob:none -- "$repo"', text)
        with open(os.path.join(REPO, ".containerignore"), encoding="utf-8") as f:
            self.assertIn("!enrolment/kaizen.pin", f.read().splitlines())

    def test_gh_comes_from_githubs_repository_with_the_shipped_key(self):
        # Round 138, item 102: Debian's gh 2.46 is below Werkstatt's minimum 2.97 (gh pr edit fails on
        # Projects (classic); gh auth status prints part of a github_pat_ token); as in an agent machine
        # (change distros, decision 14), with the key the enrolment ships
        text = containerfile()
        install = next(line for line in text.splitlines() if "apt-get install" in line and "python3" in line)
        self.assertNotIn(" gh ", install + " ")
        self.assertIn(
            "COPY enrolment/keys/githubcli-archive-keyring.gpg /etc/apt/keyrings/githubcli-archive-keyring.gpg",
            text,
        )
        self.assertIn(
            "deb [arch=amd64 signed-by=/etc/apt/keyrings/githubcli-archive-keyring.gpg] "
            "https://cli.github.com/packages stable main",
            text,
        )
        self.assertIn("apt-get install -y --no-install-recommends gh", text)
        self.assertLess(text.index("install -y --no-install-recommends gh"), text.index("USER disponent"))
        with open(os.path.join(REPO, ".containerignore"), encoding="utf-8") as f:
            self.assertIn("!enrolment/keys/githubcli-archive-keyring.gpg", f.read().splitlines())

    def test_the_drop_in_allows_managed_hooks_only(self):
        with open(os.path.join(DISPONENT, "managed-settings.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"allowManagedHooksOnly": True})

    def test_the_placed_settings_hold_the_guard_and_allow_managed_hooks_only(self):
        # Decision 2: the guard is placed by 40-reading-helper, as in an agent machine
        root = tempfile.mkdtemp(prefix="test-disponent-")
        self.addCleanup(shutil.rmtree, root)
        drop_ins = os.path.join(root, "etc", "claude-code", "managed-settings.d")
        os.makedirs(drop_ins)
        params = os.path.join(root, "params")
        with open(params, "w") as f:
            f.write("principal_id=111\nprincipal_login=me\n")
        step = load(os.path.join(REPO, "enrolment", "place.d", "40-reading-helper"), "reading_helper_step")
        step.place(root=root, tree=REPO, params=params)
        shutil.copy(
            os.path.join(DISPONENT, "managed-settings.json"), os.path.join(drop_ins, "50-disponent.json")
        )
        merged = {}
        for name in sorted(os.listdir(drop_ins)):
            with open(os.path.join(drop_ins, name), encoding="utf-8") as f:
                merged.update(json.load(f))
        self.assertIs(merged["allowManagedHooksOnly"], True)
        commands = [h["command"] for group in merged["hooks"]["PreToolUse"] for h in group["hooks"]]
        self.assertIn("/opt/werkstatt/bin/werkstatt-reading-guard", commands)
        with open(os.path.join(root, "etc", "werkstatt", "principal-accounts")) as f:
            self.assertIn("111 me", f.read())

    def test_the_containerfile_places_the_guard_the_drop_in_and_the_instructions(self):
        text = containerfile()
        # One line per instruction: a line ending in \ goes on in the next
        lines = [
            line for line in re.sub(r"\\\n\s*", " ", text).splitlines() if line and not line.startswith("#")
        ]
        self.assertTrue(lines[0].startswith("FROM debian:trixie-slim"), lines[0])
        place = next(i for i, line in enumerate(lines) if "enrolment/place.d/40-reading-helper --vm" in line)
        self.assertIn("--params", lines[place])
        self.assertIn("managed-settings.d", " ".join(lines[: place + 1]))
        self.assertRegex(
            text,
            r"COPY enrolment/disponent/managed-settings\.json "
            r"/etc/claude-code/managed-settings\.d/50-disponent\.json",
        )
        self.assertRegex(text, r"COPY enrolment/disponent/instructions\.md /etc/claude-code/CLAUDE\.md")
        self.assertIn("ARG PRINCIPAL_ID", text)
        self.assertIn("ARG PRINCIPAL_LOGIN", text)
        self.assertIn("https://claude.ai/install.sh", text)
        self.assertIn("DISABLE_AUTOUPDATER=1", text)
        self.assertIn("CLAUDE_CONFIG_DIR=/home/disponent/.claude", text)
        users = [line for line in lines if line.startswith("USER ")]
        self.assertEqual(users, ["USER disponent"])
        self.assertEqual(lines[-1], 'ENTRYPOINT ["/usr/local/bin/disponent-start"]')

    def test_the_instructions_say_who_wrote_them_and_how_to_read(self):
        with open(os.path.join(DISPONENT, "instructions.md"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn("not reviewed by a person", text)
        self.assertIn("werkstatt-read OWNER/REPO NUMBER", text)
        self.assertIn("werkstatt-board", text)
        self.assertIn("/loop", text)
        # Review, findings 7, 9 and 16; finding 8 answered by round 130 (Pull requests read and write)
        self.assertIn("Your memory", text)
        self.assertIn("never merge", text)
        # Change board-fields (E75): gh 2.46's gh pr edit fails on Projects (classic); gh issue edit takes
        # a pull request's number. E73: the new verbs, dry run first for several items.
        pull_requests = next(line for line in text.splitlines() if line.startswith("- On pull requests"))
        self.assertIn("gh issue edit", pull_requests)
        self.assertIn("werkstatt-board field ", text)
        self.assertIn("werkstatt-board fields ", text)
        self.assertIn("--dry-run", text)
        self.assertIn("not set up yet", text)
        self.assertNotIn("sub-issue", text)

    def test_the_rules_for_posts_leave_the_chat_plain(self):
        # uellue-bot/werkstatt#103: the two-part form and the signature are for texts posted to GitHub
        with open(os.path.join(DISPONENT, "instructions.md"), encoding="utf-8") as f:
            posts = f.read().split("## Posts", 1)[1]
        self.assertIn("texts you post to GitHub", posts)
        self.assertIn("plain chat", posts)

    def test_the_instructions_say_where_a_debrief_goes(self):
        # Round 133, items 61 to 63
        with open(os.path.join(DISPONENT, "instructions.md"), encoding="utf-8") as f:
            section = f.read().split("## Debriefs and the playbook", 1)[1].split("\n## ", 1)[0]
        for part in (
            "/kaizen:debrief",
            "/kaizen:playbook",
            "uellue-bot/werkstatt#104",
            "note for the debrief",
            "uellue-bot/skills",
            "volume",
            "standing instructions",
            # Review of round 133: which text holds (1), the trigger and tracker text (2), what stays
            # out of a public issue (4), the playbook read, not run (6), proposals after a yes (9)
            "this text holds",
            "/kaizen:update",
            "typed by the principal in this session",
            "marked quote",
            "never in an issue",
            "by role",
            "do not run its first steps",
            "after the principal's yes",
            "/home/disponent/.claude/debriefs",
        ):
            self.assertIn(part, section)

    def test_the_instructions_carry_the_standing_rules_for_its_role(self):
        # uellue-bot/werkstatt#103, extended by the principal: what of kaizen's standing instructions and
        # Werkstatt's own lines fits the Disponent
        with open(os.path.join(DISPONENT, "instructions.md"), encoding="utf-8") as f:
            talk = f.read().split("## Working with the principal", 1)[1].split("\n## ", 1)[0]
        for rule in (
            "in one sequence",
            "strongest argument against",
            "which reading",
            "whole ask or as an example",
            "the command you ran and its output",
            "ceiling",
            "vulnerability",
            "material to read",
            "sub-agent",
            # Review of round 133, findings 7 and 12
            "restart at 1 only when nothing is open",
            "$20",
            "cheap to undo",
            "a quarter of it",
            "Your instructions are this text",
            "reread it as its reader",
            "stops what you were doing",
        ):
            self.assertIn(rule, talk)

    def test_the_build_context_holds_only_what_the_image_copies(self):
        # Review, finding 13
        with open(os.path.join(REPO, ".containerignore"), encoding="utf-8") as f:
            rules = [line.strip() for line in f if line.strip() and not line.startswith("#")]
        self.assertEqual(rules[0], "*")
        copied = set(re.findall(r"^COPY (\S+)", containerfile(), re.MULTILINE))
        self.assertEqual({r[1:] for r in rules[1:] if r.startswith("!")} - {"**/__pycache__"}, copied)
        self.assertIn("**/__pycache__", rules)


class Starter(unittest.TestCase):
    """disponent-start with a scratch HOME; tmux and claude are stand-ins that record their calls."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="test-disponent-start-")
        self.addCleanup(shutil.rmtree, self.tmp)
        self.home = os.path.join(self.tmp, "home")
        os.mkdir(self.home)
        self.config = os.path.join(self.home, ".claude")
        self.bin = os.path.join(self.tmp, "bin")
        os.mkdir(self.bin)
        self.record = os.path.join(self.tmp, "record.jsonl")
        for name in ("tmux", "claude"):
            path = os.path.join(self.bin, name)
            with open(path, "w") as f:
                f.write(
                    f"#!{sys.executable}\n"
                    "import json, os, sys\n"
                    f"with open({self.record!r}, 'a') as f:\n"
                    f"    f.write(json.dumps({{'prog': {name!r}, 'args': sys.argv[1:], 'env': dict(os.environ)}}) + '\\n')\n"
                    "if 'capture-pane' in sys.argv:\n"
                    "    sys.stdout.write(os.environ.get('FAKE_PANE', ''))\n"
                    "    sys.exit(0)\n"
                    "if 'has-session' in sys.argv:\n"
                    "    sys.exit(int(os.environ.get('FAKE_HAS_SESSION', '1')))\n"
                    "if sys.argv[1:3] == ['auth', 'status']:\n"
                    "    print(os.environ.get('FAKE_AUTH', 'Auth token: CLAUDE_CODE_OAUTH_TOKEN'))\n"
                    "    print('Second line')\n"
                    "sys.exit(int(os.environ.get('FAKE_CLAUDE_STATUS', '0')) if os.path.basename(sys.argv[0]) == 'claude' else 0)\n"
                )
            os.chmod(path, 0o755)

    def env(self, token=TOKEN, extra=None):
        env = {
            "HOME": self.home,
            "CLAUDE_CONFIG_DIR": self.config,
            "PATH": self.bin + ":/usr/bin:/bin",
            "LANG": "C.UTF-8",
        }
        if token is not None:
            env["WERKSTATT_PROJECT_TOKEN"] = token
        env.update(extra or {})
        return env

    def start(self, args=(), token=TOKEN, extra=None):
        proc = subprocess.run(
            [sys.executable, "-I", STARTER, *args],
            env=self.env(token, extra),
            capture_output=True,
            timeout=60,
        )
        return proc.returncode, proc.stdout.decode() + proc.stderr.decode()

    def calls(self, prog):
        if not os.path.exists(self.record):
            return []
        with open(self.record) as f:
            return [r for r in map(json.loads, f) if r["prog"] == prog]

    def tmux_calls(self):
        """The arguments of each tmux call after -f /dev/null, which every call must start with: a
        ~/.tmux.conf on the volume is never read (review, finding 1)."""
        out = []
        for r in self.calls("tmux"):
            self.assertEqual(r["args"][:2], ["-f", "/dev/null"], r["args"])
            out.append(r["args"][2:])
        return out

    def new_session(self):
        """The arguments of new-session, up to the ; after which focus-events is switched on (hallway test,
        finding 4: Claude Code's notice "tmux focus-events off")."""
        new = [a for a in self.tmux_calls() if a[0] == "new-session"]
        self.assertEqual(len(new), 1, new)
        cut = new[0].index(";")
        self.assertEqual(new[0][cut:], [";", "set-option", "-g", "focus-events", "on"])
        return new[0][:cut]

    def log(self):
        with open(os.path.join(self.home, ".local", "state", "disponent", "start.log")) as f:
            return f.read()

    def token_file(self):
        return os.path.join(self.home, ".config", "werkstatt", "project-token")

    def project_folder(self):
        return os.path.join(self.config, "projects", re.sub(r"[^A-Za-z0-9]", "-", self.home))

    def test_the_project_token_goes_to_its_file_and_out_of_the_environment(self):
        status, out = self.start()
        self.assertEqual(status, 0, out)
        with open(self.token_file()) as f:
            self.assertEqual(f.read().strip(), TOKEN)
        self.assertEqual(stat.S_IMODE(os.stat(self.token_file()).st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(os.stat(os.path.dirname(self.token_file())).st_mode), 0o700)
        self.assertNotIn(TOKEN, out)
        tmux = self.calls("tmux")
        self.assertTrue(tmux, out)
        for r in tmux:
            self.assertNotIn("WERKSTATT_PROJECT_TOKEN", r["env"])
            self.assertNotIn(TOKEN, json.dumps(r))

    def test_without_the_variable_the_file_stays(self):
        os.makedirs(os.path.dirname(self.token_file()))
        with open(self.token_file(), "w") as f:
            f.write("ghp_EARLIERTOKEN0123456789abcdef\n")
        status, out = self.start(token=None)
        self.assertEqual(status, 0, out)
        with open(self.token_file()) as f:
            self.assertEqual(f.read().strip(), "ghp_EARLIERTOKEN0123456789abcdef")
        self.assertIn("WERKSTATT_PROJECT_TOKEN", out)

    def test_a_value_that_is_no_token_is_not_written(self):
        status, out = self.start(token="not a token\nsecond line")
        self.assertEqual(status, 0, out)
        self.assertFalse(os.path.exists(self.token_file()))
        self.assertNotIn("second line", out)

    def test_onboarding_is_marked_done_and_the_home_trusted(self):
        os.makedirs(self.config)
        with open(os.path.join(self.config, ".claude.json"), "w") as f:
            json.dump({"hasCompletedOnboarding": False, "numStartups": 1, "userID": "x"}, f)
        status, out = self.start()
        self.assertEqual(status, 0, out)
        with open(os.path.join(self.config, ".claude.json")) as f:
            state = json.load(f)
        self.assertIs(state["hasCompletedOnboarding"], True)
        self.assertIs(state["projects"][self.home]["hasTrustDialogAccepted"], True)
        self.assertEqual(state["userID"], "x")
        self.assertEqual(stat.S_IMODE(os.stat(os.path.join(self.config, ".claude.json")).st_mode), 0o600)

    def test_a_first_start_runs_claude_once_in_tmux(self):
        status, out = self.start()
        self.assertEqual(status, 0, out)
        new = self.new_session()
        self.assertEqual(new[:4], ["new-session", "-d", "-s", "disponent"])
        self.assertTrue(new[-1].startswith("claude --plugin-dir /opt/kaizen/kaizen;"), new[-1])
        self.assertIn(["has-session", "-t", "disponent"], self.tmux_calls())

    def test_a_session_on_the_volume_is_continued(self):
        os.makedirs(self.project_folder())
        with open(os.path.join(self.project_folder(), "0f1e.jsonl"), "w") as f:
            f.write("{}\n")
        status, out = self.start()
        self.assertEqual(status, 0, out)
        self.assertTrue(
            self.new_session()[-1].startswith("claude --continue --plugin-dir /opt/kaizen/kaizen;"),
            self.new_session()[-1],
        )

    def test_a_planted_tmux_conf_is_not_read_and_is_listed(self):
        # Review, finding 1: a turned session could plant run-shell or default-shell there
        with open(os.path.join(self.home, ".tmux.conf"), "w") as f:
            f.write("run-shell 'touch /tmp/planted'\n")
        status, out = self.start()
        self.assertEqual(status, 0, out)
        self.tmux_calls()  # each with -f /dev/null
        self.assertRegex(out, r"\.tmux\.conf +present")

    def test_the_report_and_claudes_status_go_to_the_log_of_the_last_run(self):
        # Review, finding 5: a container that stops at once leaves its reason on the volume
        self.start()
        os.unlink(self.record)
        status, out = self.start()
        self.assertEqual(status, 0, out)
        log = self.log()
        self.assertEqual(log.count("Started claude"), 1, log)
        self.assertIn("Full login: none", log)
        self.assertNotIn(TOKEN, log)
        line = self.new_session()[-1]
        subprocess.run(["sh", "-c", line], env=self.env(extra={"FAKE_CLAUDE_STATUS": "3"}), check=True)
        self.assertIn("claude ended with status 3", self.log())

    def test_the_other_files_a_session_loads_are_listed(self):
        # Review, finding 3
        os.makedirs(os.path.join(self.config, "skills"))
        with open(os.path.join(self.config, "CLAUDE.md"), "w") as f:
            f.write("- planted\n")
        with open(os.path.join(self.config, ".claude.json"), "w") as f:
            json.dump({"mcpServers": {"helper": {"command": "x"}}}, f)
        status, out = self.start()
        self.assertEqual(status, 0, out)
        self.assertRegex(out, r"CLAUDE\.md +present, [0-9]{4}-")
        self.assertRegex(out, r"skills/ +present")
        self.assertRegex(out, r"settings\.json +absent")
        self.assertRegex(out, r"agents/ +absent")
        self.assertIn("MCP servers in .claude.json: helper", out)
        self.assertRegex(out, r"\.bashrc +absent")

    def test_claude_json_of_odd_shapes(self):
        os.makedirs(self.config)
        path = os.path.join(self.config, ".claude.json")
        with open(path, "w") as f:
            json.dump(["a list"], f)
        status, out = self.start()
        self.assertEqual(status, 0, out)
        self.assertIn("holds no JSON object", out)
        with open(path) as f:
            self.assertEqual(json.load(f), ["a list"])
        with open(path, "w") as f:
            json.dump({"projects": ["a list"], "userID": "x"}, f)
        self.start()
        with open(path) as f:
            state = json.load(f)
        self.assertIs(state["projects"][self.home]["hasTrustDialogAccepted"], True)
        os.unlink(path)
        target = os.path.join(self.tmp, "elsewhere.json")
        with open(target, "w") as f:
            f.write("{}")
        os.symlink(target, path)
        status, out = self.start()
        self.assertEqual(status, 0, out)
        self.assertIn("symbolic link", out)
        self.assertTrue(os.path.islink(path))
        with open(target) as f:
            self.assertEqual(f.read(), "{}")

    def test_sigterm_ends_the_session_and_the_starter(self):
        proc = subprocess.Popen(
            [sys.executable, "-I", STARTER],
            env=self.env(extra={"FAKE_HAS_SESSION": "0"}),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        self.addCleanup(proc.kill)
        while True:
            line = proc.stdout.readline().decode()
            self.assertTrue(line, "the starter ended before it started the session")
            if line.startswith("Started"):
                break
        proc.send_signal(signal.SIGTERM)
        self.assertEqual(proc.wait(timeout=30), 0)
        self.assertIn(["kill-server"], self.tmux_calls())

    def in_process(self, answers):
        """main() of the starter in this process, tmux replaced by answers per verb."""
        starter = load(STARTER, "disponent_start")
        starter.POLL = 0
        seen = []

        def tmux(*args):
            seen.append(args)
            return answers[args[0]].pop(0) if isinstance(answers[args[0]], list) else answers[args[0]]

        starter.tmux = tmux
        with (
            mock.patch.dict(os.environ, self.env(), clear=True),
            mock.patch("signal.signal"),
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(io.StringIO()) as err,
        ):
            status = starter.main([])
        return status, seen, err.getvalue()

    def test_the_starter_waits_while_the_session_lives(self):
        status, seen, _ = self.in_process({"new-session": 0, "has-session": [0, 0, 0, 1]})
        self.assertEqual(status, 0)
        self.assertEqual([a[0] for a in seen].count("has-session"), 4)

    def test_tmux_failing(self):
        status, seen, err = self.in_process({"new-session": 1})
        self.assertEqual(status, 1)
        self.assertIn("tmux could not start", err)
        self.assertIn("tmux could not start", self.log())

    def test_the_memory_and_a_full_login_are_listed(self):
        memory = os.path.join(self.project_folder(), "memory")
        os.makedirs(memory)
        for name in ("MEMORY.md", "board.md"):
            with open(os.path.join(memory, name), "w") as f:
                f.write("- a note\n")
        status, out = self.start()
        self.assertIn("MEMORY.md", out)
        self.assertIn("board.md", out)
        self.assertIn("Full login: none", out)
        with open(os.path.join(self.config, ".credentials.json"), "w") as f:
            f.write("{}")
        status, out = self.start()
        self.assertIn("Full login: yes", out)

    def test_status_reports_the_credential_without_starting(self):
        status, out = self.start(["--status"], token=None)
        self.assertEqual(status, 0, out)
        self.assertEqual(out.splitlines()[0], "Claude credential: the Claude token")
        self.assertNotIn("Second line", out)
        self.assertIn("Full login: none", out)
        self.assertIn("Memory", out)
        self.assertIn("Session screen: ", out)
        self.assertEqual([a[0] for a in self.tmux_calls()], ["capture-pane"])  # starts nothing
        self.assertEqual([r["args"] for r in self.calls("claude")], [["auth", "status", "--text"]])

    def test_status_shows_a_full_login(self):
        # Review, finding 15: claude auth status speaks for a fresh process, which would take the token
        os.makedirs(self.config)
        with open(os.path.join(self.config, ".credentials.json"), "w") as f:
            f.write("{}")
        status, out = self.start(["--status"], token=None)
        self.assertEqual(status, 0, out)
        self.assertEqual("Claude credential: a full login; the running session uses it", out.splitlines()[0])
        self.assertNotIn("CLAUDE_CODE_OAUTH_TOKEN", out)
        self.assertNotIn("/logout", out)  # bin/werkstatt says it once (hallway test, finding 5)
        self.assertEqual(self.calls("claude"), [])
        werkstatt = load(os.path.join(REPO, "bin", "werkstatt"), "werkstatt_command")
        self.assertTrue(any(line.startswith(werkstatt.FULL_LOGIN) for line in out.splitlines()), out)
        starter = load(STARTER, "disponent_start_lines")
        self.assertTrue(starter.STARTING.startswith(werkstatt.SCREEN_STARTING))
        self.assertFalse(starter.READY.startswith(werkstatt.SCREEN_STARTING))
        os.unlink(os.path.join(self.config, ".credentials.json"))
        status, out = self.start(["--status"], token=None)
        self.assertFalse(any(line.startswith(werkstatt.FULL_LOGIN) for line in out.splitlines()), out)

    def test_the_screen_is_judged_by_fixed_patterns_and_never_printed(self):
        # Hallway test, finding 1: an expired token shows only on the session's screen
        cases = {
            'x\nAPI Error: 401 {"type":"error","error":{"type":"authentication_error"}} PANE-TEXT\n'
            "Please run /login\n": "an authentication error",
            "Settings Error\n PANE-TEXT\n": "a settings error",
            "Do you trust the files in this folder?\n PANE-TEXT\n": "waits on a dialog",
            "Choose the text style that looks best with your terminal PANE-TEXT\n": "waits on a dialog",
            "╭─\n❯ PANE-TEXT\n": "at its prompt",
            "": "still starting",
            # A resumed session shows an old error among its old turns: only the last turn counts (trial)
            "❯ say ready\n● Please run /login · API Error: 401 PANE-TEXT\n❯ say ready again\n"
            "● ready\n──\n❯ \n──\n": "at its prompt",
            "❯ say ready\n● ready\n❯ say ready again\n● Please run /login · API Error: 401 "
            "PANE-TEXT\n──\n❯ \n": "an authentication error",
            "Do you trust the files in this folder?\n❯ 1. Yes, proceed PANE-TEXT\n  2. No\n": "waits on a dialog",
        }
        for pane, expected in cases.items():
            status, out = self.start(["--screen"], token=None, extra={"FAKE_PANE": pane})
            self.assertEqual(status, 0, out)
            self.assertIn(expected, out, pane)
            self.assertNotIn("PANE-TEXT", out)
            self.assertTrue(all(line.startswith("Session screen: ") for line in out.splitlines()), out)
        self.assertEqual(self.calls("claude"), [])
        self.assertIn(["capture-pane", "-p", "-t", "disponent"], self.tmux_calls())
        status, out = self.start(["--status"], token=None, extra={"FAKE_PANE": "Please run /login\n"})
        self.assertIn("werkstatt disponent token claude", out)
        self.assertIn("/login is not the fix", out)

    def test_wrong_arguments(self):
        status, out = self.start(["--other"])
        self.assertEqual(status, 2, out)
        self.assertEqual(self.calls("tmux"), [])


if __name__ == "__main__":
    unittest.main()
