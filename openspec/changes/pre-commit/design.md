# Design: checks on each commit with pre-commit

Not reviewed by a person. The principal answered the questions on `uellue-bot/werkstatt#87` (comment 2, 2026-12-09; confirmed 2026-12-15); the answers are quoted as theirs below, the rest is an agent's proposal.

## Answers of the principal

- **Q1 `check.sh` requires pre-commit:** "Yes please!" `check.sh` runs `pre-commit run --all-files` as its first part, so the commit hook, the local check and CI check the same things; every checkout and CI needs pre-commit.
- **Q2 gitleaks:** "Yes!" The release binary for linux x64, installed with its checksum checked by `enrolment/installs` and by CI; pre-commit calls the installed binary. No Go toolchain download.
- **Q3 ruff's rules:** "Yes, we adjust as needed." Its defaults first.
- **Q4 The formatter:** "I'd say we switch it on and observe if it derails agents." The session decided on 2026-12-15 that the one-time `ruff format` of every Python file and the `ruff-format` hook come as a separate last commit, after two other open pull requests are merged (`tasks.md`, 3.1); this build lints only.
- **Q5 `tools/check_private_data.py`:** "Ok!" It keeps the denylist, private IPv4 addresses and the check of the commits a push publishes; its token patterns go now that gitleaks runs wherever `check.sh` runs. Whether gitleaks can take the denylist belongs to `uellue-bot/werkstatt#86`.
- **Q6 Switching the hooks on:** "For now we can just switch on, since we run repo code anyway." In an agent machine the enrolment switches on the hooks of each checkout. A quick look through the code for anything suspicious before hooks are switched on, later, is to be added to an issue on Werkstatt's tracker; following a repository's own conventions and tools goes to the kaizen skills. On the workstation and the host never automatically: there a hook runs the checked-out branch's code (README, "Check.").

## Decisions (agent's, within the answers; reversible)

