# repository-check Specification

## Purpose

One command at the root of Werkstatt's repository that says whether the design text is consistent with the record of the principal's decisions and whether what is built passes its tests and lint.

## Requirements

### Requirement: Every D mark names a round of the collection

`check.sh` SHALL fail when a `D` mark in `design/design.md`, in square brackets or in parentheses, names a round that has no heading `## Round N` in `design/record/debriefs/fmea-collection.md`, and SHALL print the file, the line and the mark. Source: `design/plan.md`, section 3, row c; answer 12 (R).

#### Scenario: A mark with an unknown round (assumed)

- **WHEN** `design/design.md` holds a line with `[D 999: 1]` and the collection has no round 999
- **THEN** `check.sh` exits with a non-zero status and prints `design/design.md`, the line's number and `D 999`

#### Scenario: A mark in parentheses (assumed)

- **WHEN** `design/design.md` holds `(D 999: 144)`
- **THEN** `check.sh` fails in the same way as for square brackets

#### Scenario: Several rounds in one bracket (assumed)

- **WHEN** a line holds `[D 15, 26]`, `[D 13 to 15]` or `[L 76: 169; D 77: 181]` and all the rounds exist
- **THEN** the check of marks finds nothing on that line

#### Scenario: One unknown round among several (assumed)

- **WHEN** a line holds `[D 15, 999]`
- **THEN** `check.sh` fails and names round 999 only

### Requirement: No second file carries the heading of a design part

`check.sh` SHALL fail when a Markdown file tracked by git, other than `design/design.md`, holds a heading whose text equals a numbered part heading of `design/design.md`, and SHALL print the file and the line. Files under `design/record/`, `design/research/` and `design/walkthroughs/` SHALL be skipped. Source: `design/plan.md`, section 3, row c; answer 11 (R).

#### Scenario: A second design text (assumed)

- **WHEN** a tracked file `design/second.md` holds the heading `## 2. Identity and credentials`
- **THEN** `check.sh` exits with a non-zero status and prints `design/second.md` and the line's number

#### Scenario: The record keeps its earlier versions (assumed)

- **WHEN** `design/record/debriefs/synthesis/stepback/whole.md` holds all nine part headings, as it does at commit `3dd197d`
- **THEN** the check of headings finds nothing

#### Scenario: A heading without the number (assumed)

- **WHEN** `GLOSSARY.md` holds the heading `### Identity and credentials`
- **THEN** the check of headings finds nothing

### Requirement: The tests and the lint of what is built run in the same command

`check.sh` SHALL run the tests in `tests/` and `shellcheck` on the tracked shell scripts, and SHALL exit with a non-zero status when one of them fails. Without an argument it SHALL run every test in `tests/`. Source: `design/plan.md`, section 3, row c ("the lint and tests of what is built").

#### Scenario: A failing test (assumed)

- **WHEN** a test in `tests/` fails
- **THEN** `check.sh` exits with a non-zero status and the test's own output is shown

#### Scenario: Today's tree passes (assumed)

- **WHEN** `check.sh` runs on the tree of the commit that adds it
- **THEN** it exits with status 0

### Requirement: The fast check leaves out the tests that need not run before a push

With `--fast`, `check.sh` SHALL run every part but leave out the test modules `test_werkstatt` and `test_update`, which test code that runs on the principal's workstation, and `test_run_tests`, which tests the runner itself; its last line SHALL say so. It SHALL refuse any other argument, and more than one, with its usage line and status 2, before any part runs. Source: `uellue-bot/werkstatt#84`; the principal kept `--fast` ("6 vs 12 is significant, and more tests will come") and asked to choose its parts by what they check, not only by time: the private-data check, smoke tests and fast style checks before a push, the rest in CI after it.

#### Scenario: The fast check (assumed)

- **WHEN** `./check.sh --fast` runs on a tree whose tests pass
- **THEN** it runs every part, the three modules excepted, exits with status 0, and its last line names the three modules and says that `./check.sh` and CI run them

### Requirement: Private data is refused before a push

