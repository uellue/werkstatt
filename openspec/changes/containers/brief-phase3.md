# Mission B, phase 3: Werkstatt on container machines, and the GPU runbook

Read first: `brief-common.md` in this folder, then your own `notes.md`, `design.md`, `tasks.md` and specs here (phases 1 and 2 were yours).

1. Tasks 4.1 to 4.3 in `/home/dev/werkstatt/.worktrees/containers`: `werkstatt create --backend` with its prerequisite check (tests first in `tests/test_werkstatt.py`), `docs/machine.md` and `README.md` (container agent machines; the shared kernel and Docker's root daemon, accepted by the principal [D 136: 362]; no systemd [round 137, items 366 and 367, which the main session records]), and a full enrolment in a Podman agent machine here (E96), then in a Docker one. Read how the enrolment reaches a machine (`bin/werkstatt`, `enrolment/`, `docs/machine.md`) before changing anything.
2. `design/runbooks/gpu-monday.md`, part B: with the code that now exists, exact commands for the principal's host (NVIDIA RTX 3090, driver 550, no display, nvidia-container-toolkit with CDI tools), each step with what it should print, which step changes the host (Q3: the principal runs or skips those), and how to undo it. Check every command you can here without a GPU (`--gpu` prerequisite checks, the refusal paths).
3. A status comment on uellue-bot/werkstatt#108: what works now (with evidence), what waits for Monday, the open questions with leans (Q2 to Q4, `--gpu` with `--from`).

An independent review of devvm's diff `3e4ecac..119d586` is running in parallel (read-only). You may commit further fixes to devvm's `containers` branch that the enrolment needs, with their tests; the review's findings come to you afterwards. Do not rebase onto `distros` yet.

- Edit files with the Edit or Write tool only: no sed, no Python or heredoc replacements, also not on scratch files you will copy into the repository (this slipped twice in phase 2).
- Before the hand-over: Werkstatt's `./check.sh` (whole) and devvm's `DEVVM_E2E_REQUIRED=1 tests/run.sh all` if you changed devvm; last lines in the report and `notes.md`. Put logs in your change folder's scratch, not in the main session's scratchpad.

Budget for this phase: about $100. Stop with a quarter left if you approach it, commit and push what is done, and say where you stopped.
