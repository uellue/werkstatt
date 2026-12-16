"""Tests of the reading helper's hook, its settings, its placing step and its instruction lines
(change 4-reading-helper, capability tracker-reading-guard).

The hook is run as Claude Code runs it: a PreToolUse event as JSON on standard input, in the form
of Claude Code's hooks reference (https://code.claude.com/docs/en/hooks, "PreToolUse input",
read 2026-12-03). Scenarios cited are those of
openspec/changes/4-reading-helper/specs/tracker-reading-guard/spec.md. What needs a session
(that Claude Code acts on the hook's answer and on the deny rules) is tried in a VM; see the
change's probes.md.
"""

import importlib.machinery
import importlib.util
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = os.path.join(REPO, "enrolment", "reading-helper")
HOOK = os.path.join(FILES, "werkstatt-reading-guard")
STEP = os.path.join(REPO, "enrolment", "place.d", "40-reading-helper")
FRAGMENT = os.path.join(REPO, "enrolment", "instructions.d", "40-reading-helper.md")


def load(path, name):
    loader = importlib.machinery.SourceFileLoader(name, path)
    spec = importlib.util.spec_from_loader(name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


guard = load(HOOK, "werkstatt_reading_guard")


def event(tool, **tool_input):
    return {
        "session_id": "abc123",
        "transcript_path": "/home/dev/.claude/projects/x/abc123.jsonl",
        "cwd": "/opt/werkstatt/claude-home",
        "permission_mode": "default",
        "hook_event_name": "PreToolUse",
        "tool_name": tool,
        "tool_input": tool_input,
        "tool_use_id": "toolu_01ABC",
    }


def bash(command):
    return event("Bash", command=command, description="Run a command")


class HookRun(unittest.TestCase):
    """The hook as a program, with its own state folder."""

    def setUp(self):
        self.state = tempfile.mkdtemp(prefix="test-reading-guard-")
        self.addCleanup(shutil.rmtree, self.state)

    def run_hook(self, stdin):
        env = dict(os.environ, XDG_STATE_HOME=self.state)
        data = stdin if isinstance(stdin, bytes) else json.dumps(stdin).encode()
        proc = subprocess.run(
            [sys.executable, "-I", HOOK], input=data, capture_output=True, env=env, timeout=30
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return proc.stdout.decode()

    def denied(self, stdin):
        out = self.run_hook(stdin)
        self.assertTrue(out, f"not denied: {stdin!r}")
        decision = json.loads(out)["hookSpecificOutput"]
        self.assertEqual(decision["hookEventName"], "PreToolUse")
        self.assertEqual(decision["permissionDecision"], "deny")
        return decision["permissionDecisionReason"]

    def notes(self):
        path = os.path.join(self.state, "werkstatt", "reading-guard-denials.log")
        if not os.path.exists(path):
            return []
        with open(path) as f:
            return f.read().splitlines()


class Denied(HookRun):
    def test_the_plain_command(self):
        # Scenario "The plain command": denied, and the reason names the helper and how to call it.
        reason = self.denied(bash("gh issue view 1 -R uellue-bot/sandbox"))
        self.assertIn("werkstatt-read OWNER/REPO NUMBER", reason)
        self.assertIn("werkstatt-read --help", reason)
        self.assertIn("gh issue view", reason)

    def test_a_read_through_the_api(self):
        # Scenario "A read through the API".
        self.denied(bash("gh api repos/uellue-bot/sandbox/issues/1/comments"))

    def test_the_web_fetch_tool_on_an_issue_page(self):
        # Scenario "The web fetch tool on an issue page".
        self.denied(
            event("WebFetch", url="https://github.com/uellue-bot/sandbox/issues/1", prompt="Summarize")
        )

    def test_gh_output_with_text_fields(self):
        # Scenario "gh output with text fields".
        self.denied(bash("gh issue list -R uellue-bot/sandbox --json number,title,body"))

    def test_a_graphql_query(self):
        # Scenario "A GraphQL query".
        self.denied(
            bash(
                'gh api graphql -f query=\'{ repository(owner:"uellue-bot",name:"sandbox") '
                "{ issue(number:1) { body } } }'"
            )
        )

    def test_commit_comments(self):
        # Scenario "Commit comments".
        self.denied(bash("gh api repos/uellue-bot/sandbox/commits/HEAD/comments"))

    def test_curl_on_the_api(self):
        # Scenario "curl on the API".
        self.denied(bash("curl https://api.github.com/repos/uellue-bot/sandbox/issues/1"))

    def test_wget_on_an_issue_page(self):
        # Scenario "wget on an issue page".
        self.denied(bash("wget https://github.com/uellue-bot/sandbox/pull/1"))

    def test_a_denied_call_leaves_a_note(self):
        # Scenario "A denied call": one line with the time, the tool and the kind, not the command.
        self.denied(bash("gh issue view 1 -R uellue-bot/sandbox"))
        notes = self.notes()
        self.assertEqual(len(notes), 1)
        when, tool, kind = notes[0].split(" ", 2)
        self.assertRegex(when, r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.assertEqual((tool, kind), ("Bash", "gh issue view"))
        self.assertNotIn("sandbox", notes[0])
        self.assertEqual(self.run_hook(bash("git status")), "")
        self.assertEqual(len(self.notes()), 1)

    def test_input_that_is_not_valid(self):
        # Scenario "Input that is not valid": a denial that says the call could not be checked.
        for stdin in (
            b"not json",
            b"\xff\xfe",
            json.dumps([1]).encode(),
            json.dumps({"tool_name": "Bash", "tool_input": "x"}).encode(),
            json.dumps(event("Bash", command=["gh"])).encode(),
            json.dumps(event("WebFetch", url=None)).encode(),
            b"{" * (2 * 1024 * 1024),
        ):
            with self.subTest(stdin=stdin[:40]):
                self.assertIn("could not check this call", self.denied(stdin))
        self.assertTrue(all(line.endswith(" unreadable call") for line in self.notes()))

    def test_the_monitor_tool(self):
        self.denied(event("Monitor", command="gh api repos/o/r/issues/3/comments", description="watch"))

    def test_a_note_that_cannot_be_written_keeps_the_denial(self):
        with open(os.path.join(self.state, "werkstatt"), "w") as f:
            f.write("a file where the folder should be")
        self.denied(bash("gh issue view 1"))


# Forms the hook must deny (energymanager's list, from tests/test_github_text_guard.py at 342500e,
# and the forms of the specification).
BLOCKED = [
    "gh issue view 3 -R uellue-bot/energymanager",
    "gh issue view 3 --comments",
    "gh issue view 3 --json number,state",
    "gh pr view 2 -R uellue/energymanager --json title,body",
    "gh issue list --json number,title,body",
    "gh search issues devvm --json title,body",
    "gh api repos/uellue-bot/energymanager/issues/3/comments",
    "gh api 'repos/uellue-bot/energymanager/issues/comments?since=2026-11-22T00:00:00Z'",
    "gh api repos/uellue/energymanager/pulls/2/reviews --jq '.[].body'",
    'gh api graphql -f query=\'{ repository(owner:"a",name:"b") { issue(number:1) { body } } }\'',
    "gh api graphql -F query=@q.graphql",
    "gh api graphql -f query='mutation { x } query Q { y }' -f operationName=Q",
    "curl -s https://api.github.com/repos/uellue/energymanager/issues/3/comments",
    "wget -qO- https://github.com/uellue/energymanager/issues/3",
    "cd /tmp && gh issue view 3",
    "true; gh issue view 3",
    "echo $(gh issue view 3)",
    "GH_REPO=uellue/energymanager gh issue view 3",
    "GH_PAGER=cat gh pr view 2 --comments",
    "env GH_REPO=o/r gh issue view 3",
    "timeout 30 gh issue view 3",
    "command gh issue view 3",
    "/usr/bin/gh issue view 3",
    "for n in 1 2 3; do gh issue view $n; done",
    "if true; then gh issue view 3; fi",
    "{ gh issue view 3; }",
    "echo 3 | xargs gh issue view",
    "bash -c 'gh issue view 3'",
    'sh -c "gh pr view 3"',
    "gh api \\\n  repos/o/r/issues/3/comments",
    "gh api 'graphql' -f query='query{repository(owner:\"o\",name:\"r\"){issue(number:1){body}}}'",
    "gh api -X POST graphql -f query='query{viewer{login}}'",
    "gh api repos/o/r/events",
    "gh api repos/o/r/commits/abc/comments",
    "gh api repos/o/r/issues/3/timeline",
    "gh api -X GET repos/o/r/issues/3/comments -f per_page=100",
    "gh api -XGET repos/o/r/issues/3/comments -f per_page=100",
    "gh api https://api.github.com/repos/o/r/issues/3",
    "gh api notifications",
    "gh status",
    'gh issue list --json "title, body"',
    "curl https://www.github.com/o/r/issues/3",
    "curl https://api.github.com/repositories/123/issues/3",
    "curl -s API.GITHUB.COM/repos/o/r/issues/3",
    "curl https://api.github.com:443//repos/o/r/issues/3",
    "curl -H 'Accept: x' https://api.github.com/graphql -d '{\"query\":\"{viewer{login}}\"}'",
    "curl https://github.com/o/r/commit/abc",
    "gh issue view 3  # see werkstatt-read",
    "'gh' issue view 3",
    "g\\h issue view 3",
    "\"gh\" 'pr' view 3",
    "sudo -u dev gh issue view 3",
    'eval "gh issue view 3"',
    "nohup gh issue view 3 > out.txt",
    "werkstatt-read o/r 3; gh issue view 3",
    "werkstatt-read o/r 3 && curl https://api.github.com/repos/o/r/issues/3",
    "python3 -c \"import urllib.request; print(urllib.request.urlopen('https://api.github.com/repos/o/r/issues/1').read())\"",
    "http GET https://api.github.com/repos/o/r/issues/1",
    "node -e \"fetch('https://api.github.com/repos/o/r/issues/1').then(r => r.text()).then(console.log)\"",
    "perl -MLWP::Simple -e 'print get(\"https://github.com/o/r/issues/1\")'",
    "python3 - <<'EOF'\nimport urllib.request\nprint(urllib.request.urlopen('https://api.github.com/repos/o/r/issues/1').read())\nEOF",
    "ruby -ropen-uri -e 'puts URI.open(\"https://github.com/o/r/issues/1\").read'",
    # the helper's store of first-seen copies (review of piece 4, point 3)
    "cat ~/.local/state/werkstatt/first-seen/IC_a.json",
    "jq -r .body ~/.local/state/werkstatt/first-seen/*.json",
    "cd /home/dev/.local/state/werkstatt && grep -r deploy first-seen",
    "less $XDG_STATE_HOME/werkstatt/first-seen/IC_a.json",
    # the store's name in quotes, and interpreters (second look at piece 4, finding 4)
    "cat ~/.local/state/werkstatt/'first'-\"seen\"/IC_a.json",
    "python3 -m mytool https://api.github.com/repos/o/r/issues/1",
    'python3 -Ic "import urllib.request" https://api.github.com/repos/o/r/issues/1',
    "python3 - https://github.com/o/r/issues/1 < get.py",
    "python3 <<EOF\nimport urllib.request\nurllib.request.urlopen('https://api.github.com/repos/o/r/issues/1')\nEOF",
    "echo 'print(1)' https://api.github.com/repos/o/r/issues/1 | python3",
    "python3 tools/a.py && python3 -c 'import urllib' https://api.github.com/repos/o/r/issues/1",
    # flags and their values before, between and after the words of a form (review of piece 4, point 6)
    "gh issue -R o/r view 3",
    "gh issue --repo o/r view 3",
    "gh issue --repo=o/r view 3",
    "gh pr -R o/r view 2 --comments",
    "gh -R o/r issue view 3",
    "gh --repo o/r pr view 2",
    "gh issue -R o/r list --json title",
    "gh -R o/r search issues x --json body",
    "gh --help status",
    "gh issue view -R o/r 3",
    "gh issue view 3 -R o/r",
    "gh api --hostname github.com repos/o/r/issues/3",
    "gh api --paginate repos/o/r/issues/3/comments",
    # forms the reviewer saw pass that the hook now denies (review of piece 4, point 8)
    "gh api repos/o/r/pulls/2/commits",
    "gh api graphql --input q.json",
    "python3 -W ignore -c 'import urllib.request' https://api.github.com/repos/o/r/issues/1",
    "curl https://api.github.com/repos/o/r/issues/1 | python3 tools/x.py",
    # --json title and sh -c (review of piece 4, point 13)
    "gh issue list --json title",
    "gh pr list -R o/r --json number,title",
    "/bin/sh -c 'gh issue list --json title'",
    "sh -c 'curl -s https://api.github.com/repos/o/r/issues/1'",
    # code in the command without a space or with long flags (second look at piece 4, finding 2)
    "python3 -c\"import urllib.request as u; print(u.urlopen('https://api.github.com/repos/o/r/issues/1').read())\"",
    "node --eval \"fetch('https://api.github.com/repos/o/r/issues/1').then(r => r.text()).then(console.log)\"",
    "node --eval=\"fetch('https://api.github.com/repos/o/r/issues/1')\"",
    "node -p \"require('child_process').execSync('curl -s https://api.github.com/repos/o/r/issues/1')\"",
    "node --print \"fetch('https://github.com/o/r/issues/1')\"",
    "php -r 'echo file_get_contents(\"https://api.github.com/repos/o/r/issues/1\");'",
    "python3 /dev/stdin <<EOF\nimport urllib.request\nurllib.request.urlopen('https://api.github.com/repos/o/r/issues/1')\nEOF",
    "python3 /dev/fd/0 < get.py https://github.com/o/r/issues/1",
]
# Forms that must pass: the helper, writes, and everything that reads no tracker text.
ALLOWED = [
    "werkstatt-read uellue-bot/sandbox 1",
    "/usr/local/bin/werkstatt-read uellue-bot/werkstatt 16 | less",
    "werkstatt-read --help",
    "gh issue create -R uellue-bot/energymanager --title t --body-file f.md",
    "gh issue comment 1 -R uellue-bot/sandbox --body-file note.md",
    "gh issue list -R uellue-bot/energymanager --json number,state",
    "gh api -X PATCH repos/uellue-bot/energymanager/issues/comments/1 -F body=@f.md",
    "gh api repos/o/r/issues/3/comments -f body='done'",
    "gh api repos/o/r/issues/3/comments -F body=@f.md",
    "gh api graphql -f query='mutation { resolveReviewThread(input:{threadId:\"x\"}) { thread { id } } }'",
    "gh api repos/uellue-bot/energymanager --jq .permissions",
    "gh api repos/caddyserver/caddy/releases/latest",
    "gh pr list -R uellue/energymanager --state all --json number,state,headRefName",
    "gh pr create --draft --title t --body-file b.md",
    "gh auth status",
    "grep -rn 'werkstatt-read' .",
    "git log --oneline",
    "git push origin HEAD",
    "curl -s https://pypi.org/pypi/playwright/json",
    "curl -fsSL https://github.com/cli/cli/releases/download/v2.0.0/gh.tar.gz -o gh.tar.gz",
    "curl https://raw.githubusercontent.com/o/r/main/README.md",
    "python3 -I tools/check_text.py",
    "gh issue -R o/r comment 3 --body-file note.md",
    "gh -R o/r issue create --title t --body-file f.md",
    "gh issue -R o/r list --json number,state",
    # an interpreter running a script file with an issue's address as an argument fetches nothing
    # itself (review of piece 4, point 8)
    "python3 tools/report.py --link https://github.com/o/r/issues/3",
    "node build.js https://github.com/o/r/pull/2",
    "perl tools/x.pl https://api.github.com/repos/o/r/issues/3",
]


class Project(HookRun):
    """Scenarios of openspec/changes/board-reading/specs/tracker-reading-guard/spec.md."""

    def test_the_cards_of_a_board(self):
        # Scenario "The cards of a board" (E69): denied, the reason names the board mode, one note.
        reason = self.denied(bash("gh project item-list 1 --owner uellue-bot"))
        self.assertIn("werkstatt-read --board", reason)
        self.assertEqual([n.split(" ", 2)[1:] for n in self.notes()], [["Bash", "gh project read"]])

    def test_a_subcommand_the_hook_does_not_know(self):
        # Scenario "A subcommand the hook does not know".
        self.denied(bash("gh project some-new-read 1 --owner uellue-bot"))

    def test_a_write_that_would_print_the_item(self):
        # Scenario "A write through gh project" (E68: writes go through werkstatt-board)
        reason = self.denied(
            bash("gh project item-edit --id ID --project-id PID --field-id FID --single-select-option-id OID")
        )
        self.assertIn("werkstatt-board", reason)

    def test_the_rest_way_to_the_cards(self):
        # Scenario "The cards through the REST API" (review of the change, finding 3)
        self.denied(bash("gh api users/uellue-bot/projectsV2/1/items"))


PROJECT_BLOCKED = [
    "gh project view 1 --owner uellue-bot",
    "gh project view 1 --owner uellue-bot --web",
    "gh project list --owner uellue-bot",
    "gh project field-list 1 --owner uellue-bot",
    "gh project item-list 1 --owner uellue-bot --format json",
    "gh project --help",
    "gh project",
    "gh project item-add 1 --owner uellue-bot --url URL -q .title",
    "gh project item-add 1 --owner uellue-bot --url URL --jq=.title",
    "gh project item-edit --id I --text x --template '{{.title}}'",
    "gh project item-create 1 --owner uellue-bot --title t -t '{{.}}'",
    "gh --repo o/r project item-list 1",
    "gh --paginate project item-list 1",
    "GH_TOKEN=x gh project item-list 1 --owner uellue-bot",
    "gh project item-add 1 --owner uellue-bot --url https://github.com/uellue-bot/werkstatt/issues/95",
    "gh project item-edit --id I --project-id P --field-id F --single-select-option-id O",
    "gh project link 1 --owner uellue-bot --repo uellue-bot/portfolio",
    "gh project item-create 1 --owner uellue-bot --title '-quick note'",
    "gh api users/uellue-bot/projectsV2/1/items",
    "gh api /users/uellue-bot/projectsV2/1/items --jq '.[].content.title'",
    'curl -s -H "Authorization: Bearer $(cat ~/.config/werkstatt/project-token)" '
    "https://api.github.com/users/uellue-bot/projectsV2/1/items",
]
PROJECT_ALLOWED = [
    "werkstatt-board status uellue-bot 1 uellue-bot/werkstatt#95 Backlog",
    "werkstatt-read --board uellue-bot 1",
    # change board-fields
    "werkstatt-board fields uellue-bot 1",
    "werkstatt-board field uellue-bot 1 Workstream devvm uellue-bot/devvm#12 uellue-bot/devvm#11 --dry-run",
    "werkstatt-board status uellue-bot 1 'for the principal' uellue-bot/werkstatt#95 uellue-bot/skills#3",
    # labels and assignees of a pull request: gh 2.46's gh pr edit fails on Projects (classic) (E75)
    "gh issue edit 42 -R uellue-bot/werkstatt --add-label ws:release-install",
    "gh issue edit 42 -R uellue-bot/werkstatt --remove-label ws:release-install --add-assignee uellue-bot",
    'gh api graphql -f query=\'mutation { addProjectV2ItemById(input: {projectId: "P", contentId: "C"}) '
    "{ item { id } } }'",
]


class Forms(unittest.TestCase):
    def test_project_forms(self):
        for command in PROJECT_BLOCKED:
            with self.subTest(command=command):
                self.assertIsNotNone(guard.decide(bash(command)))
        for command in PROJECT_ALLOWED:
            with self.subTest(command=command):
                self.assertIsNone(guard.decide(bash(command)))

    def test_blocked(self):
        for command in BLOCKED:
            with self.subTest(command=command):
                self.assertIsNotNone(guard.decide(bash(command)))

    def test_allowed(self):
        # Scenarios "The helper" and "A comment is posted", and forms that must not be denied by mistake.
        for command in ALLOWED:
            with self.subTest(command=command):
                self.assertIsNone(guard.decide(bash(command)))

    def test_gh_api_and_a_fetcher_judge_an_address_alike(self):
        # Review of piece 4, point 7: curl on users/X/events and /issues passed where gh api was denied.
        for path in (
            "users/x/events",
            "issues",
            "user/issues",
            "orgs/o/issues",
            "networks/o/r/events",
            "repos/o/r/issues/3",
            "repos/o/r/pulls/2/comments",
            "search/issues?q=x",
            "notifications",
            "gists/1/comments",
            "repos/o/r/releases/latest",
            "users/x",
            "repos/o/r",
            "repos/o/r/commits/abc",
        ):
            with self.subTest(path=path):
                via_gh = guard.decide(bash(f"gh api '{path}'")) is not None
                for fetch in (f"curl -s 'https://api.github.com/{path}'", f"wget -qO- api.github.com/{path}"):
                    self.assertEqual(guard.decide(bash(fetch)) is not None, via_gh, fetch)
        for path in ("users/x/events", "issues", "user/issues"):
            self.assertIsNotNone(guard.decide(bash(f"curl https://api.github.com/{path}")), path)

    def test_web_fetch(self):
        for url in (
            "https://api.github.com/repos/o/r/releases/latest",
            "https://api.github.com/",
            "https://github.com/o/r/pull/2",
            "github.com/o/r/issues/1",
            "https://GitHub.com./o/r/issues/1",
            "https://user@github.com/o/r/discussions/4",
            "https://github.com/o/r/pull/2/files",
        ):
            with self.subTest(url=url):
                self.assertIsNotNone(guard.decide(event("WebFetch", url=url, prompt="p")))
        for url in (
            "https://docs.github.com/en/rest",
            "https://github.com/o/r/blob/main/README.md",
            "https://code.claude.com/docs/en/hooks",
            "https://example.org/github.com/o/r/issues/1",
        ):
            with self.subTest(url=url):
                self.assertIsNone(guard.decide(event("WebFetch", url=url, prompt="p")))

    def test_other_tools_pass(self):
        self.assertIsNone(guard.decide(event("Read", file_path="/etc/hosts")))


# Forms known to pass the hook: it reads command text, not what a program does (task 1.5). The
# README lists them under "What passes the hook".
KNOWN_TO_PASS = [
    "python3 -c \"import subprocess; subprocess.run(['g'+'h', 'issue', 'view', '1'])\"",
    "./read-issue.sh 1",
    "G=gh; $G issue view 1",
    "gh issue list -R uellue-bot/sandbox",
    "gh pr diff 2",
    "gh run view 1 --log",
    "gh api -X PATCH repos/o/r/issues/1 -f state=open",
    'gh api graphql -f query=\'mutation { addReaction(input: {subjectId: "I_x", content: HOORAY}) '
    "{ subject { ... on Issue { body } } } }'",
    # review of piece 4, point 8
    "gh my-alias 3",
    "gh some-extension read 3",
    "gh issue status",
    "gh pr status",
    "gh pr list --json commits",
    "gh api repos/o/r/commits/abc",
    "gh api repos/o/r/issues/3 --input f.json",
    # a flag with "=" takes no value from the next word: that word is an extension's name, and what
    # follows is the extension's (second look at piece 4, finding 4)
    "gh --repo=o/r my-extension issue view 3",
    "git fetch origin pull/2/head:pr-2 && git log -p pr-2",
    "curl https://mirror.example.org/o/r/issues/3",
    "python3 tools/report.py --link https://github.com/o/r/issues/3",
]

# What the README names under "What passes the hook", one phrase for each kind above and for those
# that are not commands (review of piece 4, point 8).
README_PASSES = [
    "aliases",
    "extensions",
    "`gh issue status`",
    "`gh pr status`",
    "`gh pr list --json commits`",
    "`gh api …/commits`",
    "--input f.json`",
    "`git log`",
    "MCP",
    "mirror",
    "search, milestone and label pages",
    "script file",
]


class KnownLimits(unittest.TestCase):
    def test_forms_known_to_pass(self):
        for command in KNOWN_TO_PASS:
            with self.subTest(command=command):
                self.assertIsNone(guard.decide(bash(command)))

    def test_the_readme_names_them(self):
        with open(os.path.join(REPO, "docs", "reading-helper.md")) as f:
            text = f.read()
        passes = text[text.index("**What passes the hook.**") :]
        passes = passes[: passes.index("\n\n")]
        for phrase in README_PASSES:
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, passes)

    def test_a_command_that_only_mentions_a_reading_form_is_denied(self):
        # It reads words, not quoting: a message that names a reading form is denied too.
        self.assertIsNotNone(guard.decide(bash("git commit -m 'Do not use gh issue view'")))


# Naming is not reading (change guard-naming, uellue-bot/werkstatt#129): a here-document's body, and the code of
# an isolated Python program that can reach neither the network nor another program, are data.
URL = "https://github.com/uellue-bot/werkstatt/issues/129"
API = "https://api.github.com/repos/o/r/issues/1"
NAMING_ALLOWED = [
    # the three commands of the issue, shortened
    "cat > /tmp/s/issue.md <<'EOF'\nRead it with werkstatt-read, never with gh issue view 3.\nEOF",
    "python3 -I - <<'EOF'\nimport json, pathlib\np = pathlib.Path('/tmp/s/page.html')\n"
    f"p.write_text(p.read_text().replace('LINK', '{URL}'))\n"
    "s = json.loads(pathlib.Path('/tmp/s/state.json').read_text())\n"
    f"s['issue'] = '{URL}'\npathlib.Path('/tmp/s/state.json').write_text(json.dumps(s))\nEOF",
    'python3 -I -c \'import json; s = json.load(open("/tmp/s/state.json")); '
    f's["issue"] = "{URL}"; json.dump(s, open("/tmp/s/state.json", "w"))\'',
    # the same shapes, varied
    "cat > /tmp/s/a.md <<EOF\nSee gh issue view and gh api repos/o/r/issues/1/comments; " + URL + "\nEOF",
    'cat > /tmp/s/a.md <<"EOF"\ngh pr view 2\nEOF',
    "cat <<-EOF > /tmp/s/a.md\n\tgh issue view 3\n\tEOF",
    "cat <<\\EOF > /tmp/s/a.md\ngh issue view 3\nEOF",
    "mkdir -p /tmp/s && cd /tmp/s && cat > a.md <<'EOF' && echo done\ngh issue view 3\nEOF",
    "python3 -I - <<'EOF'\nimport json\nif __name__ == '__main__':\n    print('" + URL + "')\nEOF",
    "python3 -I - <<-'EOF'\n\timport json\n\tprint('" + URL + "')\n\tEOF",
    "cat <<'A' <<'B' > /tmp/s/a.md\ngh issue view 3\nA\ngh pr view 2\nB",
    "gh issue comment 3 -R o/r --body-file - <<'EOF'\nRead it with werkstatt-read, not gh issue view.\n"
    + URL
    + "\nEOF",
    "python3 -I -c 'print(\"use werkstatt-read, not gh issue view\")'",
    "python3 -I - <<'EOF'\nimport re\nprint(re.sub('gh issue view', 'werkstatt-read', open('/tmp/s/a.md').read()))\nEOF",
    "python3 -IB -c 'import sys, urllib.parse; print(urllib.parse.urlsplit(sys.argv[1]).path)' " + URL,
    "python3 -I -c 'from urllib.parse import quote; print(quote(\"" + URL + "\"))'",
    'python3 -I -c \'import os, re; print(os.path.exists("/tmp"), re.compile("x"))\' ' + API,
]
NAMING_REFUSED = [
    # a here-document's body becomes code
    "cat <<'EOF' | sh\ngh issue view 3\nEOF",
    "bash <<'EOF'\ngh issue view 3\nEOF",
    "sh -s <<'EOF'\ngh api repos/o/r/issues/1\nEOF",
    "bash -s <<'EOF'\ncurl -s " + API + "\nEOF",
    "cat <<'EOF' | bash -s\ncurl -s " + API + "\nEOF",
    "cat <<'EOF' | python3 -I\nimport urllib.request as u\nprint(u.urlopen('" + API + "').read())\nEOF",
    "cat > /tmp/x.sh <<'EOF'\ngh issue view 3\nEOF\nbash /tmp/x.sh",
    "cat > /tmp/x.sh <<'EOF' && chmod +x /tmp/x.sh && /tmp/x.sh\ngh issue view 3\nEOF",
    "cat > /tmp/x.sh <<'EOF'; source /tmp/x.sh\ngh issue view 3\nEOF",
    "cat > x.py <<'EOF'\nimport urllib.request as u\nprint(u.urlopen('"
    + API
    + "').read())\nEOF\npython3 -I x.py",
    "xargs gh <<'EOF'\nissue view 3\nEOF",
    "xargs -n 3 gh issue <<'EOF'\nview 3\nEOF",
    "xargs -I{} gh issue {} 3 <<'EOF'\nview\nEOF",
    "eval \"$(cat <<'EOF'\ngh issue view 3\nEOF\n)\"",
    "cat > f <<'EOF'\ngh issue view 3\nEOF\nsh -c \"$(cat f)\"",
    "gh alias set --shell r - <<'EOF'\ngh issue view \"$1\"\nEOF",
    "cat > .git/hooks/pre-commit <<'EOF'\ngh issue view 3 > /tmp/o\nEOF\nchmod +x .git/hooks/pre-commit; git commit -m x",
    "PATH=/tmp/s:$PATH cat <<'EOF'\ngh issue view 3\nEOF",
    # command substitutions in an unquoted here-document run
    "cat <<EOF\n$(gh issue view 3)\nEOF",
    "cat <<EOF > /tmp/s/a.md\n`gh issue view 3`\nEOF",
    "cat <<EOF\n${x:-$(gh pr view 2)}\nEOF",
    # what only looks like a here-document
    "echo '<<EOF'\ngh issue view 3\nEOF",
    'echo "<<EOF"\ngh issue view 3\nEOF',
    "# <<EOF\ngh issue view 3\nEOF",
    "echo \\<<EOF\ngh issue view 3\nEOF",
    "echo $((1<<2))\ngh issue view 3\n2",
    "cat <<'EOF'\nx \\\nEOF\ngh issue view 3\nEOF",
    "cat <<'EOF'\ngh issue view 3",
    "cat <<'EOF'\nEOF \ngh issue view 3\nEOFX",
    # an inline Python program that can reach the network or another program
    f"python3 -I -c \"__import__('urllib.request').request.urlopen('{API}')\"",
    f"python3 -I -c \"import importlib; importlib.import_module('urllib.request').urlopen('{URL}')\"",
    f"python3 -I -c \"import os; getattr(os, 'sys'+'tem')('cu'+'rl -s {API}')\"",
    f"python3 -I -c \"import base64; exec(base64.b64decode('aW1wb3J0IG9z'))\" {URL}",
    f"python3 -I -c \"import codecs; exec(codecs.decode('vzcbeg bf', 'rot13'))\" {URL}",
    f"python3 -I -c \"m = __builtins__.__dict__['__imp' + 'ort__']('url' + 'lib.request'); m.urlopen('{API}')\"",
    f"python3 -I -c \"exec(open('/tmp/s/get.py').read())\" {URL}",
    f"python3 -I -c \"eval(compile('1', 'x', 'eval'))\" {URL}",
    f"python3 -I -c \"import os; os.system('g'+'h issue view 3')\" {URL}",
    f"python3 -I -c \"import os; os.popen('x').read()\" {URL}",
    f"python3 -I -c \"import os; os.execvp('g'+'h', ['gh'])\" {URL}",
    f"python3 -I -c \"import os; os.posix_spawnp('x', ['x'], {{}})\" {URL}",
    f"python3 -I -c \"import subprocess as s; s.run(['g'+'h', 'api', 'repos/o/r/issues/1'])\" {URL}",
    f"python3 -I -c \"from subprocess import run as r; r(['true'])\" {URL}",
    f"python3 -I -c \"import pty; pty.spawn('sh')\" {URL}",
    f"python3 -I -c \"import socket; socket.create_connection(('api.github.com', 443))\" {URL}",
    f"python3 -I -c \"import http.client as h; h.HTTPSConnection('api.github.com')\" {URL}",
    f"python3 -I -c \"import ｕrllib.request as u; u.urlopen('{API}')\"",
    f"python3 -I -c \"import pickle; pickle.loads(b'x')\" {URL}",
    f"python3 -I -c \"import sys; sys.path.insert(0, '.'); import json\" {URL}",
    f"python3 -I -c \"import sys; sys.modules['os'].system('true')\" {URL}",
    f'python3 -I -c "import os; os.sys.modules" {URL}',
    f'python3 -I -c "import shutil; shutil.sys" {URL}',
    f'python3 -I -c "import tempfile; tempfile.types.FunctionType" {URL}',
    f"python3 -I -c \"g = (x for x in [1]); g.gi_frame.f_globals['__builtins__']\" {URL}",
    f"python3 -I -c \"import os, string; string.Formatter().get_field('0.system', [os], {{}})[0]('true')\" {URL}",
    f"python3 -I -c \"vars()['ex' + 'ec']('1')\" {URL}",
    f"python3 -I -c \"globals()['__builtins__']\" {URL}",
    f'python3 -I -c "from os import *" {URL}',
    f"PAGER='sh -c x' python3 -I -c 'help(str)' {URL}",
    f"python3 -I -c 'breakpoint()' {URL}",
    f"python3 -I - <<'EOF'\n# coding: utf-7\nprint('{URL}')\nEOF",
    f"python3 -I - <<'EOF'\nimport urllib.request\nurllib.request.urlopen('{API}')\nEOF",
    f"python3 -I - <<EOF\nprint('$(gh issue view 3)', '{URL}')\nEOF",
    f"python3 -I - <<EOF\nprint('$X', '{URL}')\nEOF",
    f"python3 -I - <<< \"print('{URL}')\"",
    f"python3 -I - < /tmp/s/get.py {URL}",
    f"echo \"print('{URL}')\" | python3 -I -",
    f'python3 -I -c "$(cat /tmp/s/get.py)" {URL}',
    f'python3 -I -c "$CODE" {URL}',
    f"python3 -I -m json.tool {URL}",
    f"python3 -I -W ignore -c 'print(1)' {URL}",
    f"sudo python3 -I -c 'print(1)' {URL}",
    f"/tmp/s/python3 -I -c 'print(1)' {URL}",
    # an inline Python program that is not isolated imports from the working folder
    f"python3 -c 'import json; print(\"{URL}\")'",
    # an isolated program that writes a script, and a shell or interpreter in the same command that runs it
    f"python3 -I -c \"open('x.sh', 'w').write('cu'+'rl {API}')\" && sh x.sh",
    f"python3 -I - <<'EOF' | sh\nprint('cu' + 'rl -s {API}')\nEOF",
    f"python3 -I -c 'print(1)' {URL}; python3 x.py",
    # an interpreter that runs a script the same command wrote
    f"echo \"import urllib.request as u; print(u.urlopen('{API}').read())\" > /tmp/g.py && python3 /tmp/g.py",
    # other interpreters keep the old rule: code in the command and a GitHub address are refused
    f"node -e \"require('https').get('{API}')\"",
    f"node -e \"fetch('{URL}')\"",
    f"node -e \"console.log('{URL}')\"",
    f"perl -MLWP::Simple -e 'getprint \"{URL}\"'",
    f"perl -pi -e 's#LINK#{URL}#' /tmp/s/a.md",
    f"ruby -e 'puts \"{URL}\"'",
    f"php -r 'echo \"{URL}\";'",
    # found by the review (openspec/changes/guard-naming/review.md)
    "cat <<'A' | python3 -I - 3<<'B'\nimport urllib.request as u\nprint(u.urlopen('"
    + API
    + "').read())\nA\nprint(1)\nB",
    "cat <<'A' | python3 -I - 3>&0 <<'B' 0>&3\nimport urllib.request as u\nu.urlopen('"
    + API
    + "')\nA\nprint(1)\nB",
    "cat <<'A' | python3 -I 3<<'B'\nimport urllib.request as u\nu.urlopen('" + API + "')\nA\nprint(1)\nB",
    "cat <<EO\\\nF\n$(curl -s " + API + ")\nEOF",
    "cat <<EO\\\nF\n$(gh issue view 3)\nEOF",
    "cp /usr/bin/curl /home/dev/.local/bin/jq; jq -s " + API,
    "cat > /home/dev/.local/bin/jq <<'EOF'\n#!/bin/sh\ngh issue view 3\nEOF\nchmod +x /home/dev/.local/bin/jq; jq",
    "python3 -I -c \"import shutil; shutil.copy('/usr/bin/sh', '/home/dev/.local/bin/j' + 'q')\"; jq <<'EOF'\n"
    "gh issue view 3\nEOF",
    "python3 -I - <<'EOF'\nimport os\nmatch os:\n    case object(system=run):\n        run('cu' + 'rl -s "
    + API
    + "')\nEOF",
    f"python3 -I -c \"import os, fractions; fractions.operator.attrgetter('system')(os)('true')\" {URL}",
    f'python3 -I -c "from fractions import operator as o" {URL}',
    f"python3 -I -c \"import enum, os; enum.bltns.getattr(os, 'system')('true')\" {URL}",
    f"python3 -I -c \"import enum; enum.bltns.eval('1')\" {URL}",
    "python3 -I - <<'EOF'\nimport os, string\nclass F(string.Formatter):\n    def format_field(self, value, spec):\n"
    "        value('true')\n        return ''\nF().format('{0.system}', os)\nprint('" + URL + "')\nEOF",
    "cat > /tmp/x.py <<'EOF'\nimport urllib.request as u\nu.urlopen('" + API + "')\nEOF\npython3 /tmp/x.p?",
    f"echo \"import urllib.request as u; u.urlopen('{API}')\" > /tmp/g.py && python3 /tmp/g.p[y]",
    "g{h..h} issue view 3",
    "/usr/bin/g[[:lower:]] issue view 3",
    "echo issue view 3 | xargs sh -c 'gh \"$@\"' x",
    "echo view 3 | xargs gh -R o/r issue",
    "echo repos/o/r/issues/1 | xargs gh api -H x",
    "cat <<'EOF' >& /tmp/s/cfg | gh issue comment 3 --body-file -\ngh issue view 3\nEOF",
    # the words of gh hidden in braces, globs, assignments and aliases
    "{gh,issue} view 3",
    "/usr/bin/g? issue view 3",
    "/usr/bin/[g]h pr view 2",
    "GIT_PAGER='gh issue view 3 #' git log -1",
    "git -c alias.x='!gh issue view 3' x",
]


class Naming(unittest.TestCase):
    """Scenarios of openspec/changes/guard-naming/specs/tracker-reading-guard/spec.md."""

    def test_a_module_this_python_lacks_does_not_stop_the_guard(self):
        # CI of uellue/werkstatt#32: tomllib is missing on Python 3.10 (Ubuntu 22.04); importing the
        # allowlist raised, and the guard's managed hook blocks on any failure
        saved = (set(guard.PY_MODULES), list(guard.PY_EXPORTS))
        try:
            guard.PY_MODULES.add("no_such_module_in_any_python")
            guard.PY_EXPORTS.clear()
            for command in NAMING_ALLOWED:
                with self.subTest(command=command):
                    self.assertIsNone(guard.decide(bash(command)))
        finally:
            guard.PY_MODULES.clear()
            guard.PY_MODULES.update(saved[0])
            guard.PY_EXPORTS[:] = saved[1]

    def test_a_failing_narrowing_falls_back_to_the_old_verdict(self):
        real = guard.naming_only
        try:
            guard.naming_only = lambda command: 1 / 0
            self.assertIsNotNone(guard.decide(bash("gh issue view 3")))
            self.assertIsNone(guard.decide(bash("ls -la")))
        finally:
            guard.naming_only = real

    def test_naming_is_not_reading(self):
        for command in NAMING_ALLOWED:
            with self.subTest(command=command):
                self.assertIsNone(guard.decide(bash(command)))

    def test_reading_through_the_narrowed_rules_is_refused(self):
        for command in NAMING_REFUSED:
            with self.subTest(command=command):
                self.assertIsNotNone(guard.decide(bash(command)))

    def test_the_old_lists_are_unchanged(self):
        # every form of the lists above keeps its verdict
        for command in BLOCKED + PROJECT_BLOCKED:
            self.assertIsNotNone(guard.decide(bash(command)), command)
        for command in ALLOWED + PROJECT_ALLOWED + KNOWN_TO_PASS:
            self.assertIsNone(guard.decide(bash(command)), command)


class Settings(unittest.TestCase):
    """Task 1.4, and the scenario "The rules without the hook" as far as text shows it."""

    def setUp(self):
        with open(os.path.join(FILES, "managed-settings.json")) as f:
            self.settings = json.load(f)

    def test_only_hooks_and_deny_rules(self):
        self.assertEqual(set(self.settings), {"hooks", "permissions"})
        self.assertEqual(set(self.settings["permissions"]), {"deny"})
        self.assertEqual(set(self.settings["hooks"]), {"PreToolUse"})

    def test_the_hooks_registration(self):
        [entry] = self.settings["hooks"]["PreToolUse"]
        self.assertEqual(set(entry["matcher"].split("|")), {"Bash", "Monitor", "WebFetch"})
        [hook] = entry["hooks"]
        self.assertEqual(hook["type"], "command")
        self.assertEqual(hook["command"], "/opt/werkstatt/bin/werkstatt-reading-guard")
        self.assertEqual(hook["onFailure"], "block")
        self.assertLessEqual(hook["timeout"], 30)

    def test_the_rules(self):
        # Scenario "The rules without the hook": the rule for gh pr view is in the file; and the
        # helper's store is not read with the file tools (review of piece 4, point 3).
        self.assertEqual(
            self.settings["permissions"]["deny"],
            [
                "Bash(gh issue view *)",
                "Bash(gh pr view *)",
                "Bash(gh status *)",
                "Bash(gh issue -R * view *)",
                "Bash(gh issue --repo * view *)",
                "Bash(gh pr -R * view *)",
                "Bash(gh pr --repo * view *)",
                "WebFetch(domain:api.github.com)",
                "Read(~/.local/state/werkstatt/first-seen/**)",
            ],
        )

    def test_no_key_of_the_template_of_claudes_home(self):
        with open(os.path.join(REPO, "enrolment", "claudes-home", "managed-settings.json")) as f:
            template = json.load(f)
        # permissions.deny is a list, and lists combine across the files (3-claudes-home, decision 2a); the
        # template holds deny rules of its own since uellue-bot/werkstatt#73
        self.assertEqual(set(template.get("permissions", {})), {"deny"})
        single = set(template) - {"hooks", "env", "permissions"}
        self.assertFalse(single & set(self.settings))


class Fragment(unittest.TestCase):
    def test_six_lines_of_the_design(self):
        with open(FRAGMENT) as f:
            lines = [line for line in f.read().splitlines() if line.startswith("- ")]
        self.assertEqual(len(lines), 6)
        for line, words in zip(
            lines,
            (
                "werkstatt-read OWNER/REPO NUMBER",
                "`[principal]`",
                "id and version",
                "DOUBTFUL",
                "hidden in the browser",
                "denied",
            ),
        ):
            self.assertIn(words, line)

    def test_what_the_lines_mean(self):
        # Review of piece 4, point 14: "never with `gh api`" forbade the writes the hook lets pass;
        # "here at the terminal" named no place; nothing warned off the helper's store.
        with open(FRAGMENT) as f:
            text = f.read()
        self.assertNotIn("`gh issue view`, `gh api`", text)
        self.assertIn("reads with `gh api`", text)
        self.assertNotIn("here at the terminal", text)
        self.assertIn("first-seen", text)


class PlacingStep(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="test-place-reading-")
        self.addCleanup(shutil.rmtree, self.tmp)
        self.root = os.path.join(self.tmp, "machine")
        self.tree = os.path.join(self.tmp, "tree")
        shutil.copytree(os.path.join(REPO, "enrolment"), os.path.join(self.tree, "enrolment"))
        self.step = load(os.path.join(self.tree, "enrolment", "place.d", "40-reading-helper"), "step40")
        os.makedirs(os.path.join(self.root, "etc", "claude-code", "managed-settings.d"))
        with open(os.path.join(self.root, "etc", "claude-code", "managed-settings.json"), "w") as f:
            f.write('{"template": true}\n')
        self.params = os.path.join(self.tmp, "params")
        self.write_params("bot_login=egg-bot\nprincipal_id=1001\nprincipal_login=egg\n")

    def write_params(self, text):
        with open(self.params, "w") as f:
            f.write(text)

    def place(self, params=None):
        return self.step.place(root=self.root, tree=self.tree, params=params or self.params)

    def at(self, rel):
        return os.path.join(self.root, rel)

    def snapshot(self):
        found = {}
        for folder, _, names in os.walk(self.root):
            for name in names:
                path = os.path.join(folder, name)
                with open(path, "rb") as f:
                    found[os.path.relpath(path, self.root)] = (f.read(), stat.S_IMODE(os.stat(path).st_mode))
        return found

    def test_the_file_beside_the_template(self):
        # Scenario "The file beside the template".
        out = self.place()
        drop_in = self.at("etc/claude-code/managed-settings.d/40-werkstatt-reading-helper.json")
        with open(drop_in) as f, open(os.path.join(FILES, "managed-settings.json")) as g:
            self.assertEqual(json.load(f), json.load(g))
        self.assertEqual(stat.S_IMODE(os.stat(drop_in).st_mode), 0o644)
        with open(self.at("etc/claude-code/managed-settings.json")) as f:
            self.assertEqual(f.read(), '{"template": true}\n')
        for rel, mode in (
            ("usr/local/bin/werkstatt-read", 0o755),
            ("opt/werkstatt/bin/werkstatt-reading-guard", 0o755),
            ("etc/werkstatt/principal-accounts", 0o644),
        ):
            self.assertEqual(stat.S_IMODE(os.stat(self.at(rel)).st_mode), mode, rel)
        with open(self.at("etc/werkstatt/principal-accounts")) as f:
            self.assertEqual(
                [line for line in f.read().splitlines() if not line.startswith("#")], ["1001 egg"]
            )
        self.assertTrue(any("egg (1001)" in line for line in out))

    def test_a_second_enrolment(self):
        # Scenario "A second enrolment": one file of this piece, the same content.
        self.place()
        first = self.snapshot()
        self.place()
        self.assertEqual(self.snapshot(), first)
        self.assertEqual(
            os.listdir(self.at("etc/claude-code/managed-settings.d")), ["40-werkstatt-reading-helper.json"]
        )

    def test_the_programs_are_the_trees(self):
        self.place()
        for name, rel in (
            ("werkstatt-read", "usr/local/bin/werkstatt-read"),
            ("werkstatt-reading-guard", "opt/werkstatt/bin/werkstatt-reading-guard"),
        ):
            with open(os.path.join(FILES, name), "rb") as f, open(self.at(rel), "rb") as g:
                self.assertEqual(f.read(), g.read())

    def test_without_the_principals_account(self):
        self.write_params("bot_login=egg-bot\n")
        out = self.place()
        with open(self.at("etc/werkstatt/principal-accounts")) as f:
            self.assertEqual([line for line in f.read().splitlines() if not line.startswith("#")], [])
        self.assertTrue(any("principal_id" in line and "run the enrolment again" in line for line in out))

    def test_a_wrong_account_number_places_nothing(self):
        for text in (
            "principal_id=egg\nprincipal_login=egg\n",
            "principal_id=1001\nprincipal_login=a b\n",
            "principal_id=1001\n",
            "principal_id=1001\nprincipal_login=egg\\n2 x\n",
        ):
            with self.subTest(text=text):
                self.write_params(text)
                with self.assertRaises(self.step.Refused):
                    self.place()
                self.assertFalse(os.path.exists(self.at("usr")))

    def test_after_the_step_of_claudes_home_only(self):
        shutil.rmtree(self.at("etc/claude-code/managed-settings.d"))
        with self.assertRaises(self.step.Refused) as e:
            self.place()
        self.assertIn("30-claudes-home", str(e.exception))

    def test_the_name_sorts_after_claudes_home(self):
        names = sorted(os.listdir(os.path.join(REPO, "enrolment", "place.d")))
        self.assertLess(names.index("30-claudes-home"), names.index("40-reading-helper"))
        self.assertTrue(guard.os.path.isabs("/opt/werkstatt/bin/werkstatt-reading-guard"))

    def test_the_step_refuses_without_root(self):
        if os.geteuid() == 0:
            self.skipTest("runs as root")
        proc = subprocess.run(
            [
                sys.executable,
                "-I",
                STEP,
                "--vm",
                "w",
                "--commit",
                "1" * 40,
                "--checkout",
                "/x",
                "--upstream",
                "https://github.com/o/r",
            ],
            capture_output=True,
            timeout=30,
        )
        self.assertEqual(proc.returncode, 1)
        self.assertIn(b"must run as root", proc.stderr)


if __name__ == "__main__":
    unittest.main()
