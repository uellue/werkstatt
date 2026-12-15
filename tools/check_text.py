#!/usr/bin/env python3
"""The two checks of Werkstatt's design text; run by check.sh.

1. Every D mark in design/design.md names a round that has a heading
   "## Round N" in design/record/debriefs/fmea-collection.md.
2. No tracked Markdown file other than design/design.md carries the heading of a
   numbered part of design/design.md (design/record/, design/research/ and
   design/walkthroughs/ are skipped).

Usage: check_text.py [ROOT]   (ROOT defaults to the repository this script is in)
Prints one finding per line as "file:line: what", then what to do; exits 1 on findings.
"""

import os
import re
import subprocess
import sys

DESIGN = "design/design.md"
COLLECTION = "design/record/debriefs/fmea-collection.md"
SKIPPED = ("design/record/", "design/research/", "design/walkthroughs/")

# "D 15", "D 15, 26", "D 13 to 15", "D 13 to 15, 20", "D 76: 170" (what follows a colon is not checked)
D_MARK = re.compile(r"\bD\s*(\d+(?:\s*(?:,|to)\s*\d+)*)")
ROUND_HEADING = re.compile(r"^## Round (\d+)\b")
ANY_HEADING = re.compile(r"^ {0,3}#{1,6}\s+(.*?)\s*#*\s*$")
PART_TEXT = re.compile(r"^\d+\.\s+\S")


def normal(text):
    """A heading's text without emphasis marks, in one case and with single spaces."""
    return " ".join(text.replace("*", "").replace("_", "").split()).casefold()


def bracketed_spans(line):
    """(start, end) of every [...] and (...) in the line, nested ones included."""
    spans, stack = [], []
    for i, ch in enumerate(line):
        if ch in "[(":
            stack.append(i)
        elif ch in "])" and stack:
            spans.append((stack.pop(), i))
    return spans


def marks_in(line):
    """The number lists of the D marks inside any bracket of the line, each mark once."""
    found = {}
    for start, end in bracketed_spans(line):
        for m in D_MARK.finditer(line, start, end):
            found[m.start()] = m.group(1)
    return [found[k] for k in sorted(found)]


def read_lines(path):
    with open(path, encoding="utf-8") as f:
        return f.read().splitlines()


def rounds_of(spec):
    """The round numbers a mark's number list names ('13 to 15, 20'); a message string for an inverted range."""
    rounds = []
    for part in spec.split(","):
        if "to" in part:
            low, high = (int(x) for x in part.split("to"))
            if low > high:
                return f"inverted range '{low} to {high}'"
            rounds.extend(range(low, high + 1))
        else:
            rounds.append(int(part))
    return rounds


def check_marks(root):
    known = {
        int(m.group(1))
        for line in read_lines(os.path.join(root, COLLECTION))
        if (m := ROUND_HEADING.match(line))
    }
    findings = []
    for number, line in enumerate(read_lines(os.path.join(root, DESIGN)), 1):
        for spec in marks_in(line):
            rounds = rounds_of(spec)
            if isinstance(rounds, str):
                findings.append(f"{DESIGN}:{number}: mark 'D {spec}' has an {rounds}")
                continue
            for n in rounds:
                if n not in known:
                    findings.append(
                        f"{DESIGN}:{number}: mark 'D {n}' names round {n}, "
                        f"which has no heading in {COLLECTION}"
                    )
    return findings


def tracked_markdown(root):
    out = subprocess.run(
        ["git", "-C", root, "ls-files", "-z", "--", "*.md"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return [p for p in out.split("\0") if p]


def untracked(root):
    """Untracked, not ignored Markdown and shell files that the checks would read if tracked."""
    out = subprocess.run(
        ["git", "-C", root, "ls-files", "-z", "--others", "--exclude-standard", "--", "*.md", "*.sh"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return [p for p in out.split("\0") if p and not p.startswith(SKIPPED)]


def check_headings(root):
    parts = {
        normal(m.group(1))
        for line in read_lines(os.path.join(root, DESIGN))
        if (m := ANY_HEADING.match(line)) and PART_TEXT.match(m.group(1))
    }
    findings = []
    for rel in tracked_markdown(root):
        if rel == DESIGN or rel.startswith(SKIPPED):
            continue
        try:
            lines = read_lines(os.path.join(root, rel))
        except FileNotFoundError:
            findings.append(
                f"{rel}: tracked by git but missing on disk, so not read; restore it or 'git rm' it"
            )
            continue
        for number, line in enumerate(lines, 1):
            m = ANY_HEADING.match(line)
            if m and normal(m.group(1)) in parts:
                findings.append(
                    f"{rel}:{number}: heading '{m.group(1)}' is the heading of a part of {DESIGN}"
                )
    return findings


def main(argv):
    root = argv[1] if len(argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    marks = check_marks(root)
    headings = check_headings(root)
    for finding in marks + headings:
        print(finding)
    skipped = untracked(root)
    if skipped:
        print(
            f"check_text: {len(skipped)} untracked Markdown or shell file(s) not checked "
            f"(only files git tracks are read; 'git add' includes them): " + ", ".join(skipped)
        )
    if marks:
        print(
            f"What to do: add the round to {COLLECTION} (a heading '## Round N' with the "
            f"principal's words) before the mark is used, or correct the round number in the mark."
        )
    if headings:
        print(
            f"What to do: {DESIGN} is the one text of the design. Rename the heading if the "
            f"file is not a second design; otherwise move its content into {DESIGN} or into "
            "design/research/ or design/record/ as a report that proposes edits to it."
        )
    if marks or headings:
        return 1
    print("check_text: marks and headings of the design text are consistent")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
