# Tasks

## 1. Measure

- [x] 1.1 ruff 0.17.6 (lint, defaults) and gitleaks 8.30.1 on Werkstatt: 378 ruff findings, two gitleaks matches of `generic-api-key`, both harmless; then the narrow set the principal chose (`E4`, `E7`, `E9`, `F`): 32 findings (`E741` 21, `E702` 7, `E701` 2, `E731` 2), all fixed (`design.md`, "ruff's findings")
- [x] 1.2 The tracked Python scripts without `.py`: `identify` classifies each as `python` (52 files in all)
- [ ] 1.3 Time `pre-commit run --all-files` on GitHub's runner (in the build machine: about 2 s once the hook repositories are cached)

## 2. Build

- [x] 2.1 Spec deltas: `repository-check` (the hooks, `check.sh`'s first part, secrets to gitleaks), `enrolment-machine-half` (installs, hooks)
- [x] 2.2 Tests first: a staged token is refused, a syntax error is refused, a token committed past the hook is found, `check.sh` fails without pre-commit or gitleaks (`tests/test_pre_commit.py`); the private-data check leaves tokens to gitleaks and `--files` asks gitleaks (`tests/test_check_private_data.py`); installs and hooks of the enrolment (`tests/test_installs.py`, `tests/test_enrol.py`); `tools/install_check_tools.sh` (`tests/test_install_check_tools.py`, written with the script)
- [x] 2.3 `.pre-commit-config.yaml`, pinned to commits; `ruff.toml`; `.gitleaks.toml`; `.githooks/pre-commit`; `check.sh`; `enrolment/installs` (Q2, Q6)
- [x] 2.4 README "Check.", `CLAUDE.md` "Check", `docs/machine.md`
- [x] 2.5 Tried by hand on Debian 13: the gitleaks install of `20-installs` (download, checksum, `~/.local/bin`) and its pre-commit install, outside the machine half; `tools/install_check_tools.sh` into a scratch folder
- [ ] 2.6 The CI workflow: the patch applied by the principal; CI's run on the pull request is its trial (`act` was not available)
- [ ] 2.7 The enrolment in an agent machine of each family (Rocky 9 and Ubuntu 22.04 above all: the newer Python), in a nested VM
- [x] 2.8 Review by an agent that did not write it (`design.md`, "The review of the build")
- [ ] 2.9 Hallway test

## 3. Later

- [x] 3.1 The formatter (Q4), as the last commit, after the two open pull requests it would conflict with are merged: add the hook `ruff-format` of ruff-pre-commit to `.pre-commit-config.yaml`, run `pre-commit run ruff-format --all-files` once and commit the rewrite on its own; measure the changed lines first (`ruff format --diff`). Whether it derails agents is observed in an issue on `uellue-bot/skills`. Done 2026-12-15 with `line-length = 110` (measured: ruff's 88 would change about 10,900 lines, 110 about 6,300; the principal: "line length 110 sounds about right"); 46 files rewritten; `.git-blame-ignore-revs` names the rewrite; watched in uellue-bot/skills#38.
