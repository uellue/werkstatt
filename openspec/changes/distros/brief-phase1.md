# Mission A, phase 1: research and specification

Read first: `/tmp/claude-20335/-opt-werkstatt-claude-home/bcc1711c-7d22-4638-8884-a5866c7b05ed/scratchpad/brief-common.md`.

Mission: every Debian, Ubuntu (LTS; not flavours) and Rocky release in standard support, as host and as guest, for devvm and Werkstatt; host dependencies installed from upstream (gh, Python, Docker CE, Claude Code) as well as from the distribution; CI with a sample of each family and the oldest and newest dependency versions; the guest chosen with `--image`. Issue: uellue-bot/werkstatt#107; devvm companion uellue-bot/devvm#28.

Worktrees: `/home/dev/devvm/.worktrees/distros` (branch `distros`, from devvm `main`), `/home/dev/werkstatt/.worktrees/distros` (branch `distros`, from `weekend-round-136`). Work only there.

## This phase

1. **Research**, written to `/home/dev/werkstatt/.worktrees/distros/design/research/distros-2026-12.md` with a source URL and access date per fact:
   - the releases in standard support on 2026-12-12 and their end dates (Debian, Ubuntu LTS, Rocky);
   - per release: the official cloud image (qcow2) URL pattern, its checksum file, whether it uses cloud-init with NoCloud, its osinfo id (and whether Debian 13's virt-install knows it), quirks (console, display, default user);
   - per release as a host: package names and versions of what devvm needs (QEMU, libvirt, virt-install, virtiofsd, an ISO tool for the seed, ssh, python3-yaml if used) and what Werkstatt's host commands need (`bin/werkstatt`: Python version, gh, git, podman); which are missing or too old, and what upstream offers (EPEL, Docker's repository, GitHub's gh packages, python.org, uv-managed Python);
   - per release as a guest: the packages devvm's cloud-init and `guest/setup-dev.sh` install, and what Werkstatt's enrolment installs (`enrolment/place.d/20-installs` uses apt) and needs (systemd units, paths, Python);
   - the span of versions: the oldest and newest gh, Python, Docker, QEMU and libvirt across the supported set.
2. **An inventory of the Debian assumptions** in both repositories (commands, messages, docs, tests, CI), file and line, as a section of `notes.md`.
3. **The OpenSpec change `distros`** in `/home/dev/werkstatt/.worktrees/distros/openspec/changes/distros/`: proposal, design (numbered decisions, each with its source: round 136 items, a lean, or your proposal), specs per capability with scenarios (the acceptance examples get IDs in `design/examples.md`, next free after E75), tasks ordered so that devvm's `--image` parsing and the short-name table land first (Mission B builds on them), and the CI plan. Run `openspec validate distros` and `./check.sh --fast`; commit and push.
4. **Post** to uellue-bot/werkstatt#107 one comment: the plan in short, the decisions you took on the principal's leans, and the questions only the principal can answer, each with your lean.

Stop after these four and report. Budget for this phase: about $60 of the mission's $400; stop early if you approach it, and say where you stopped.
