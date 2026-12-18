"""Tests of the install step's reading of enrolment/installs and of a plugin's installed commit
(change 6-enrolment-machine-half, requirement "What a machine gets is Werkstatt's list, pinned").
The installs themselves are tried in a VM: tests/vm/enrolment-machine-half.sh and the change's
trials.md."""

import hashlib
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
        # xz: tar unpacks Node.js's .tar.xz with it, which a distribution's container image may lack
        # (change containers, the trial of task 4.3: "tar (child): xz: Cannot exec")
        # python3-venv: pre-commit's virtual environment (change pre-commit)
        # jq: a tool for the sessions, which reach for it by habit; Werkstatt's code does not use it
        # (the principal, 2026-12-16, item 245)
        self.assertEqual(
            plan["apt"], ["xvfb", "xterm", "xdotool", "imagemagick", "xz-utils", "python3-venv", "jq"]
        )
        self.assertEqual(plan["dnf"], ["xorg-x11-server-Xvfb", "xterm", "xdotool", "ImageMagick", "xz", "jq"])
        self.assertEqual(plan["gh"], "cli.github.com")
        with open(os.path.join(REPO, "enrolment", "kaizen.pin")) as f:
            pin = dict(line.strip().split("=", 1) for line in f if "=" in line and not line.startswith("#"))
        markets = {p[0]: p for p in plan["plugins"]}
        self.assertEqual(markets["uellue"], ("uellue", pin["repository"] + ".git", pin["commit"], "kaizen"))
        # Until the plugin's release, a commit of the plugin's own repository: since 2026-12-18 the head of its main
        # (first the commit that merged s1 and s2, uellue-bot/werkstatt#49)
        self.assertEqual(pin["repository"], "https://github.com/uellue/skills")
        self.assertEqual(pin["commit"], "adb15989ba932b07e756911874f4b7d1f811d30c")
        self.assertRegex(markets["mattpocock"][2], "^[0-9a-f]{40}$")
        self.assertEqual(plan["node"], "22")
        self.assertEqual(plan["npm"], "@fission-ai/openspec")
        # Change pre-commit: pre-commit 4.7.0 of 2026-10-12 (PyPI), gitleaks 8.30.1 of 2026-03-21 with the SHA256
        # of gitleaks_8.30.1_linux_x64.tar.gz that the release's gitleaks_8.30.1_checksums.txt names
        self.assertEqual(plan["pre-commit"], "4.7.0")
        self.assertEqual(
            plan["gitleaks"], ("8.30.1", "551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb")
        )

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

    def test_pre_commit_and_gitleaks_lines_are_checked(self):
        for text in (
            "pre-commit=4.7\n",
            "pre-commit=latest\n",
            "gitleaks=8.30.1\n",
            "gitleaks=8.30.1 abc\n",
            "gitleaks=v8.30.1 " + "a" * 64 + "\n",
            "gitleaks=8.30.1 " + "A" * 64 + "\n",
        ):
            with self.subTest(text=text):
                shutil.rmtree(os.path.join(self.tmp, "enrolment"), ignore_errors=True)
                self.write_list(text)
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
        cases = {
            'ID=debian\nVERSION_ID="13"\n': "apt",
            "ID=ubuntu\nID_LIKE=debian\n": "apt",
            'ID="rocky"\nID_LIKE="rhel centos fedora"\n': "dnf",
            "ID=arch\n": None,
        }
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
        self.assertIn(
            "Installing the packages xorg-x11-server-Xvfb xterm xdotool ImageMagick xz jq with dnf ...", said
        )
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
        self.assertEqual(
            said[:3],
            ["Installing the PATH line at the top of ~/.bashrc ...", "(doing path_line)", "path_line done."],
        )
        self.assertEqual(
            said[3:6],
            [
                "Installing the packages xvfb xterm xdotool imagemagick xz-utils python3-venv jq with apt ...",
                "(doing apt)",
                "apt done.",
            ],
        )
        self.assertEqual(
            said[6:9], ["Installing gh from GitHub's repository cli.github.com ...", "(doing gh)", "gh done."]
        )
        self.assertEqual(said[9], "Installing Claude Code, channel stable ...")
        self.assertIn("Installing the plugin kaizen@uellue ...", said)
        self.assertIn("Installing Node.js 22 ...", said)
        self.assertIn("Installing pre-commit 4.7.0 ...", said)
        self.assertIn("Installing gitleaks 8.30.1 ...", said)
        self.assertEqual(
            said[-3:], ["Installing @fission-ai/openspec with npm ...", "(doing npm)", "npm done."]
        )

    def test_the_path_line_at_the_top_of_bashrc_once(self):
        # In an agent machine setup-dev runs Werkstatt's enrolment, not devvm's guest/setup-dev.sh, so the enrolment
        # writes the same PATH line devvm's script writes since devvm's c951bbe (devvm#13), once, at the top
        self.assertIn(
            '[[ "$PATH" =~ "$HOME/.local/bin:$HOME/bin:" ]] || '
            'export PATH="$HOME/.local/bin:$HOME/bin:$PATH"',
            self.step.PATH_LINE,
        )
        bashrc = os.path.join(self.tmp, ".bashrc")
        with open(bashrc, "w") as f:
            f.write("# Debian's .bashrc\ncase $- in *i*) ;; *) return;; esac\n")
        for _ in range(2):
            subprocess.run(
                ["python3", "-I", "-c", self.step.TOP_OF_BASHRC, bashrc, self.step.PATH_LINE], check=True
            )
        with open(bashrc) as f:
            lines = f.read().splitlines()
        self.assertEqual(lines[0], self.step.PATH_LINE)
        self.assertEqual(lines.count(self.step.PATH_LINE), 1)
        self.assertEqual(lines[1:], ["# Debian's .bashrc", "case $- in *i*) ;; *) return;; esac"])
        # And bash, given the line, has ~/.local/bin first, once, also when it runs twice
        out = subprocess.run(
            ["bash", "--norc", "-c", f'{self.step.PATH_LINE}\n{self.step.PATH_LINE}\necho "$PATH"'],
            env={"HOME": "/home/egg", "PATH": "/usr/bin:/bin"},
            capture_output=True,
            text=True,
        )
        self.assertEqual(out.stdout.strip(), "/home/egg/.local/bin:/home/egg/bin:/usr/bin:/bin")

    # Review 1 of change distros, finding 2: Installs.dnf and Installs.gh with a stubbed run, the commands each
    # runs and the files each writes; finding 1: GitHub's key comes with the tree, nothing is downloaded for it

    def stub_commands(self, missing=(), unavailable=()):
        """run and status of the step replaced: each command recorded, gh --version answered; rpm -q fails for
        MISSING, dnf list --available for UNAVAILABLE."""
        ran = []

        def run(cmd, what, env=None):
            ran.append(list(cmd))
            return "gh version 2.107.0 (2026-11-20)\n" if cmd[:2] == ["gh", "--version"] else ""

        def status(cmd, env=None):
            ran.append(list(cmd))
            return (
                1
                if (cmd[:2] == ["rpm", "-q"] and cmd[2] in missing)
                or (cmd[:3] == ["dnf", "-q", "list"] and cmd[-1] in unavailable)
                else 0
            )

        self.step.run, self.step.status = run, status
        return ran

    def stub_paths(self):
        # A umask that would leave the keys unreadable to apt's and dnf's helpers unless the step sets the mode
        self.addCleanup(os.umask, os.umask(0o077))
        for name in ("GH_KEYRING", "GH_APT_LIST", "GH_RPM_REPO", "GH_RPM_KEY"):
            setattr(self.step, name, os.path.join(self.tmp, "etc", name.lower()))

    def read(self, path, mode="r"):
        with open(path, mode) as f:
            return f.read()

    def test_the_keys_of_github_come_with_the_tree(self):
        # As published at https://cli.github.com/packages/ and checked on 2026-12-12 against the SHA256 sums and the
        # fingerprints 2C6106201985B60E6C7AC87323F3D4EA75716059 (expired) and
        # 7F38BBB59D064DBCB3D84D725612B36462313325 that https://github.com/cli/cli/blob/trunk/docs/install_linux.md
        # lists
        sums = {
            "githubcli-archive-keyring.gpg": "6084d5d7bd8e288441e0e94fc6275570895da18e6751f70f057485dc2d1a811b",
            "githubcli-archive-keyring.asc": "cec6e9ed82d3949ca5f4428cc968b41ef5e7416cb3653cdfc2a421977663bbfd",
        }
        for name, digest in sums.items():
            with self.subTest(name=name):
                path = os.path.join(REPO, "enrolment", "keys", name)
                self.assertEqual(hashlib.sha256(self.read(path, "rb")).hexdigest(), digest)

    def test_gh_on_apt_from_githubs_repository_with_the_shipped_key(self):
        self.stub_paths()
        ran = self.stub_commands()
        said = self.step.Installs("egg", self.tmp).gh("apt")
        self.assertEqual(
            ran,
            [["apt-get", "update", "-qq"], ["apt-get", "install", "-y", "-qq", "gh"], ["gh", "--version"]],
        )
        self.assertEqual(said, "gh version 2.107.0 (2026-11-20), from GitHub's repository.")
        self.assertEqual(
            self.read(self.step.GH_KEYRING, "rb"),
            self.read(os.path.join(REPO, "enrolment", "keys", "githubcli-archive-keyring.gpg"), "rb"),
        )
        self.assertEqual(os.stat(self.step.GH_KEYRING).st_mode & 0o777, 0o644)
        self.assertEqual(
            self.read(self.step.GH_APT_LIST),
            f"deb [arch=amd64 signed-by={self.step.GH_KEYRING}] https://cli.github.com/packages stable "
            "main\n",
        )
        # A key fetched by an earlier enrolment is replaced by the tree's
        with open(self.step.GH_KEYRING, "wb") as f:
            f.write(b"another key")
        self.step.Installs("egg", self.tmp).gh("apt")
        self.assertEqual(
            self.read(self.step.GH_KEYRING, "rb"),
            self.read(os.path.join(REPO, "enrolment", "keys", "githubcli-archive-keyring.gpg"), "rb"),
        )

    def test_gh_on_dnf_from_githubs_repository_with_the_shipped_key(self):
        self.stub_paths()
        ran = self.stub_commands()
        self.step.Installs("egg", self.tmp).gh("dnf")
        self.assertEqual(ran, [["dnf", "install", "-y", "-q", "gh"], ["gh", "--version"]])
        self.assertEqual(
            self.read(self.step.GH_RPM_KEY),
            self.read(os.path.join(REPO, "enrolment", "keys", "githubcli-archive-keyring.asc")),
        )
        self.assertEqual(os.stat(self.step.GH_RPM_KEY).st_mode & 0o777, 0o644)
        self.assertEqual(
            self.read(self.step.GH_RPM_REPO),
            "[gh-cli]\nname=packages for the GitHub CLI\nbaseurl=https://cli.github.com/packages/rpm\n"
            f"enabled=1\ngpgcheck=1\ngpgkey=file://{self.step.GH_RPM_KEY}\n",
        )

    def test_dnf_installs_what_is_missing_after_epel_and_crb(self):
        ran = self.stub_commands(missing=("epel-release", "xterm", "xdotool"), unavailable=("xdotool",))
        said = self.step.Installs("egg", self.tmp).dnf(["xterm", "xdotool", "ImageMagick"])
        self.assertEqual(
            [c for c in ran if c[0] != "rpm" and c[:3] != ["dnf", "-q", "list"]],
            [
                ["dnf", "install", "-y", "-q", "epel-release"],
                ["crb", "enable"],
                ["dnf", "install", "-y", "-q", "xterm"],
            ],
        )
        self.assertEqual(
            said,
            "Packages installed: xterm. No package of xdotool for this machine: the kaizen "
            "hallway test by eye cannot run here.",
        )
        # All there: nothing is run but the queries
        ran = self.stub_commands()
        said = self.step.Installs("egg", self.tmp).dnf(["xterm"])
        self.assertEqual(ran, [["rpm", "-q", "xterm"]])
        self.assertEqual(said, "Packages: all of xterm were installed already.")

    # Change pre-commit: gitleaks's release archive, checked against the SHA256 of the list before it is unpacked

    def without_user_prefix(self, cmd):
        prefix = self.step.as_user_prefix("egg", self.tmp)
        return list(cmd[len(prefix) :]) if list(cmd[: len(prefix)]) == prefix else list(cmd)

    def stub_downloads(self, content):
        """run replaced: mktemp answers a scratch folder, curl -o writes CONTENT, gitleaks version answers 8.30.1;
        status answers 0. Returns the list of commands run."""
        ran, scratch = [], os.path.join(self.tmp, "scratch")
        os.makedirs(scratch)

        def run(cmd, what, env=None):
            cmd = self.without_user_prefix(cmd)
            ran.append(cmd)
            if cmd[0] == "mktemp":
                return scratch + "\n"
            if cmd[0] == "curl":
                with open(cmd[cmd.index("-o") + 1], "wb") as f:
                    f.write(content)
            if cmd[-1] == "version":
                return "8.30.1\n"
            return ""

        self.step.run = run
        self.step.status = lambda cmd, env=None: 0
        return ran

    def test_gitleaks_with_its_checksum_checked(self):
        archive = b"the archive"
        ran = self.stub_downloads(archive)
        said = self.step.Installs("egg", self.tmp).gitleaks("8.30.1", hashlib.sha256(archive).hexdigest())
        self.assertEqual(said, "gitleaks 8.30.1 installed in ~/.local/bin, checksum verified.")
        names = [c[0] for c in ran]
        self.assertEqual(
            names,
            [
                "mktemp",
                "curl",
                "tar",
                "mkdir",
                "install",
                "rm",
                os.path.join(self.tmp, ".local", "bin", "gitleaks"),
            ],
        )
        self.assertIn(
            "https://github.com/gitleaks/gitleaks/releases/download/v8.30.1/gitleaks_8.30.1_linux_x64.tar.gz",
            ran[1],
        )

    def test_gitleaks_with_another_checksum_is_refused_before_it_is_unpacked(self):
        ran = self.stub_downloads(b"another archive")
        with self.assertRaises(self.step.Refused) as cm:
            self.step.Installs("egg", self.tmp).gitleaks("8.30.1", "0" * 64)
        self.assertIn("does not match the SHA256 of enrolment/installs", str(cm.exception))
        self.assertEqual([c[0] for c in ran], ["mktemp", "curl"])

    def stub_pythons(self, pythons):
        """run and status replaced: PYTHONS answer as Python 3.11 or later, every other one fails."""
        ran = []

        def run(cmd, what, env=None):
            ran.append(self.without_user_prefix(cmd))
            return "pre-commit 4.7.0\n" if cmd[-1] == "--version" else ""

        def status(cmd, env=None):
            cmd = self.without_user_prefix(cmd)
            ran.append(cmd)
            return 0 if cmd[0] in pythons else 1

        self.step.run, self.step.status = run, status
        return ran

    def test_pre_commit_in_a_virtual_environment_of_the_machines_python(self):
        ran = self.stub_pythons(["python3"])
        said = self.step.Installs("egg", self.tmp).pre_commit("4.7.0", "apt")
        env = os.path.join(self.tmp, ".local", "lib", "pre-commit")
        self.assertIn(["python3", "-m", "venv", "--clear", env], ran)
        self.assertIn(
            [
                os.path.join(env, "bin", "python"),
                "-m",
                "pip",
                "install",
                "--quiet",
                "--disable-pip-version-check",
                "pre-commit==4.7.0",
            ],
            ran,
        )
        self.assertIn(
            [
                "ln",
                "-sfn",
                os.path.join(env, "bin", "pre-commit"),
                os.path.join(self.tmp, ".local", "bin", "pre-commit"),
            ],
            ran,
        )
        self.assertFalse([c for c in ran if c[0] in ("apt-get", "dnf")], ran)
        self.assertEqual(said, "pre-commit 4.7.0 installed from PyPI, with python3.")

    def test_pre_commit_on_rocky_9_gets_python_3_12(self):
        # Rocky 9's python3 is 3.9; pre-commit 4.7.0 needs 3.11 or later (PyPI: Requires-Python >=3.11)
        ran = self.stub_pythons([])
        with self.assertRaises(
            self.step.Refused
        ):  # python3.12 still fails after its install in this stand-in
            self.step.Installs("egg", self.tmp).pre_commit("4.7.0", "dnf")
        self.assertIn(["dnf", "install", "-y", "-q", "python3.12"], ran)
        ran = self.stub_pythons(["python3.12"])
        said = self.step.Installs("egg", self.tmp).pre_commit("4.7.0", "dnf")
        self.assertEqual(said, "pre-commit 4.7.0 installed from PyPI, with python3.12.")
        self.assertFalse([c for c in ran if c[0] == "dnf"], ran)

    def test_pre_commit_on_ubuntu_22_04_gets_python_3_11(self):
        ran = self.stub_pythons([])
        with self.assertRaises(self.step.Refused):
            self.step.Installs("egg", self.tmp).pre_commit("4.7.0", "apt")
        self.assertIn(
            ["apt-get", "install", "-y", "-qq", "--no-install-recommends", "python3.11", "python3.11-venv"],
            ran,
        )

    def test_a_second_enrolment_keeps_pre_commit_and_gitleaks_at_their_versions(self):
        # Review of the build, finding 9: only the version queries run
        bin_dir = os.path.join(self.tmp, ".local", "bin")
        os.makedirs(bin_dir)
        for name in ("pre-commit", "gitleaks"):
            with open(os.path.join(bin_dir, name), "w"):
                pass
        ran = []

        def run(cmd, what, env=None):
            ran.append(self.without_user_prefix(cmd))
            return "pre-commit 4.7.0\n" if cmd[-1] == "--version" else "8.30.1\n"

        self.step.run = run
        self.step.status = lambda cmd, env=None: ran.append(self.without_user_prefix(cmd)) or 0
        i = self.step.Installs("egg", self.tmp)
        self.assertEqual(i.pre_commit("4.7.0", "apt"), "pre-commit 4.7.0 was installed already.")
        self.assertEqual(i.gitleaks("8.30.1", "0" * 64), "gitleaks 8.30.1 was installed already.")
        self.assertEqual({c[-1] for c in ran}, {"--version", "version"}, ran)

    def test_the_installed_commit_is_read_from_claudes_record(self):
        folder = os.path.join(self.tmp, ".claude", "plugins")
        os.makedirs(folder)
        with open(os.path.join(folder, "installed_plugins.json"), "w") as f:
            json.dump(
                {
                    "version": 2,
                    "plugins": {
                        "kaizen@uellue": [
                            {"scope": "project", "gitCommitSha": "0" * 40},
                            {"scope": "user", "gitCommitSha": "a" * 40},
                        ]
                    },
                },
                f,
            )
        self.assertEqual(self.step.installed_commit(self.tmp, "kaizen", "uellue"), "a" * 40)
        self.assertIsNone(self.step.installed_commit(self.tmp, "other", "uellue"))


if __name__ == "__main__":
    unittest.main()
