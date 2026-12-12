# Tasks of `distros`

Ordered so that devvm's `--image` parsing and the short-name table land first, on branch `distros` of `uellue-bot/devvm`: Mission B (containers as backends) rebases onto it. Tests first, then the code (design/plan.md, section 5). devvm's tasks are committed in `/home/dev/devvm/.worktrees/distros`, each with `tests/run.sh` passing; Werkstatt's in `/home/dev/werkstatt/.worktrees/distros`, each with `./check.sh --fast` passing.

## 1. devvm: `--image`, the table, the default (first; Mission B builds on it)

- [x] 1.1 Tests (`tests/unit/image.sh`): SPEC classification (URL, OCI reference refused on libvirt, short name); the fragment's keys (`sha256`, `family`, `osinfo`) and every refusal before download (E79); the table's format, unknown keys ignored, unknown name refused with the list; every entry's `eol` in the future; old variables refused; `--image` over `DEVVM_IMAGE` over `config.env` over `site.env`. Verified by: they fail before 1.2.
- [x] 1.2 `images` (the table) with `debian:13` (today's pinned build, its sha256 from 1.4), `ubuntu:22.04`, `ubuntu:24.04`, `ubuntu:26.04`, `rocky:9`, `rocky:10`; `DEVVM_IMAGE=debian:13` in `defaults.env`; the old four variables removed; parsing in functions of their own (`image_spec`, `image_entry`) that Mission B can call (decisions 2 to 4).
- [x] 1.3 Base images by checksum, `prune` keeps backing files (decision 6); `tests/unit/create.sh` and the stand-in base images of `from_remote.sh`, `agent_machine.sh` follow. Verified by: the wrong-checksum test (E78).
- [x] 1.4 `tools/image-entry` (decision 5) and its test with a local HTTPS stand-in or a file served by a fake `curl`.
- [x] 1.5 Push `distros` to `origin`; note on uellue-bot/devvm#28 that Mission B can rebase.

## 2. devvm: guests of each family

- [x] 2.1 Probes P1 and P2 (`design.md`) in `werkstatt-dev`; outcomes in `probes.md`.
- [x] 2.2 Tests (`tests/unit/cloud_init.sh`): `@docker` per family, `yum_repos` for Docker CE on `el`, the admin group per family, `DEVVM_PACKAGES` without `@docker`.
- [x] 2.3 cloud-init per family (decisions 8, 9); osinfo fallback (decision 7) with its test (E81).
- [x] 2.4 `guest/setup-dev.sh` by `/etc/os-release`: apt or dnf, EPEL and CRB, the missing-tool line on Rocky 10 (decisions 10, 11); `tests/e2e/lifecycle.sh` checks tools per family.

## 3. devvm: hosts of each family

- [x] 3.1 Tests (`tests/unit/hints.sh`, `setup.sh`): install lines per host family from a stand-in `/etc/os-release`, the QEMU user, the SELinux lines (E80).
- [x] 3.2 The code (decision 12).
- [x] 3.3 Probe P3: devvm on nested Rocky 9 and Rocky 10 hosts (Rocky 10: Docker's forward policy, see `notes.md`, phase 3), and on Ubuntu 22.04 (only unit tests in a container; with VMs not done); outcomes in `notes.md`.

## 4. devvm: text

- [x] 4.1 README (guests, `--image`, the table, hosts and their limits), `design/requirements.md` (operating conditions, N7, the principal's request as its source), `design/spec.md` (create's steps 3 and 6).

## 5. Werkstatt

- [x] 5.1 Tests (`tests/test_werkstatt.py`): `create --image` passed to devvm (E82); install lines per host family and the gh minimum (E83).
- [x] 5.2 `bin/werkstatt` (decisions 12, 13, 15).
- [x] 5.3 Tests (`tests/test_installs.py`, `tests/test_done.py`): the `dnf=` and `gh=` lines, the family from a stand-in `/etc/os-release`.
- [x] 5.4 `enrolment/installs`, `enrolment/place.d/20-installs`, `enrolment/enrol` (decisions 10, 11, 14).
- [x] 5.5 Python 3.9 as the minimum: a check that every Python file parses with 3.9 (decision 13).
- [x] 5.6 Text (the scenario of `werkstatt-commands` still at archive time): README, `docs/machine.md`, `docs/security.md` (the new package sources), `docs/setup.md`; `design.md` a line with [D 136: 361]; `design/requirements.md` the request; the scenario "init checks every dependency first" of `werkstatt-commands` brought in line at archive time.

## 6. CI (decision 16)

- [x] 6.1 (written as `ci/devvm-tests.yml`, for the principal to put in place; the e2e job on `ubuntu-22.04` left out, `act` not installed: see `notes.md`) devvm `tests.yml`: `lint-unit` as a matrix of container jobs (`debian:13`, `ubuntu:22.04`, `ubuntu:26.04`, `rockylinux/rockylinux:9`, `rockylinux/rockylinux:10`); `e2e` as a matrix of guests (`debian:13`, `ubuntu:24.04`, `rocky:9`) on `ubuntu-26.04` and `debian:13` on `ubuntu-22.04`. Tried with `act` where it can (README: it cannot run e2e).
- [x] 6.2 (written as `ci/werkstatt-check.yml`; the newest Python from python.org's image instead of uv, no gh: Werkstatt's tests use stand-ins; see `notes.md`) Werkstatt `check.yml`: a matrix of the same containers with the distributions' python3, plus Python 3.9 and the newest by uv, and gh at the minimum and the newest.

## 7. Review and hand-over

- [x] 7.1 (phase 4: `notes.md`, "Whole checks") The whole `DEVVM_E2E_REQUIRED=1 tests/run.sh all` in devvm and `./check.sh` in Werkstatt, with their output.
- [x] 7.2 Review by an agent that did not write it (more than a few hundred lines): `review-1.md`, each finding answered and fixed in phase 4; real agent-machine enrolments on rocky:9 and ubuntu:24.04 (`tests/vm/enrolment-image.sh`, `notes.md`).
- [x] 7.3 Hallway test: a fresh agent follows devvm's README on an Ubuntu 24.04 and a Rocky 9 nested host. Record `design/hallway/2026-12-12-distros.md`; its eight bugs fixed in devvm `cb7f016` (phase 5) and checked on nested Ubuntu 24.04 and Rocky 9 workstations.
- [x] 7.4 (phase 6: an issue of its own on uellue-bot/werkstatt, "Hand-over: more distributions as host and guest (devvm and Werkstatt)", assigned to the principal, with both pull requests to open; linked from #107) Hand-over on uellue-bot/werkstatt#107: the leans taken, the principal's answers and where they went, the new dependencies flagged.