`check.sh` SHALL fail when a file git tracks contains a GitHub token, an Anthropic key, an AWS access key, a JSON web token, the header of a private key, a private IPv4 address outside the default networks of libvirt (192.168.122.0/24) and QEMU (10.0.2.0/24), or a match of a line of the local denylist `.git/info/denylist`. `tools/check_private_data.py --push=REMOTE`, run by `.githooks/pre-push`, SHALL check the same in each commit a push would publish (those the remote's old tip does not reach, or, for a new ref, those no branch of REMOTE reaches): its author and committer, its message, the names of the files it adds or changes, and its added lines, whatever `.gitattributes` says; and in a pushed annotated tag's header and message and a pushed blob. `--files` SHALL check given files, also outside a checkout. A finding SHALL name the place and the kind, never the value; a file name that is itself a finding SHALL be named by its number. An invalid line in the denylist SHALL stop the check with status 2. Source: `uellue-bot/werkstatt#84`, the principal ("There was a check on private data before pushing, right? That needs to run before, obviously."); the general tool is `uellue-bot/skills#11`, which the principal placed in Werkstatt too.

#### Scenario: Private data refused before a push (assumed)

- **WHEN** a tracked file holds a GitHub token at its real length in line 2
- **THEN** the check fails, prints the file, `:2` and `GitHub token`, does not print the token, and names `git push --no-verify` as a person's override

#### Scenario: A token added and removed again (assumed)

- **WHEN** a push would publish a commit that adds a token and a later commit that removes it
- **THEN** the hook refuses the push and names the first commit, the file and the line

#### Scenario: Harmless look-alikes pass (assumed)

- **WHEN** a tracked file holds the short fake tokens of the tests, `192.168.122.1`, `10.0.2.2` and a version number
- **THEN** the check passes

#### Scenario: A remote this clone has not fetched (`uellue-bot/werkstatt#86`, comment 7)

- **WHEN** a push goes to a remote that has no remote-tracking branch in the clone (a URL, or a fork added but never fetched), and a commit it reaches holds private data
- **THEN** the check refuses the push, as every commit of it is checked (only another remote's branch reaching the commit does not count), and says that the remote has no remote-tracking branch and that `git fetch REMOTE` before the push leaves out what the remote already has

### Requirement: The check before a push

`.githooks/pre-push` SHALL run the private-data check on the commits of the push and then `./check.sh --fast`, and SHALL refuse the push when either fails. It is active in a checkout after `git config core.hooksPath .githooks`. Source: `uellue-bot/werkstatt#84`, the principal's yes to running the fast check as a hook.

#### Scenario: The check before a push (assumed)

- **WHEN** a push would publish a commit with private data
- **THEN** the push is refused before `./check.sh --fast` runs; and when the fast check fails, the push is refused too

#### Scenario: Arguments are checked (assumed; review of `uellue-bot/werkstatt#84`, finding 8)

- **WHEN** `./check.sh --fast --egg` runs
- **THEN** it prints `Usage: ./check.sh [--fast]`, runs no part, and exits with status 2

### Requirement: Every tracked Python file compiles

`check.sh` SHALL compile every file git tracks whose name ends in `.py` or whose first line is a `#!` line that names `python3`, without writing byte code, and SHALL fail when one does not compile, printing the file and the line. Source: `uellue-bot/werkstatt#84` (a syntax error in a script that no test loads).

#### Scenario: A syntax error in a script without .py (assumed)

- **WHEN** a tracked file `bin/tool` starts with `#!/usr/bin/env python3` and has a syntax error in line 2, and a tracked `bin/run` starts with `#!/bin/sh`
- **THEN** the check fails, prints `bin/tool:2`, and does not name `bin/run`

### Requirement: Every kind of test failure fails the check

`tools/run_tests.py` SHALL run the tests that `python3 -m unittest discover` finds, spread over worker processes (one per processor the process may use, unless `-j` says otherwise), each test with its class and module fixtures. It SHALL exit with a non-zero status when a test fails or errs, when `setUpClass` or `setUpModule` errs, when a module does not import or its `load_tests` fails, when a test that is expected to fail passes, and when no test ran. Source: `uellue-bot/werkstatt#84`, review finding 3; second review, finding 1 (no test ran).

#### Scenario: Each kind of failure (assumed; review finding 3)

- **WHEN** the folder of tests holds, beside passing tests, one module with a failing assert, or an error in `setUpClass`, or an error in `setUpModule`, or an import of a missing module, or a `load_tests` that raises, or a test marked as an expected failure that passes
- **THEN** the runner exits with a non-zero status, names the test or the module, and writes no end marker

#### Scenario: No tests found (assumed; second review, finding 1)

- **WHEN** the folder of tests holds only a sub-folder that is not a package, so that discovery finds no test
- **THEN** the runner says `no tests found`, exits with status 1, and writes no end marker

### Requirement: A dead worker names the tests that had not finished

When a worker process dies, `tools/run_tests.py` SHALL print the failures of the tests that had finished, then the ids of the tests that had not finished, print `FAILED (a worker process died)`, and exit with status 1. A test that forks SHALL NOT turn its child into a worker: a child that returns from the test SHALL end. Source: review findings 5 and 7.

#### Scenario: A test ends its worker (assumed; review finding 5)

- **WHEN** a test calls `os._exit(0)`, and another test of the run has failed before
- **THEN** the runner prints the failure, then `FAILED (a worker process died)` and, among the tests that had not finished, that test's id, and exits with status 1

#### Scenario: A forked child in a test (assumed; review finding 7)

- **WHEN** a test forks, its child returns from the test, and the parent waits for the child
- **THEN** the run ends well before the deadline and passes

### Requirement: The runner states a pass positively

With `--done-fd N`, `tools/run_tests.py` SHALL write `passed` to file descriptor N as its last act after a run that passed, and nothing otherwise; its worker processes and the programs a test starts SHALL NOT hold that descriptor. `check.sh` SHALL count the tests as passed only with status 0 and that word. Source: review finding 6.

#### Scenario: Passing tests give the end marker (assumed)

- **WHEN** every test in the folder passes or is skipped
- **THEN** the runner exits with status 0, prints `OK`, and writes `passed` to the descriptor

#### Scenario: A module ends the runner while it is found (assumed; review finding 6)

- **WHEN** a test module calls `os._exit(0)` while it is imported
- **THEN** the runner ends with status 0 and without the end marker, and `check.sh` fails in the tests

#### Scenario: Processes that outlive the run (assumed; second review, finding 4)

- **WHEN** a test forks a child that sleeps for 20 s and does not wait for it, and a module starts `sleep 20` in the background while it is imported
- **THEN** the run passes within seconds, and the descriptor holds `passed` and reaches its end, since neither process holds it; and a test in a worker finds the default action for `SIGALRM`, not the runner's deadline

### Requirement: The run has a deadline

`tools/run_tests.py` SHALL end a run that takes longer than `-t SECONDS` (default 600), finding the tests included: it SHALL print the failures of the tests that had finished, then the ids of the tests that had not finished, stop its worker processes, and exit with status 1. Code that catches the deadline SHALL NOT keep the run going: five seconds later the runner SHALL stop its worker processes and end with status 1. Source: review finding 7; second review, findings 2 and 6.

#### Scenario: A test that hangs (assumed; review finding 7)

- **WHEN** a test sleeps for 600 s, another test has failed before, and the runner runs with `-t 10`
- **THEN** the runner ends within seconds after 10 s with status 1, prints the failure, says that the deadline of 10 s passed, and names the test that sleeps, and no test that finished, as not finished

#### Scenario: The deadline cannot be caught (assumed; second review, finding 2)

- **WHEN** the runner runs with `-t 10` and two modules sleep for 600 s while they are imported, or one module sleeps in a loop that catches every `Exception`
- **THEN** the runner ends within seconds after 15 s with status 1 and without the end marker, says that the deadline of 10 s passed, and names the file in which it was waiting

### Requirement: The runner checks its arguments

`tools/run_tests.py` SHALL refuse, with its usage and status 2, a number of workers or a deadline that is not a whole number greater than 0, a start folder (`--start`) that does not exist, a `--done-fd` that is not an open file descriptor, and an unknown option. It SHALL exit with status 1 when a module named in `--leave-out` does not exist. Source: review finding 3; the first build of `uellue-bot/werkstatt#84` (a renamed module would run in the fast check unnoticed).

#### Scenario: Wrong arguments (assumed)

- **WHEN** the runner gets `-j 0`, `-t 0`, `-t x`, `--start` with a missing folder, `--done-fd 99` with descriptor 99 closed, or `--egg`
- **THEN** it prints its usage, writes no end marker, and exits with status 2

#### Scenario: A module left out that does not exist (assumed)

- **WHEN** the runner gets `--leave-out test_egg` and no module `test_egg` exists
- **THEN** it says so and exits with status 1

### Requirement: CI runs the whole check

`.github/workflows/check.yml` SHALL run the whole `./check.sh`, without `--fast`, on every pull request, drafts included, and when started by hand, with read access to the repository's contents only. It SHALL NOT run on a push, to spare GitHub's runners; the whole check runs locally after a larger change and once before a branch is handed over. Source: `uellue-bot/werkstatt#84`, the principal's request of 2026-12-09; `design/plan.md`, section 5.

#### Scenario: A pull request (assumed)

- **WHEN** a pull request, draft or not, is opened or updated in a repository with the workflow and actions enabled
- **THEN** the job `check` runs `./check.sh` and fails when the check fails

#### Scenario: A push of a branch (assumed)

- **WHEN** a branch is pushed and no pull request is open for it
- **THEN** the job `check` does not run
