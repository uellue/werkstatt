# Mission A, phase 2: devvm's `--image`, the table, and the probes

Read first: `brief-common.md` in this folder, then your own `notes.md`, `design.md`, `tasks.md` and specs here. You wrote phase 1; this phase continues it.

1. Task group 1 in `/home/dev/devvm/.worktrees/distros` (branch `distros` of uellue-bot/devvm), tests first: SPEC parsing, the `images` table, `DEVVM_IMAGE=debian:13` as the default with no change for today's users, base images stored by checksum, `tools/image-entry`. Commit and push as soon as group 1 passes `tests/run.sh`, then comment on uellue-bot/devvm#28 that Mission B can rebase onto it (name the commit).
2. Probes P1 to P3: boot the Ubuntu 22.04, 24.04, 26.04, Rocky 9 and 10 cloud images (and Debian 13) with devvm in `werkstatt-dev` under libvirt; Docker CE on Rocky; Rocky as a *host* in a nested VM (`virtqemud`, SELinux, the `qemu` user) as far as nesting allows. Record each in `notes.md` with commands and outputs.
3. Then the rest of `tasks.md` in order, as far as the budget goes: devvm's host side per family, its guest packages per family, Werkstatt's host commands and enrolment per family, the CI matrix (lint and unit in containers of each distribution with oldest and newest gh and Python; e2e on GitHub's Ubuntu runners with one guest per family). The CI workflows can be tried with `act` here; do not push to make CI run.
4. Your questions 1 to 6 on #107: go on with your leans; the principal may answer there or in the session, and I will pass answers on.

Mission B (branch `containers`) adds `oci=` keys to your table and rebases onto your devvm branch; it drops systemd in containers (decided). Do not touch its branches.

- Edit files with the Edit or Write tool, also for appending (no heredoc appends: that slipped in phase 1).
- Name every VM, image and network you create `wk-a-…`; remove them when done. Disk: about 146 GB free; keep base images to what the probes need.
- Before the hand-over of this phase: `DEVVM_E2E_REQUIRED=1 tests/run.sh all` in the devvm worktree and `./check.sh` in Werkstatt's, last lines in the report and `notes.md`.

Budget for this phase: about $150. Stop with a quarter of it left if you approach it, commit and push what is done, and say in the report where you stopped. Report as in the common brief, plus the number of tests and skips.
