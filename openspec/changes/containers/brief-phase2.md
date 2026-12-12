# Mission B, phase 2: devvm's container backends, tests first

Read first: `brief-common.md` in this folder, then your own `notes.md`, `design.md`, `tasks.md` and specs here. You wrote phase 1; this phase continues it.

Do tasks 1.2 to 1.4 (probes) and 2.1 to 2.9 (devvm) of `tasks.md`, in `/home/dev/devvm/.worktrees/containers` (branch `containers` of uellue-bot/devvm), tests first, Podman before Docker. Tick each task in `tasks.md` with what verified it, and commit and push Werkstatt's change folder along with devvm's commits.

- Q1 (Docker and systemd): go ahead with your lean for ordinary machines (`--cgroupns=private --cap-add=SYS_ADMIN --security-opt apparmor=unconfined`); say in devvm's README what it widens. Docker *agent* machines wait for the principal's answer; devvm refuses `--agent` with Docker until then, with a message naming the question. Q2 to Q4: your leans.
- Mission A works in parallel on `distros` (the short-name table and `--image` in devvm). Do not rebase yet; keep your code in functions of its own so the later rebase is small. Where you need a container image per short name, support `debian:13` now and leave the other families to the table.
- devvm is one Bash script; follow its style, `tests/lint.sh` and its test helpers. A change to the script gets tests in `tests/unit/` (stubs of `podman` and `docker`) and the e2e in `tests/e2e/`.
- Edit files with the Edit or Write tool, also for appending to a file (no heredoc appends). Sub-agents and calls to api.github.com were refused to you in phase 1; do not look for other ways to them.
- Before the hand-over of this phase: `DEVVM_E2E_REQUIRED=1 tests/run.sh all` in the devvm worktree, with its last lines in your report and `notes.md`.
- Remove every `wk-b-` container, image, volume and network you made when you are done.

Budget for this phase: about $120. Stop with a quarter of it left if you approach it, commit and push what is done, and say in the report where you stopped. Your report: as in the common brief, plus the number of tests and skips.
