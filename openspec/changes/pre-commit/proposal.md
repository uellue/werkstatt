# Checks on each commit with pre-commit: style, compiling, secrets

## For people

Built on the branch `pre-commit`, after the principal's answers on `uellue-bot/werkstatt#87` (2026-12-09, confirmed 2026-12-15). What changes:

- **pre-commit** runs the checks of `.pre-commit-config.yaml` on the staged files before each commit (`.githooks/pre-commit`, switched on with `git config core.hooksPath .githooks` like the `pre-push` hook), and on every tracked file as the first part of `check.sh`. `check.sh` fails, saying what to install, without pre-commit, gitleaks or shellcheck.
- **ruff** checks Python with its default rules; `ruff.toml` leaves out a few, each with its reason. What ruff found was fixed in a commit of its own. The formatter (`ruff format`) is not switched on yet: it comes in a separate commit later (`tasks.md`, 3.1).
- **gitleaks** finds secrets with a known shape in the staged changes and in every commit of the branch; `tools/check_private_data.py` keeps the denylist, private IPv4 addresses and the push check, and gives its token patterns to gitleaks.
- In an **agent machine**, the enrolment installs pre-commit and gitleaks and switches on the hooks of each checkout.

What you must decide: the open questions at the end of `design.md` (above all whether ruff's default rules, broader in ruff 0.17 than in the proposal, stay as built), and the CI workflow change, which the bot's token cannot push: it is handed over as a patch.

What changes for you: a commit can be refused for style, a syntax error or a secret, in a checkout where the hooks are switched on; `check.sh` needs pre-commit and gitleaks, and its first run downloads the hook repositories from GitHub and ruff from PyPI.

## For agents

Not reviewed by a person. `Refs uellue-bot/werkstatt#87`. Piece c of `design/plan.md`, section 3 (`check.sh`), and the step "the repository's `check.sh`" of section 5. Extends the fast check of `uellue-bot/werkstatt#84`, which is merged.

### Why

Werkstatt checked no Python style, and its compile and secret checks were written by hand. The principal's requirements ask for "repo setups that come with good defaults -- .gitignore, pre-commit hooks, ..." (`design/requirements.md`, 3.2.7, round 1) and name "add e.g. a ruff check to pre-commit" as common and benign work (`design/requirements.md`, line of 2026-11-26 on a folder shared with the host). The kaizen standing instructions ask to look for a library before writing a mechanism it implements; `tools/check_private_data.py` was written without that look (`uellue-bot/werkstatt#86`).

### What changes

- `.pre-commit-config.yaml` (new), every hook repository pinned to a commit with its tag as comment; `ruff.toml` and `.gitleaks.toml` (new).
- `.githooks/pre-commit` (new) runs pre-commit; `pre-commit install` refuses to work beside `core.hooksPath`, so one hooks path stays.
- `check.sh` runs `pre-commit run --all-files` first; its compile and shellcheck parts moved into pre-commit.
- `tools/check_compile.py` stays, as a local hook: `check-ast` does not refuse syntax newer than Python 3.9.
- `tools/check_private_data.py` keeps the local denylist, private IPv4 addresses and the push range; `--files` runs gitleaks on each file.
- `enrolment/installs` and `enrolment/place.d/20-installs`: pre-commit and gitleaks. `enrolment/place.d/10-machine`: the hooks of each checkout.
- `tools/install_check_tools.sh` (new), for CI; the workflow change as a patch.
- README "Check", `CLAUDE.md` "Check", `docs/machine.md`.

### Releases, looked up on 2026-12-15

Each at least two weeks old; all new third-party software for this project, authorized by the principal on 2026-12-15.

| Tool | Release | Date | License | Source |
|---|---|---|---|---|
| pre-commit | 4.7.0 | 2026-10-12 | MIT | pypi.org/project/pre-commit; needs Python 3.11 or later |
| ruff, through ruff-pre-commit | v0.17.6, commit `9026c9127e153371d7a78dfcb0c45ae2046a3d10` | 2026-11-19 | MIT | `astral-sh/ruff-pre-commit` tags; v0.17.7 of 2026-12-10 is too new |
| gitleaks | 8.30.1, `gitleaks_8.30.1_linux_x64.tar.gz`, SHA256 `551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb` | 2026-03-21 | MIT | `gitleaks/gitleaks` releases; the sum is the one `gitleaks_8.30.1_checksums.txt` names, and the downloaded archive's |
| pre-commit-hooks | v6.0.0, commit `3e8a8703264a2f4a69428a0aa4dcb512790b2c8c` | 2025-08-09 | MIT | `pre-commit/pre-commit-hooks` tags |

pre-commit pulls its own dependencies from PyPI (cfgv, identify, nodeenv, pyyaml, virtualenv), not pinned by hash.

### Persona and need

The manager (`design/stakeholders.md`), whose agents should catch slips before a push, with tools other projects know. The request named pre-commit; the need is checks on each commit with established tools.

### Premises nobody confirmed

- That ruff 0.17's default rules are what the principal agreed to: the question described them as "pyflakes and part of pycodestyle", which was ruff's default set before; ruff 0.17's is broader (`design.md`, open question 1).
- That agent machines and CI may reach PyPI and GitHub at install and at pre-commit's first run.

### Behaviour towards the user

None at the workstation. In a checkout with the hooks switched on, agents and the principal see refused commits.

### Examples

No example of `design/examples.md` concerns this piece; the scenarios are marked "(assumed)".

### What it guards, and what it does not

Like the `pre-push` hook: a safety net against slips in a checkout where it is switched on, not a barrier; `git commit --no-verify` passes it. The configuration is committed, so a branch can change what runs on the next commit in a checkout that has the hooks switched on (README, "Check."). Pinning hook repositories to commits keeps a moved tag from changing the code. gitleaks scans the history of HEAD, not of every ref a push publishes: a push of a branch other than the one checked out relies on the commit hook having run when its commits were made (`design.md`, open question 3).

### Capabilities

- Modified: `repository-check`, `enrolment-machine-half`.
