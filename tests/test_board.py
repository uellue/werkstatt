"""Tests of werkstatt-board (change board-reading, capability board): GitHub's answers are built here
and played back by operation; no test reaches a network."""
import copy
import importlib.machinery
import importlib.util
import os
import re
import shutil
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOARD = os.path.join(REPO, "enrolment", "reading-helper", "werkstatt-board")


def load(path, name):
    loader = importlib.machinery.SourceFileLoader(name, path)
    spec = importlib.util.spec_from_loader(name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


board = load(BOARD, "werkstatt_board")
TOKEN = "ghp_PROJECTONLY0123456789abcdef"
OPTIONS = [{"id": "o1", "name": "Backlog"}, {"id": "o2", "name": "for the principal"},
           {"id": "o3", "name": "agent working"}]


class GitHub:
    """A board of one user with a Status field, and the issues it knows."""

    def __init__(self, options=OPTIONS, issues=("uellue-bot/werkstatt#95",), errors=()):
        self.options, self.issues, self.errors = copy.deepcopy(options), set(issues), set(errors)
        self.items, self.calls = {}, []

    def __call__(self, query, variables):
        op = re.match(r"(query|mutation) (\w+)", query).group(2)
        self.calls.append((op, dict(variables)))
        if op in self.errors:
            return {"errors": [{"message": f"{op} refused"}]}
        if op == "Board":
            if variables["owner"] != "uellue-bot" or variables["number"] != 1:
                return {"data": {"user": {"projectV2": None}}}
            return {"data": {"user": {"projectV2": {"id": "PVT_1", "field": {
                "id": "F_status", "options": copy.deepcopy(self.options)}}}}}
        if op == "Content":
            key = f"{variables['owner']}/{variables['name']}#{variables['number']}"
            node = {"id": "C_" + key} if key in self.issues else None
            return {"data": {"repository": {"issueOrPullRequest": node}}}
        if op == "Add":
            item = self.items.setdefault(variables["content"], {"id": f"PVTI_{len(self.items) + 1}"})
            return {"data": {"addProjectV2ItemById": {"item": {"id": item["id"]}}}}
        if op == "SetStatus":
            for item in self.items.values():
                if item["id"] == variables["item"]:
                    item["status"] = variables["option"]
            return {"data": {"updateProjectV2ItemFieldValue": {"projectV2Item": {"id": variables["item"]}}}}
        raise AssertionError(op)


class Base(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="test-board-")
        self.addCleanup(shutil.rmtree, self.tmp)
        self.token = os.path.join(self.tmp, "project-token")
        with open(self.token, "w") as f:
            f.write(TOKEN + "\n")

    def run_board(self, argv, github):
        return board.run(list(argv), graphql=github, token_path=self.token)


class Writes(Base):

    def test_a_card_is_added(self):
        gh = GitHub()
        status, out, err = self.run_board(["add", "uellue-bot", "1", "uellue-bot/werkstatt#95"], gh)
        self.assertEqual(status, 0, err)
        self.assertIn("C_uellue-bot/werkstatt#95", gh.items)
        self.assertIn("uellue-bot/werkstatt#95", out)

    def test_a_workstream_handed_to_the_principal(self):
        # Scenario "A workstream handed to the principal" (E68)
        gh = GitHub()
        status, out, err = self.run_board(["status", "uellue-bot", "1", "uellue-bot/werkstatt#95",
                                           "for the principal"], gh)
        self.assertEqual(status, 0, err)
        self.assertEqual(gh.items["C_uellue-bot/werkstatt#95"]["status"], "o2")
        self.assertIn("for the principal", out)

    def test_a_column_matches_without_regard_to_case(self):
        gh = GitHub()
        status, _, err = self.run_board(["status", "uellue-bot", "1", "uellue-bot/werkstatt#95", "Agent Working"], gh)
        self.assertEqual(status, 0, err)
        self.assertEqual(gh.items["C_uellue-bot/werkstatt#95"]["status"], "o3")

    def test_a_column_the_board_does_not_have(self):
        # Scenario "A column the board does not have"
        gh = GitHub()
        status, out, err = self.run_board(["status", "uellue-bot", "1", "uellue-bot/werkstatt#95", "Doing"], gh)
        self.assertEqual(status, 1)
        self.assertEqual(gh.items, {})
        self.assertIn("Backlog, for the principal, agent working", err)

    def test_an_option_name_with_an_escape_sequence_is_shown_escaped(self):
        gh = GitHub(options=[{"id": "o1", "name": "\x1b[31mred"}])
        status, out, err = self.run_board(["status", "uellue-bot", "1", "uellue-bot/werkstatt#95", "x"], gh)
        self.assertEqual(status, 1)
        self.assertNotIn("\x1b", err)
        self.assertIn("\\x1b[31mred", err)

    def test_an_issue_that_cannot_be_found(self):
        gh = GitHub()
        status, out, err = self.run_board(["add", "uellue-bot", "1", "uellue-bot/werkstatt#9999"], gh)
        self.assertEqual(status, 1)
        self.assertEqual(gh.items, {})

    def test_a_board_that_cannot_be_found(self):
        status, out, err = self.run_board(["add", "uellue-bot", "2", "uellue-bot/werkstatt#95"], GitHub())
        self.assertEqual(status, 1)
        self.assertIn("board 2 of uellue-bot", err)

    def test_github_refuses_the_write(self):
        status, out, err = self.run_board(["add", "uellue-bot", "1", "uellue-bot/werkstatt#95"],
                                          GitHub(errors={"Add"}))
        self.assertEqual(status, 1)
        self.assertIn("Add refused", err)

    def test_a_file_that_holds_no_classic_token(self):
        with open(self.token, "w") as f:
            f.write("github_pat_11FINEGRAINED0123456789\n")
        status, out, err = board.run(["add", "uellue-bot", "1", "uellue-bot/werkstatt#95"], token_path=self.token)
        self.assertEqual(status, 1)
        self.assertIn("no classic token", err)

    def test_no_body_or_title_is_asked_for(self):
        gh = GitHub()
        self.run_board(["status", "uellue-bot", "1", "uellue-bot/werkstatt#95", "Backlog"], gh)
        for query in (board.BOARD_QUERY, board.CONTENT_QUERY):
            self.assertNotRegex(query, r"\b(body|title)\b")

    def test_arguments(self):
        for argv in ([], ["add"], ["add", "uellue-bot", "1"], ["add", "uellue-bot", "1", "werkstatt#95"],
                     ["add", "uellue-bot", "x", "uellue-bot/werkstatt#95"], ["status", "uellue-bot", "1",
                     "uellue-bot/werkstatt#95"], ["move", "uellue-bot", "1", "uellue-bot/werkstatt#95"],
                     ["columns", "uellue-bot", "1"]):
            with self.subTest(argv=argv):
                gh = GitHub()
                status, out, err = self.run_board(argv, gh)
                self.assertEqual(status, 2)
                self.assertEqual(gh.calls, [])

    def test_without_a_project_token(self):
        status, out, err = board.run(["add", "uellue-bot", "1", "uellue-bot/werkstatt#95"],
                                     token_path=os.path.join(self.tmp, "none"))
        self.assertEqual(status, 1)
        self.assertIn("werkstatt disponent token project", err)

    def test_the_token_reaches_gh_only_in_its_environment(self):
        seen = {}

        def fake_run(args, **kw):
            seen["args"], seen["env"] = args, kw["env"]
            raise board.Failed("stop here")
        board_run, board.subprocess.run = board.subprocess.run, fake_run
        old = os.environ.get("GITHUB_TOKEN")
        os.environ["GITHUB_TOKEN"] = "ghp_OTHER0123456789abcdef"
        try:
            board.run(["add", "uellue-bot", "1", "uellue-bot/werkstatt#95"], token_path=self.token)
        finally:
            board.subprocess.run = board_run
            if old is None:
                del os.environ["GITHUB_TOKEN"]
            else:
                os.environ["GITHUB_TOKEN"] = old
        self.assertNotIn(TOKEN, " ".join(seen["args"]))
        self.assertEqual(seen["env"]["GH_TOKEN"], TOKEN)
        self.assertNotIn("GITHUB_TOKEN", seen["env"])


if __name__ == "__main__":
    unittest.main()
