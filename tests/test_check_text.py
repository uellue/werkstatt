"""Tests of tools/check_text.py on synthetic trees, and on this repository's own tree.

Scenarios cited are those of openspec/changes/c-check-script/specs/repository-check/spec.md.
"""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(REPO, "tools", "check_text.py")

COLLECTION = "# Collection\n\n" + "".join(
    f"## Round {n}, 2026-12-01\n\ntext\n\n" for n in (13, 14, 15, 26, 76, 77)
)
DESIGN = """# Design

## 0. Premises

A line [D 76: 169].

## 2. Identity and credentials

More.
"""


def run_check(root):
    return subprocess.run([sys.executable, "-I", SCRIPT, root], capture_output=True, text=True, check=False)


class Tree:
    """A temporary git repository with design/design.md and the collection."""

    def __enter__(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = self._tmp.name
        self.write("design/design.md", DESIGN)
        self.write("design/record/debriefs/fmea-collection.md", COLLECTION)
        return self

    def __exit__(self, *exc):
        self._tmp.cleanup()

    def write(self, rel, text):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def design_with(self, line):
        self.write("design/design.md", DESIGN + "\n" + line + "\n")

    def commit(self):
        env = dict(
            os.environ,
            GIT_AUTHOR_NAME="t",
            GIT_AUTHOR_EMAIL="t@e",
            GIT_COMMITTER_NAME="t",
            GIT_COMMITTER_EMAIL="t@e",
        )
        for args in (["init", "-q"], ["add", "-A"], ["commit", "-q", "-m", "x"]):
            subprocess.run(["git", "-C", self.root, *args], check=True, env=env, capture_output=True)

    def check(self):
        self.commit()
        return run_check(self.root)


class MarksTest(unittest.TestCase):
    def test_unknown_round_in_square_brackets(self):
        with Tree() as t:
            t.design_with("A claim [D 999: 1].")
            r = t.check()
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("design/design.md", r.stdout)
            self.assertIn("D 999", r.stdout)
            self.assertIn(":11:", r.stdout)  # line of the claim

    def test_unknown_round_in_parentheses(self):
        with Tree() as t:
            t.design_with("A claim (D 999: 144).")
            r = t.check()
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("D 999", r.stdout)

    def test_several_rounds_forms_pass(self):
        with Tree() as t:
            t.design_with("Claim [D 15, 26] and [D 13 to 15] and [L 76: 169; D 77: 181].")
            r = t.check()
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_one_unknown_among_several(self):
        with Tree() as t:
            t.design_with("Claim [D 15, 999].")
            r = t.check()
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("999", r.stdout)
            self.assertNotIn("D 15", r.stdout)

    def test_range_with_unknown_round_in_it(self):
        with Tree() as t:
            t.design_with("Claim [D 13 to 16].")  # 16 has no heading
            r = t.check()
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("16", r.stdout)

    def test_l_marks_are_not_checked(self):
        with Tree() as t:
            t.design_with("Claim [L 999: 1] and [P 888].")
            self.assertEqual(t.check().returncode, 0)

    def test_failure_says_what_to_do(self):
        with Tree() as t:
            t.design_with("Claim [D 999: 1].")
            r = t.check()
            self.assertIn("fmea-collection.md", r.stdout)
            self.assertIn("## Round N", r.stdout)


class MarkVariantsTest(unittest.TestCase):
    def assert_refused(self, line, needle):
        with Tree() as t:
            t.design_with(line)
            r = t.check()
            self.assertNotEqual(r.returncode, 0, line)
            self.assertIn(needle, r.stdout, line)

    def test_bracket_with_parentheses_inside(self):
        self.assert_refused("x [D 999 (as a trial)].", "999")

    def test_spacing_after_d(self):
        self.assert_refused("x [D  999: 1].", "999")
        self.assert_refused("x [D999: 1].", "999")

    def test_inverted_range(self):
        self.assert_refused("x [D 15 to 13].", "inverted")

    def test_range_then_list(self):
        self.assert_refused("x [D 13 to 15, 20].", "round 20")
        with Tree() as t:
            t.design_with("x [D 13 to 15, 26].")
            self.assertEqual(t.check().returncode, 0)

    def test_tracked_file_missing_on_disk(self):
        with Tree() as t:
            t.write("gone.md", "# x\n")
            t.commit()
            os.remove(os.path.join(t.root, "gone.md"))
            r = run_check(t.root)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("gone.md", r.stdout)
            self.assertNotIn("Traceback", r.stderr)


class HeadingVariantsTest(unittest.TestCase):
    def test_variants_are_refused(self):
        for h in (
            "   ## 2. Identity and credentials",
            "## 2. IDENTITY and Credentials",
            "## **2. Identity and credentials**",
            "## 2.  Identity and credentials ##",
        ):
            with Tree() as t:
                t.write("design/second.md", h + "\n")
                r = t.check()
                self.assertNotEqual(r.returncode, 0, h)
                self.assertIn("design/second.md:1:", r.stdout, h)


class UntrackedTest(unittest.TestCase):
    def test_untracked_files_are_counted(self):
        with Tree() as t:
            t.commit()
            t.write("design/second.md", "## 2. Identity and credentials\n")
            t.write("tools/x.sh", "#!/bin/sh\n")
            r = run_check(t.root)
            self.assertEqual(r.returncode, 0)
            self.assertIn("2 untracked", r.stdout)
            self.assertIn("git add", r.stdout)

    def test_no_note_without_untracked_files(self):
        with Tree() as t:
            r = t.check()
            self.assertNotIn("untracked", r.stdout)


class HeadingsTest(unittest.TestCase):
    def test_second_design_text(self):
        with Tree() as t:
            t.write("design/second.md", "# X\n\n## 2. Identity and credentials\n")
            r = t.check()
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("design/second.md", r.stdout)
            self.assertIn(":3:", r.stdout)

    def test_record_is_skipped(self):
        with Tree() as t:
            t.write("design/record/debriefs/whole.md", "## 0. Premises\n## 2. Identity and credentials\n")
            t.write("design/research/r.md", "## 2. Identity and credentials\n")
            t.write("design/walkthroughs/w.md", "## 2. Identity and credentials\n")
            r = t.check()
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_heading_without_number_passes(self):
        with Tree() as t:
            t.write("GLOSSARY.md", "### Identity and credentials\n")
            self.assertEqual(t.check().returncode, 0)

    def test_untracked_files_are_not_read(self):
        with Tree() as t:
            t.commit()
            t.write("design/second.md", "## 2. Identity and credentials\n")
            r = run_check(t.root)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_failure_says_what_to_do(self):
        with Tree() as t:
            t.write("design/second.md", "## 2. Identity and credentials\n")
            r = t.check()
            self.assertIn("What to do:", r.stdout)
            self.assertIn("one text of the design", r.stdout)


class CheckShTest(unittest.TestCase):
    def test_missing_python3_is_said(self):
        with tempfile.TemporaryDirectory() as bin_dir:
            # shutil.which: Rocky's container image has no which command
            os.symlink(shutil.which("dirname"), os.path.join(bin_dir, "dirname"))
            r = subprocess.run(
                ["/bin/sh", os.path.join(REPO, "check.sh")],
                capture_output=True,
                text=True,
                env={"PATH": bin_dir},
                check=False,
            )
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("python3 is not installed", r.stderr)


class OwnTreeTest(unittest.TestCase):
    def test_todays_tree_passes(self):
        r = run_check(REPO)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
