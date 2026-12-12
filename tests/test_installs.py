"""Tests of the install step's reading of enrolment/installs and of a plugin's installed commit
(change 6-enrolment-machine-half, requirement "What a machine gets is Werkstatt's list, pinned").
The installs themselves are tried in a VM: tests/vm/enrolment-machine-half.sh and the change's
trials.md."""
import importlib.machinery
import importlib.util
import json
import os
import shutil
import subprocess
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STEP = os.path.join(REPO, "enrolment", "place.d", "20-installs")


def load():
    loader = importlib.machinery.SourceFileLoader("installs", STEP)
    spec = importlib.util.spec_from_loader("installs", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


class Installs(unittest.TestCase):

    def setUp(self):
        self.step = load()
        self.tmp = tempfile.mkdtemp(prefix="test-installs-")
        self.addCleanup(shutil.rmtree, self.tmp)

    def test_the_list_of_the_tree(self):
        plan = self.step.read_installs(REPO)
        self.assertEqual(plan["claude"], "stable")
        self.assertEqual(plan["apt"], ["xvfb", "xterm", "xdotool", "imagemagick"])
        self.assertEqual(plan["dnf"], ["xorg-x11-server-Xvfb", "xterm", "xdotool", "ImageMagick"])
        self.assertEqual(plan["gh"], "cli.github.com")
        with open(os.path.join(REPO, "enrolment", "kaizen.pin")) as f:
            pin = dict(line.strip().split("=", 1) for line in f if "=" in line and not line.startswith("#"))
        markets = {p[0]: p for p in plan["plugins"]}
        self.assertEqual(markets["uellue"], ("uellue", pin["repository"] + ".git", pin["commit"], "kaizen"))
        # uellue-bot/werkstatt#49: until the plugin's release, the commit of the plugin's own repository on which s1
        # and s2 (and the fixes of uellue-bot/skills#29) were merged
        self.assertEqual(pin["repository"], "https://github.com/uellue/skills")
        self.assertEqual(pin["commit"], "dd4156a5b4b6dbb3e73e9f5c1b6a67f7cc509f18")
        self.assertRegex(markets["mattpocock"][2], "^[0-9a-f]{40}$")
        self.assertEqual(plan["node"], "22")
        self.assertEqual(plan["npm"], "@fission-ai/openspec")

    def write_list(self, text):
        os.makedirs(os.path.join(self.tmp, "enrolment"))
        shutil.copy(os.path.join(REPO, "enrolment", "kaizen.pin"), os.path.join(self.tmp, "enrolment"))
        with open(os.path.join(self.tmp, "enrolment", "installs"), "w") as f:
            f.write(text)

    def test_a_plugin_without_a_full_commit_is_refused(self):
        self.write_list("plugin=m https://github.com/o/r.git abc1234 p\n")
        with self.assertRaises(self.step.Refused):
            self.step.read_installs(self.tmp)

    def test_an_unknown_line_is_refused(self):
        self.write_list("pip=something\n")
        with self.assertRaises(self.step.Refused):
            self.step.read_installs(self.tmp)

    def test_dnf_and_gh_lines_are_checked(self):
        # Change distros, decision 14: gh comes from GitHub's repository, named by one value only
        for text in ("dnf=xterm;rm\n", "gh=example.org\n", "gh=\n"):
            with self.subTest(text=text):
                shutil.rmtree(os.path.join(self.tmp, "enrolment"), ignore_errors=True)
                self.write_list(text)
                with self.assertRaises(self.step.Refused):
                    self.step.read_installs(self.tmp)

    def os_release(self, text):
        path = os.path.join(self.tmp, "os-release")
        with open(path, "w") as f:
            f.write(text)
        return path

    def test_the_package_tool_from_os_release(self):
        # Change distros, decision 10: the machine's own /etc/os-release decides apt or dnf
        cases = {'ID=debian\nVERSION_ID="13"\n': "apt",
                 'ID=ubuntu\nID_LIKE=debian\n': "apt",
                 'ID="rocky"\nID_LIKE="rhel centos fedora"\n': "dnf",
                 'ID=arch\n': None}
        for text, tool in cases.items():
            with self.subTest(text=text):
                self.assertEqual(self.step.package_tool(self.os_release(text)), tool)
        self.assertIsNone(self.step.package_tool(os.path.join(self.tmp, "none")))

    def test_the_items_follow_the_package_tool(self):
        said = []

        class Stand:
            def __init__(self, user, home):
                pass

            def __getattr__(self, kind):
                def do(*args):
                    return f"{kind} {' '.join(map(str, args))} done."
                return do
        self.step.Installs = Stand
        plan = self.step.read_installs(REPO)
        self.step.install(plan, "egg", self.tmp, said.append, tool="dnf")
        self.assertIn("Installing the packages xorg-x11-server-Xvfb xterm xdotool ImageMagick with dnf ...", said)
        self.assertIn("Installing gh from GitHub's repository cli.github.com ...", said)
        self.assertIn("gh dnf done.", said)
        self.assertFalse([line for line in said if "apt" in line], said)
        with self.assertRaises(self.step.Refused):
            self.step.install(plan, "egg", self.tmp, said.append, tool=None)

    def test_each_install_is_said_as_it_starts_and_ends(self):
        # Issue 46: the installs take minutes; each item shows as it starts, its result as it ends, not all at
        # the step's end
        said = []

        class Stand:
            def __init__(self, user, home):
                pass

            def __getattr__(self, kind):
                def do(*args):
                    said.append(f"(doing {kind})")
                    return f"{kind} done."
                return do
        self.step.Installs = Stand
        self.step.install(self.step.read_installs(REPO), "egg", self.tmp, said.append, tool="apt")
        # devvm#13's review: ~/.local/bin on the PATH of every shell, first, as the tools below go there
        self.assertEqual(said[:3], ["Installing the PATH line at the top of ~/.bashrc ...", "(doing path_line)",
                                    "path_line done."])
        self.assertEqual(said[3:6], ["Installing the packages xvfb xterm xdotool imagemagick with apt ...",
                                     "(doing apt)", "apt done."])
        self.assertEqual(said[6:9], ["Installing gh from GitHub's repository cli.github.com ...", "(doing gh)",
                                     "gh done."])
        self.assertEqual(said[9], "Installing Claude Code, channel stable ...")
        self.assertIn("Installing the plugin kaizen@uellue ...", said)
        self.assertIn("Installing Node.js 22 ...", said)
        self.assertEqual(said[-3:], ["Installing @fission-ai/openspec with npm ...", "(doing npm)", "npm done."])

    def test_the_path_line_at_the_top_of_bashrc_once(self):
        # In an agent machine setup-dev runs Werkstatt's enrolment, not devvm's guest/setup-dev.sh, so the enrolment
        # writes the same PATH line devvm's script writes since devvm's c951bbe (devvm#13), once, at the top
        self.assertIn('[[ "$PATH" =~ "$HOME/.local/bin:$HOME/bin:" ]] || '
                      'export PATH="$HOME/.local/bin:$HOME/bin:$PATH"', self.step.PATH_LINE)
        bashrc = os.path.join(self.tmp, ".bashrc")
        with open(bashrc, "w") as f:
            f.write("# Debian's .bashrc\ncase $- in *i*) ;; *) return;; esac\n")
        for _ in range(2):
            subprocess.run(["python3", "-I", "-c", self.step.TOP_OF_BASHRC, bashrc, self.step.PATH_LINE], check=True)
        with open(bashrc) as f:
            lines = f.read().splitlines()
        self.assertEqual(lines[0], self.step.PATH_LINE)
        self.assertEqual(lines.count(self.step.PATH_LINE), 1)
        self.assertEqual(lines[1:], ["# Debian's .bashrc", "case $- in *i*) ;; *) return;; esac"])
        # And bash, given the line, has ~/.local/bin first, once, also when it runs twice
        out = subprocess.run(["bash", "--norc", "-c", f'{self.step.PATH_LINE}\n{self.step.PATH_LINE}\necho "$PATH"'],
                             env={"HOME": "/home/egg", "PATH": "/usr/bin:/bin"}, capture_output=True, text=True)
        self.assertEqual(out.stdout.strip(), "/home/egg/.local/bin:/home/egg/bin:/usr/bin:/bin")

    def test_the_installed_commit_is_read_from_claudes_record(self):
        folder = os.path.join(self.tmp, ".claude", "plugins")
        os.makedirs(folder)
        with open(os.path.join(folder, "installed_plugins.json"), "w") as f:
            json.dump({"version": 2, "plugins": {"kaizen@uellue": [
                {"scope": "project", "gitCommitSha": "0" * 40},
                {"scope": "user", "gitCommitSha": "a" * 40}]}}, f)
        self.assertEqual(self.step.installed_commit(self.tmp, "kaizen", "uellue"), "a" * 40)
        self.assertIsNone(self.step.installed_commit(self.tmp, "other", "uellue"))


if __name__ == "__main__":
    unittest.main()
