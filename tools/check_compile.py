#!/usr/bin/env python3
"""Compiles every Python file git tracks (by name *.py, or by a python3 line #!), without writing
byte code, so that a syntax error is found before a test or a machine meets it; syntax newer than
Python 3.9 counts as an error, as far as the parser tells it by version. Prints each error
with its file and line; exits 1 if there is one. --root checks another repository (for the tests)."""

import argparse
import ast
import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OLDEST = (3, 9)


def is_python(path):
    if path.endswith(".py"):
        return True
    with open(path, "rb") as f:
        first = f.readline()
    return first.startswith(b"#!") and b"python3" in first


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--root", default=REPO, help="the git repository to check (default: this one)")
    root = parser.parse_args().root
    names = subprocess.run(["git", "ls-files", "-z"], cwd=root, capture_output=True, check=True).stdout
    failed = checked = 0
    for name in names.decode().split("\0"):
        path = os.path.join(root, name)
        if not name or not os.path.isfile(path) or os.path.islink(path) or not is_python(path):
            continue
        checked += 1
        with open(path, "rb") as f:
            source = f.read()
        try:
            compile(source, name, "exec")
            # Python 3.9 is the minimum (Rocky 9's python3; change distros). feature_version finds the
            # newer syntax that the parser knows by version, such as match; Rocky 9's job in CI runs the rest.
            ast.parse(source, name, feature_version=OLDEST)
        except (SyntaxError, ValueError) as e:
            failed += 1
            print(f"{name}:{getattr(e, 'lineno', '?')}: {e}", file=sys.stderr)
    print(f"check_compile.py: {checked} Python files, {failed} with errors")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
