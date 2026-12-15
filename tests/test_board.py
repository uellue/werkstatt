"""Tests of werkstatt-board (changes board-reading and board-fields, capability board): GitHub's answers
are built here and played back by operation; no test reaches a network."""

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
OPTIONS = [
    {"id": "o1", "name": "Backlog"},
    {"id": "o2", "name": "for the principal"},
    {"id": "o3", "name": "agent working"},
]
WORKSTREAMS = [{"id": "w1", "name": "devvm"}, {"id": "w2", "name": "guards"}]


def fields(status=OPTIONS, workstream=WORKSTREAMS):
    out = [
        {"__typename": "ProjectV2Field", "id": "F_title", "name": "Title", "dataType": "TITLE"},
        {
            "__typename": "ProjectV2SingleSelectField",
            "id": "F_status",
            "name": "Status",
            "dataType": "SINGLE_SELECT",
            "options": copy.deepcopy(status),
        },
    ]
    if workstream is not None:
        out.append(
            {
                "__typename": "ProjectV2SingleSelectField",
                "id": "F_ws",
                "name": "Workstream",
                "dataType": "SINGLE_SELECT",
                "options": copy.deepcopy(workstream),
            }
        )
    return out


class GitHub:
    """A board of one user with its fields, the issues it knows and the cards it holds."""

    def __init__(self, fields=None, issues=("uellue-bot/werkstatt#95",), errors=(), cards=None, total=None):
        self.fields = fields if fields is not None else globals()["fields"]()
        self.total = total
        self.issues, self.errors = set(issues), set(errors)
        # content id -> {"id": item id, "values": {field id: option id}}
        self.items = copy.deepcopy(cards or {})
        self.calls = []

    def writes(self):
        return [c for c in self.calls if c[0] in ("Add", "SetField")]

    def option_name(self, field_id, option_id):
        field = next(f for f in self.fields if f["id"] == field_id)
        return next(o["name"] for o in field["options"] if o["id"] == option_id)

    def __call__(self, query, variables):
        op = re.match(r"(query|mutation) (\w+)", query).group(2)
        self.calls.append((op, dict(variables)))
        if op in self.errors or (op, variables.get("content") or variables.get("item")) in self.errors:
            return {"errors": [{"message": f"{op} refused"}]}
        if op == "Board":
            if variables["owner"] != "uellue-bot" or variables["number"] != 1:
                return {"data": {"user": {"projectV2": None}}}
            nodes = copy.deepcopy(self.fields)
            return {
                "data": {
                    "user": {
                        "projectV2": {
                            "id": "PVT_1",
                            "fields": {
                                "totalCount": self.total if self.total is not None else len(nodes),
                                "nodes": nodes,
                            },
                        }
                    }
                }
            }
        if op == "Content":
            key = f"{variables['owner']}/{variables['name']}#{variables['number']}"
            if key not in self.issues:
                return {"data": {"repository": {"issueOrPullRequest": None}}}
            cid = "C_" + key
            nodes = []
            if cid in self.items:
                item = self.items[cid]
                field = next((f for f in self.fields if f["name"] == variables["field"]), None)
                value = None
                if field is not None and field["id"] in item["values"]:
                    oid = item["values"][field["id"]]
                    value = {"optionId": oid, "name": self.option_name(field["id"], oid)}
                nodes.append({"id": item["id"], "project": {"id": "PVT_1"}, "fieldValueByName": value})
            nodes.append({"id": "PVTI_other", "project": {"id": "PVT_other"}, "fieldValueByName": None})
            return {
                "data": {
                    "repository": {
                        "issueOrPullRequest": {
                            "id": cid,
                            "projectItems": {"totalCount": len(nodes), "nodes": nodes},
                        }
                    }
                }
            }
        if op == "Add":
            item = self.items.setdefault(
                variables["content"], {"id": f"PVTI_{len(self.items) + 1}", "values": {}}
            )
            return {"data": {"addProjectV2ItemById": {"item": {"id": item["id"]}}}}
        if op == "SetField":
            for item in self.items.values():
                if item["id"] == variables["item"]:
                    item["values"][variables["field"]] = variables["option"]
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

    def value(self, gh, card, field_id):
        return gh.items["C_" + card]["values"].get(field_id)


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
        status, out, err = self.run_board(
            ["status", "uellue-bot", "1", "uellue-bot/werkstatt#95", "for the principal"], gh
        )
        self.assertEqual(status, 0, err)
        self.assertEqual(self.value(gh, "uellue-bot/werkstatt#95", "F_status"), "o2")
        self.assertIn("for the principal", out)

    def test_the_column_may_stand_before_the_items(self):
        gh = GitHub()
        status, out, err = self.run_board(
            ["status", "uellue-bot", "1", "for the principal", "uellue-bot/werkstatt#95"], gh
        )
        self.assertEqual(status, 0, err)
        self.assertEqual(self.value(gh, "uellue-bot/werkstatt#95", "F_status"), "o2")

    def test_a_column_matches_without_regard_to_case(self):
        gh = GitHub()
        status, _, err = self.run_board(
            ["status", "uellue-bot", "1", "uellue-bot/werkstatt#95", "Agent Working"], gh
        )
        self.assertEqual(status, 0, err)
        self.assertEqual(self.value(gh, "uellue-bot/werkstatt#95", "F_status"), "o3")

    def test_a_column_the_board_does_not_have(self):
        # Scenario "A column the board does not have"
        gh = GitHub()
        status, out, err = self.run_board(
            ["status", "uellue-bot", "1", "uellue-bot/werkstatt#95", "Doing"], gh
        )
        self.assertEqual(status, 1)
        self.assertEqual(gh.items, {})
        self.assertIn('"Backlog", "for the principal", "agent working"', err)

    def test_an_option_name_with_an_escape_sequence_is_shown_escaped(self):
        gh = GitHub(fields=fields(status=[{"id": "o1", "name": "\x1b[31mred"}]))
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
        status, out, err = self.run_board(
            ["add", "uellue-bot", "1", "uellue-bot/werkstatt#95"], GitHub(errors={"Add"})
        )
        self.assertEqual(status, 1)
        self.assertIn("Add refused", err)

    def test_a_file_that_holds_no_classic_token(self):
        with open(self.token, "w") as f:
            f.write("github_pat_11FINEGRAINED0123456789\n")
        status, out, err = board.run(
            ["add", "uellue-bot", "1", "uellue-bot/werkstatt#95"], token_path=self.token
        )
        self.assertEqual(status, 1)
        self.assertIn("no classic token", err)

    def test_no_body_or_title_is_asked_for(self):
        for query in (board.BOARD_QUERY, board.CONTENT_QUERY):
            self.assertNotRegex(query, r"\b(body|title)\b")

    def test_no_command_changes_a_field_or_its_options(self):
        # An earlier verb that rewrote the options would have cleared every card's column (design, decision 3)
        mutations = [v for k, v in vars(board).items() if isinstance(v, str) and v.startswith("mutation ")]
        self.assertTrue(mutations)
        for m in mutations:
            self.assertRegex(
                m, r"^mutation \w+\(.*\) \{ (addProjectV2ItemById|updateProjectV2ItemFieldValue)\("
            )

    def test_arguments(self):
        for argv in (
            [],
            ["add"],
            ["add", "uellue-bot", "1"],
            ["add", "uellue-bot", "1", "werkstatt#95"],
            ["add", "uellue-bot", "x", "uellue-bot/werkstatt#95"],
            ["status", "uellue-bot", "1", "uellue-bot/werkstatt#95"],
            ["move", "uellue-bot", "1", "uellue-bot/werkstatt#95"],
            ["columns", "uellue-bot", "1"],
            ["status", "uellue-bot", "1", "Backlog", "Next", "uellue-bot/werkstatt#95"],
            ["field", "uellue-bot", "1", "Workstream", "uellue-bot/werkstatt#95"],
            ["field", "uellue-bot", "1", "Workstream", "devvm"],
            ["fields", "uellue-bot"],
            ["fields", "uellue-bot", "1", "uellue-bot/werkstatt#95"],
            ["fields", "uellue-bot", "1", "--dry-run"],
            ["status", "uellue-bot", "1", "Backlog", "uellue-bot/werkstatt#95", "--force"],
        ):
            with self.subTest(argv=argv):
                gh = GitHub()
                status, out, err = self.run_board(argv, gh)
                self.assertEqual(status, 2)
                self.assertEqual(gh.calls, [])

    def test_without_a_project_token(self):
        status, out, err = board.run(
            ["add", "uellue-bot", "1", "uellue-bot/werkstatt#95"], token_path=os.path.join(self.tmp, "none")
        )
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