- **1 Pinned to commits.** Each `rev:` is a commit with the tag as comment, as `pre-commit autoupdate --freeze` writes.
- **2 What runs:** `check-merge-conflict`, `trailing-whitespace`, `end-of-file-fixer` (pre-commit-hooks v6.0.0); `ruff-check`; `check-compile` (local, `tools/check_compile.py`); `shellcheck` (local, the installed program, on `*.sh` as `check.sh` did); `gitleaks` (local, the installed program). `design/record/` is left out: a frozen record. The tests, the private-data check and the design text stay in `check.sh`.
- **3 `tools/check_compile.py` stays.** `check-ast` would parse with the running Python only; `check_compile.py` also refuses syntax newer than Python 3.9, the oldest Python of the supported families. pre-commit's `identify` does classify the tracked scripts without `.py` as Python (52 files, task 1.2), so ruff checks them.
- **4 gitleaks scans twice in one hook:** `gitleaks git --pre-commit --staged` (what a commit adds) and `gitleaks git --log-opts=HEAD` (every commit of the branch checked out, about 1 s on Werkstatt's history). Under `pre-commit run --all-files` nothing is staged, so the second scan is what makes `check.sh`, and the pre-push hook through it, see tokens in the tracked files and in what a push of the branch publishes, also a token added and removed again. `--redact` keeps values out of the output. `.gitleaks.toml` allows two harmless matches of the rule `generic-api-key`, each by its line.
- **5 Hooks:** `.githooks/pre-commit` calls `pre-commit run`; `pre-commit install` refuses to install beside `core.hooksPath`, which Werkstatt uses for `pre-push`.
- **6 `--push` and `--files` hand their lines to gitleaks** (`gitleaks stdin`, one call, a line's number naming its place; with the checkout's `.gitleaks.toml`). gitleaks's own scans see neither commit and tag messages and authors nor the commits of a branch other than HEAD, and texts that are posted (issues, comments) pass no `check.sh`: without this, dropping the token patterns would have lost that coverage (review of the build, findings 1 and 2; stdin and not `gitleaks dir`, which follows no symbolic link and skips files such as `go.sum`, finding 3). Both end with status 2 when gitleaks is missing.
- **7 Installation in agent machines:** pre-commit with pip into `~/.local/lib/pre-commit`, a virtual environment of its own, linked as `~/.local/bin/pre-commit`, because the enrolment already installs into `~/.local` (Node.js, OpenSpec) and pipx is not packaged alike on every family; pre-commit 4.7.0 needs Python 3.11 or later, so Ubuntu 22.04 gets `python3.11` and Rocky 9 `python3.12`. gitleaks into `~/.local/bin`, its archive checked against the SHA256 in `enrolment/installs`.
- **8 Hooks switched on by `10-machine`,** the step that already sets each checkout's remotes: `core.hooksPath .githooks` where the checkout has `.githooks/` and no `core.hooksPath`. A checkout with only a `.pre-commit-config.yaml` gets nothing: no such repository is in use (open question 4).
- **9 CI** installs pre-commit and gitleaks with `tools/install_check_tools.sh`, which reads the releases from `enrolment/installs`, so the versions stand in one place.

## The review of the build

An agent that did not write the branch reviewed it on 2026-12-15 (12 findings). Fixed: messages and other branches before a push, and links and `go.sum` in `--files` (decision 6); `gzip` for Rocky in the CI patch and a check of the programs `tools/install_check_tools.sh` needs; tests of a second enrolment; the advice on `gitleaks:allow` (a person's decision); comments. Open: pre-commit's dependencies (open question 3); Python 3.15 in CI (Not tried). Left: root hashing the user's download in `20-installs`, as the Node.js install already does (the user's own trust domain).

## ruff's findings (task 1.1)

ruff 0.17.6 with its defaults and Python 3.9 as target found 378 places in the 52 Python files (`design/record/` included). Fixed, behaviour-neutral: unused imports, import order, `re.I` and the like spelled out, slices replaced by `removeprefix` and `removesuffix`, an escaped zero-width space, two small literals, a shebang file made executable (two), an empty `print("")`. Left out in `ruff.toml`, each with its reason there: `UP031` (142 `%` formats, 90 of them in `bin/werkstatt-update`), `ISC004` (50 wrapped strings in lists, all meant), `PLW1510` (37 `subprocess.run` without `check=`, the returncode read by hand), `RUF059` (50 unused unpacked names), `BLE001` (4 hooks that must not stop a session); for `tests/**` `B023` (11 lambdas called at once), `PLE2502` (control characters as test input), `PLW1509`, `RUF012`, `RUF015`, `SIM117`; `TRY004` for the reading guard, `SIM115` for `disponent-start`. No finding was a bug. pre-commit-hooks removed the blank last lines of two design files; it would have changed 11 files of `design/record/`, which is why that folder is left out.

The narrow set the principal then chose (`E4`, `E7`, `E9`, `F`; open question 1) found 32 places: `E741` (21, a variable named `l`, renamed to `line`), `E702` (7) and `E701` (2) (several statements on one line, all in `openspec/build/cost.py`, split), `E731` (2, a lambda assigned to `graphql` in `werkstatt-board` and `werkstatt-read`, turned into a `def`). All fixed, behaviour-neutral; `ruff.toml` holds no exceptions.

## Open questions for the principal

1. **ruff's default rules.** Q3 described the defaults as "pyflakes and part of pycodestyle" (ruff's set before 0.17). ruff 0.17's defaults are broader (pyupgrade, bugbear, pylint, refurb and ruff's own rules among them), which was built first, with the exceptions above. *Decided:* the narrow set, `select = ["E4", "E7", "E9", "F"]`, without the exceptions; the fixes the broader set asked for stay (the principal, item 157 of 2026-12-15: "let's run with that and adjust if needed").
2. **The CI workflow** is a patch (`werkstatt-ci-pre-commit.patch`, handed over with the branch): the bot's token cannot push `.github/workflows/`. Untried: `act` is not installed in the build machine. *Lean:* the principal applies it to this branch before the pull request, and CI's run is its trial.
3. **pre-commit's dependencies are not pinned by hash.** `pip install pre-commit==4.7.0` takes the latest releases of cfgv, identify, nodeenv, pyyaml and virtualenv, in the enrolment and in CI alike; gitleaks, by contrast, is checked by its SHA256. *Lean:* accept; a requirements file with `--require-hashes` if the principal wants the same for pre-commit. (Answered by the build instead: a push of a branch other than HEAD, and commit messages, are now checked by `--push`, decision 6.)
4. **Repositories with pre-commit but without `.githooks/`.** `10-machine` switches on `.githooks/` only. *Lean:* wait for such a repository; then `pre-commit install` in a step after the installs.
5. **The look through the code before hooks are switched on** (Q6, second part): to be added to an existing or new issue on `uellue-bot/werkstatt`. *Lean:* the hand-over names it; the principal says whether to open it.

## Not tried

- The CI patch in the container `python:3.15-slim-trixie`: pre-commit's virtual environment uses Python 3.15 there; if PyYAML has no wheel for it, pip builds it, which may fail without a compiler. CI's first run shows it.

## Models

Built by an Opus-class model in the agent machine `werkstatt-dev`; review by an agent that did not write it before the hand-over (`design/plan.md`, section 5).
