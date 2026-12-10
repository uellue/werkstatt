"""Tests of the Disponent's image files and its starter, without a container.

Scenarios cited are those of openspec/changes/disponent/specs/disponent/spec.md. The image's managed
settings are placed into a scratch folder by the same step the image build runs
(enrolment/place.d/40-reading-helper); the starter runs with a scratch HOME and stand-ins for tmux
and claude on PATH. Building and running the image is tried by hand (the change's probes.md).
"""
import importlib.machinery
import importlib.util
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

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
        shutil.copy(os.path.join(DISPONENT, "managed-settings.json"), os.path.join(drop_ins, "50-disponent.json"))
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
        lines = [line for line in re.sub(r"\\\n\s*", " ", text).splitlines() if line and not line.startswith("#")]
        self.assertTrue(lines[0].startswith("FROM debian:trixie-slim"), lines[0])
        place = next(i for i, line in enumerate(lines) if "enrolment/place.d/40-reading-helper --vm" in line)
        self.assertIn("--params", lines[place])
        self.assertIn("managed-settings.d", " ".join(lines[:place + 1]))
        self.assertRegex(text, r"COPY enrolment/disponent/managed-settings\.json "
                               r"/etc/claude-code/managed-settings\.d/50-disponent\.json")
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
                f.write(f"#!{sys.executable}\n"
                        "import json, os, sys\n"
                        f"with open({self.record!r}, 'a') as f:\n"
                        f"    f.write(json.dumps({{'prog': {name!r}, 'args': sys.argv[1:], 'env': dict(os.environ)}}) + '\\n')\n"
                        "if sys.argv[1:2] == ['has-session']:\n"
                        "    sys.exit(1)\n"
                        "if sys.argv[1:3] == ['auth', 'status']:\n"
                        "    print(os.environ.get('FAKE_AUTH', 'Auth token: CLAUDE_CODE_OAUTH_TOKEN'))\n"
                        "    print('Second line')\n")
            os.chmod(path, 0o755)

    def start(self, args=(), token=TOKEN, extra=None):
        env = {"HOME": self.home, "CLAUDE_CONFIG_DIR": self.config, "PATH": self.bin + ":/usr/bin:/bin",
               "LANG": "C.UTF-8"}
        if token is not None:
            env["WERKSTATT_PROJECT_TOKEN"] = token
        env.update(extra or {})
        proc = subprocess.run([sys.executable, "-I", STARTER, *args], env=env, capture_output=True, timeout=60)
        return proc.returncode, proc.stdout.decode() + proc.stderr.decode()

    def calls(self, prog):
        if not os.path.exists(self.record):
            return []
        with open(self.record) as f:
            return [r for r in map(json.loads, f) if r["prog"] == prog]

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
        new = [r["args"] for r in self.calls("tmux") if r["args"][0] == "new-session"]
        self.assertEqual(len(new), 1, new)
        self.assertEqual(new[0][:4], ["new-session", "-d", "-s", "disponent"])
        self.assertEqual(new[0][-1], "claude")
        self.assertIn(["has-session", "-t", "disponent"], [r["args"] for r in self.calls("tmux")])

    def test_a_session_on_the_volume_is_continued(self):
        os.makedirs(self.project_folder())
        with open(os.path.join(self.project_folder(), "0f1e.jsonl"), "w") as f:
            f.write("{}\n")
        status, out = self.start()
        self.assertEqual(status, 0, out)
        new = [r["args"] for r in self.calls("tmux") if r["args"][0] == "new-session"]
        self.assertEqual(new[0][-1], "claude --continue")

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
        self.assertIn("/logout", out)

    def test_status_reports_the_credential_without_starting(self):
        status, out = self.start(["--status"], token=None)
        self.assertEqual(status, 0, out)
        self.assertEqual(out.splitlines()[0], "Claude Code: Auth token: CLAUDE_CODE_OAUTH_TOKEN")
        self.assertNotIn("Second line", out)
        self.assertIn("Full login: none", out)
        self.assertIn("Memory", out)
        self.assertEqual(self.calls("tmux"), [])
        self.assertEqual([r["args"] for r in self.calls("claude")], [["auth", "status", "--text"]])

    def test_status_shows_a_full_login(self):
        os.makedirs(self.config)
        with open(os.path.join(self.config, ".credentials.json"), "w") as f:
            f.write("{}")
        status, out = self.start(["--status"], token=None, extra={"FAKE_AUTH": "Login method: Claude account"})
        self.assertEqual(status, 0, out)
        self.assertIn("Claude Code: Login method: Claude account", out)
        self.assertIn("Full login: yes", out)

    def test_wrong_arguments(self):
        status, out = self.start(["--other"])
        self.assertEqual(status, 2, out)
        self.assertEqual(self.calls("tmux"), [])


if __name__ == "__main__":
    unittest.main()
