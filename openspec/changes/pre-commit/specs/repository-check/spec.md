## ADDED Requirements

### Requirement: Checks on each commit with pre-commit

`.pre-commit-config.yaml` SHALL name the checks pre-commit runs: merge conflict markers, trailing whitespace and the end of files (pre-commit-hooks), ruff's lint with its default rules less those `ruff.toml` leaves out with a reason, the compile check of `tools/check_compile.py`, `shellcheck` on the `*.sh` files, and gitleaks on the staged changes and on every commit of the branch checked out, with the harmless matches `.gitleaks.toml` names. Each hook repository SHALL be pinned to a commit; gitleaks and shellcheck SHALL be the installed programs. `design/record/` SHALL be left out, as a frozen record. `.githooks/pre-commit` SHALL run pre-commit on the staged files and refuse the commit when a check fails, or when pre-commit is not installed, saying how to install it. Source: `uellue-bot/werkstatt#87`, the principal's answers Q1 to Q3 (2026-12-09, confirmed 2026-12-15); `design/requirements.md`, 3.2.7 ("pre-commit hooks").

#### Scenario: A staged token is refused (assumed)

- **WHEN** a commit would add a file whose line 2 holds a GitHub token at its real length, in a checkout whose hooks are switched on
- **THEN** the commit is not made; the output names gitleaks, the file and the rule `github-pat`, and does not show the token

#### Scenario: A syntax error in a script without .py is refused at commit (assumed)

- **WHEN** a commit would add `bin/tool`, starting with `#!/usr/bin/env python3`, with a syntax error in line 2
- **THEN** the commit is not made and the output names `bin/tool:2`

#### Scenario: A token committed past the hook (assumed)

- **WHEN** a token was committed with `--no-verify` and removed in a later commit, and `pre-commit run --all-files` runs
- **THEN** gitleaks fails, names the file, and does not show the token

### Requirement: check.sh runs pre-commit first and needs its programs

`check.sh` SHALL run `pre-commit run --all-files` as its first part, with and without `--fast`. Before any part it SHALL fail, naming what to install, when `python3`, pre-commit, gitleaks or `shellcheck` is missing; it SHALL NOT skip a part for want of a program. Source: `uellue-bot/werkstatt#87`, the principal's answer Q1 ("Yes please!").

#### Scenario: pre-commit is missing (assumed)

- **WHEN** `./check.sh --fast` runs where `python3`, git, gitleaks and shellcheck are found and pre-commit is not
- **THEN** it prints nothing on standard output, says on standard error that pre-commit is not installed and `pipx install pre-commit`, and exits with status 1

#### Scenario: gitleaks is missing (assumed)

- **WHEN** `./check.sh --fast` runs where pre-commit is found and gitleaks is not
- **THEN** it says that gitleaks is not installed and names `enrolment/installs`, and exits with status 1

## MODIFIED Requirements

### Requirement: The tests and the lint of what is built run in the same command

`check.sh` SHALL run the tests in `tests/`, and, through pre-commit, ruff and `shellcheck` on the tracked Python and shell scripts, and SHALL exit with a non-zero status when one of them fails. Without an argument it SHALL run every test in `tests/`. Source: `design/plan.md`, section 3, row c ("the lint and tests of what is built"); `uellue-bot/werkstatt#87`, Q1 and Q3.

#### Scenario: A failing test (assumed)

- **WHEN** a test in `tests/` fails
- **THEN** `check.sh` exits with a non-zero status and the test's own output is shown

#### Scenario: Today's tree passes (assumed)

- **WHEN** `check.sh` runs on the tree of the commit that adds it
- **THEN** it exits with status 0

### Requirement: Private data is refused before a push

`check.sh` SHALL fail when a file git tracks contains a private IPv4 address outside the default networks of libvirt (192.168.122.0/24) and QEMU (10.0.2.0/24), or a match of a line of the local denylist `.git/info/denylist`; secrets with a known shape (tokens, keys, JSON web tokens) are gitleaks's, in its first part. `tools/check_private_data.py --push=REMOTE`, run by `.githooks/pre-push`, SHALL check the same in each commit a push would publish (those the remote's old tip does not reach, or, for a new ref, those no branch of REMOTE reaches): its author and committer, its message, the names of the files it adds or changes, and its added lines, whatever `.gitattributes` says; and in a pushed annotated tag's header and message and a pushed blob. `--files` SHALL check given files, also outside a checkout. `--push` and `--files` SHALL also hand every line they check to gitleaks (with the checkout's `.gitleaks.toml`), since gitleaks's own scans see neither commit and tag messages nor the commits of a branch other than HEAD, and SHALL end with status 2 when gitleaks is not installed. A finding SHALL name the place and the kind, never the value; a file name that is itself a finding SHALL be named by its number. An invalid line in the denylist SHALL stop the check with status 2. Source: `uellue-bot/werkstatt#84`, the principal ("There was a check on private data before pushing, right? That needs to run before, obviously."); the general tool is `uellue-bot/skills#11`, which the principal placed in Werkstatt too; `uellue-bot/werkstatt#87`, Q5 ("Ok!": the token patterns go once gitleaks runs wherever `check.sh` runs).

#### Scenario: Private data refused before a push (assumed)

- **WHEN** a tracked file holds a private IPv4 address in line 2
- **THEN** the check fails, prints the file, `:2` and `private IPv4 address`, does not print the address, and names `git push --no-verify` as a person's override

#### Scenario: An address added and removed again (assumed)

- **WHEN** a push would publish a commit that adds a private IPv4 address and a later commit that removes it
- **THEN** the hook refuses the push and names the first commit, the file and the line

#### Scenario: Harmless look-alikes pass (assumed)

- **WHEN** a tracked file holds the short fake tokens of the tests, `192.168.122.1`, `10.0.2.2` and a version number
- **THEN** the check passes

#### Scenario: Secrets are gitleaks's (assumed)

- **WHEN** a tracked file holds a GitHub token, an Anthropic key, an AWS access key, a JSON web token and the header of a private key
- **THEN** `tools/check_private_data.py` passes them, and gitleaks, in `check.sh`'s first part, is the check that refuses a token

#### Scenario: A secret in a commit message, or on another branch (review of the build, findings 1 and 2)

- **WHEN** a push would publish a commit whose message holds a GitHub token, or a branch other than the one checked out whose commits added a token, past the commit hook, and removed it again
- **THEN** the hook refuses the push, naming the commit and the message line or the file and line, and `a secret (gitleaks rule github-pat)`, without the token

#### Scenario: A secret in a text before it is posted (assumed)

- **WHEN** `tools/check_private_data.py --files body.md` runs on a text whose line 2 holds a GitHub token
- **THEN** it exits with status 1 and prints `body.md:2: a secret (gitleaks rule github-pat)`, without the token; the same when `body.md` is a symbolic link or the file is named `go.sum`, which `gitleaks dir` would pass over