CARDS = ("uellue-bot/devvm#12", "uellue-bot/devvm#11", "uellue-bot/werkstatt#95")


class Fields(Base):
    """Scenarios of openspec/changes/board-fields/specs/board/spec.md."""

    def test_a_workstream_set_on_several_cards_after_a_dry_run(self):
        # Scenario "A workstream set on several cards, dry run first" (E73)
        gh = GitHub(
            issues=CARDS, cards={"C_uellue-bot/devvm#12": {"id": "PVTI_12", "values": {"F_ws": "w2"}}}
        )
        argv = ["field", "uellue-bot", "1", "Workstream", "devvm", *CARDS]
        status, out, err = self.run_board(argv + ["--dry-run"], gh)
        self.assertEqual(status, 0, err)
        self.assertEqual(gh.writes(), [])
        lines = out.splitlines()
        self.assertIn('uellue-bot/devvm#12: "Workstream" "guards" -> "devvm"', lines)
        self.assertIn(
            'uellue-bot/devvm#11: not on the board, would be added; "Workstream" none -> "devvm"', lines
        )
        self.assertIn("Dry run: nothing was written.", lines)
        status, out, err = self.run_board(argv, gh)
        self.assertEqual(status, 0, err)
        for card in CARDS:
            self.assertEqual(self.value(gh, card, "F_ws"), "w1")
        self.assertIn('uellue-bot/devvm#12: "Workstream" "guards" -> "devvm"', out.splitlines())
        self.assertIn("3 items written", out)

    def test_an_option_the_field_does_not_offer(self):
        # Scenario "An option the field does not offer" (E73)
        gh = GitHub(issues=CARDS)
        status, out, err = self.run_board(["field", "uellue-bot", "1", "Workstream", "kernel", *CARDS], gh)
        self.assertEqual(status, 1)
        self.assertEqual(gh.writes(), [])
        self.assertIn('"devvm", "guards"', err)
        self.assertIn("Nothing was written", err)

    def test_a_field_the_board_does_not_have(self):
        gh = GitHub(issues=CARDS)
        status, out, err = self.run_board(["field", "uellue-bot", "1", "Priority", "high", CARDS[0]], gh)
        self.assertEqual(status, 1)
        self.assertEqual(gh.writes(), [])
        self.assertIn('"Status", "Workstream"', err)

    def test_a_field_that_is_not_a_single_select(self):
        gh = GitHub(issues=CARDS)
        status, out, err = self.run_board(["field", "uellue-bot", "1", "Title", "x", CARDS[0]], gh)
        self.assertEqual(status, 1)
        self.assertEqual(gh.writes(), [])
        self.assertIn("single-select", err)

    def test_status_through_field(self):
        gh = GitHub()
        status, out, err = self.run_board(
            ["field", "uellue-bot", "1", "status", "backlog", "uellue-bot/werkstatt#95"], gh
        )
        self.assertEqual(status, 0, err)
        self.assertEqual(self.value(gh, "uellue-bot/werkstatt#95", "F_status"), "o1")

    def test_one_item_that_cannot_be_found_stops_all(self):
        # Scenario "One of several items cannot be found" (design, decision 5)
        gh = GitHub(issues=CARDS)
        argv = ["status", "uellue-bot", "1", "Backlog", CARDS[0], "uellue-bot/devvm#999", CARDS[2]]
        status, out, err = self.run_board(argv, gh)
        self.assertEqual(status, 1)
        self.assertEqual(gh.writes(), [])
        self.assertIn("uellue-bot/devvm#999", err)
        self.assertIn("Nothing was written", err)
        status, out, err = self.run_board(argv + ["--dry-run"], gh)
        self.assertEqual(status, 1)
        self.assertEqual(gh.writes(), [])

    def test_github_refuses_a_write_in_the_middle(self):
        # Scenario "GitHub refuses a write in the middle"
        gh = GitHub(
            issues=CARDS,
            cards={"C_" + c: {"id": f"PVTI_{i}", "values": {}} for i, c in enumerate(CARDS)},
            errors={("SetField", "PVTI_1")},
        )
        status, out, err = self.run_board(["status", "uellue-bot", "1", "Backlog", *CARDS], gh)
        self.assertEqual(status, 1)
        self.assertEqual(self.value(gh, CARDS[0], "F_status"), "o1")
        self.assertIsNone(self.value(gh, CARDS[2], "F_status"))
        self.assertIn(f"written: {CARDS[0]}", err)
        self.assertIn(f"not written: {CARDS[1]}, {CARDS[2]}", err)
        self.assertIn(f"{CARDS[0]}: ", out)

    def test_a_card_added_whose_field_github_refuses(self):
        # Review, finding 1: the card is on the board then, and the message must say so
        gh = GitHub(issues=CARDS, errors={"SetField"})
        status, out, err = self.run_board(["field", "uellue-bot", "1", "Workstream", "devvm", *CARDS[:2]], gh)
        self.assertEqual(status, 1)
        self.assertNotIn("Nothing was written", err)
        self.assertIn(f"{CARDS[0]} was added to the board, its field not set", err)
        self.assertIn(f"not written: {CARDS[1]}", err)

    def test_only_items_written_are_counted(self):
        # Review, finding 5
        gh = GitHub(issues=CARDS, cards={"C_" + CARDS[0]: {"id": "PVTI_1", "values": {"F_ws": "w1"}}})
        status, out, err = self.run_board(["field", "uellue-bot", "1", "Workstream", "devvm", *CARDS[:2]], gh)
        self.assertEqual(status, 0, err)
        self.assertIn("1 item written on board 1 of uellue-bot; 1 unchanged.", out.splitlines())
        gh = GitHub(
            issues=CARDS,
            cards={"C_" + CARDS[0]: {"id": "PVTI_1", "values": {"F_ws": "w1"}}},
            errors={("SetField", "PVTI_2")},
        )
        status, out, err = self.run_board(["field", "uellue-bot", "1", "Workstream", "devvm", *CARDS], gh)
        self.assertEqual(status, 1)
        self.assertIn(f"unchanged: {CARDS[0]}", err)
        self.assertIn(f"{CARDS[1]} was added to the board, its field not set", err)

    def test_a_backslash_cannot_end_a_quoted_name(self):
        # Review, finding 3
        gh = GitHub(fields=fields(workstream=[{"id": "w1", "name": 'devvm\\", "guards'}]))
        status, out, err = self.run_board(["fields", "uellue-bot", "1"], gh)
        self.assertIn('"Workstream": "devvm\\\\\\", \\"guards"', out.splitlines())

    def test_a_value_already_set_is_not_written_again(self):
        gh = GitHub(cards={"C_uellue-bot/werkstatt#95": {"id": "PVTI_1", "values": {"F_status": "o1"}}})
        status, out, err = self.run_board(
            ["status", "uellue-bot", "1", "Backlog", "uellue-bot/werkstatt#95"], gh
        )
        self.assertEqual(status, 0, err)
        self.assertEqual(gh.writes(), [])
        self.assertIn('uellue-bot/werkstatt#95: "Status" "Backlog", unchanged', out.splitlines())

    def test_an_item_named_twice_is_written_once(self):
        gh = GitHub()
        status, out, err = self.run_board(
            ["status", "uellue-bot", "1", "Backlog", "uellue-bot/werkstatt#95", "uellue-bot/werkstatt#95"], gh
        )
        self.assertEqual(status, 0, err)
        self.assertEqual([c[0] for c in gh.writes()], ["Add", "SetField"])

    def test_add_takes_several_items_and_a_dry_run(self):
        gh = GitHub(issues=CARDS, cards={"C_uellue-bot/devvm#12": {"id": "PVTI_12", "values": {}}})
        status, out, err = self.run_board(["add", "uellue-bot", "1", *CARDS, "--dry-run"], gh)
        self.assertEqual(status, 0, err)
        self.assertEqual(gh.writes(), [])
        self.assertIn("uellue-bot/devvm#12: on the board already", out.splitlines())
        self.assertIn("uellue-bot/devvm#11: not on the board, would be added", out.splitlines())
        status, out, err = self.run_board(["add", "uellue-bot", "1", *CARDS], gh)
        self.assertEqual(status, 0, err)
        self.assertEqual(len(gh.items), 3)

    def test_an_option_name_from_github_is_escaped_in_the_dry_run(self):
        gh = GitHub(
            fields=fields(workstream=[{"id": "w1", "name": "devvm"}, {"id": "w9", "name": "a\x1b[2Jb"}]),
            cards={"C_uellue-bot/werkstatt#95": {"id": "PVTI_1", "values": {"F_ws": "w9"}}},
        )
        status, out, err = self.run_board(
            ["field", "uellue-bot", "1", "Workstream", "devvm", "uellue-bot/werkstatt#95", "--dry-run"], gh
        )
        self.assertEqual(status, 0, err)
        self.assertNotIn("\x1b", out)
        self.assertIn('"a\\x1b[2Jb" -> "devvm"', out)

    def test_the_list_of_fields(self):
        # Scenario "The board's fields are listed"
        gh = GitHub(
            fields=fields(workstream=[{"id": "w1", "name": "devvm"}, {"id": "w2", "name": 'say "go"\x07'}])
        )
        status, out, err = self.run_board(["fields", "uellue-bot", "1"], gh)
        self.assertEqual(status, 0, err)
        self.assertEqual(gh.writes(), [])
        lines = out.splitlines()
        self.assertIn('"Status": "Backlog", "for the principal", "agent working"', lines)
        self.assertIn('"Workstream": "devvm", "say \\"go\\"\\x07"', lines)
        self.assertIn("data", lines[0])
        self.assertTrue(any(line.startswith("Other fields") and '"Title"' in line for line in lines))

    def test_more_fields_than_github_gives(self):
        status, out, err = self.run_board(["fields", "uellue-bot", "1"], GitHub(total=60))
        self.assertEqual((status, out), (1, ""))
        self.assertIn("3 of the board's 60 fields", err)

    def test_a_card_on_more_boards_than_github_gives(self):
        class Many(GitHub):
            def __call__(self, query, variables):
                answer = super().__call__(query, variables)
                if query.startswith("query Content"):
                    answer["data"]["repository"]["issueOrPullRequest"]["projectItems"]["totalCount"] = 500
                return answer

        gh = Many()
        status, out, err = self.run_board(
            ["status", "uellue-bot", "1", "Backlog", "uellue-bot/werkstatt#95"], gh
        )
        self.assertEqual(status, 1)
        self.assertEqual(gh.writes(), [])


if __name__ == "__main__":
    unittest.main()
