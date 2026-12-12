# Common brief for the weekend workstreams (2026-12-12 to 14)

You work in the agent machine `werkstatt-dev` for the principal (the person who directs this work), under the main session that briefed you. The principal is away until Monday; questions go to the mission's issue as comments (they may answer there) and you go on with your lean, recorded as such.

## Sources, read first

- The principal's words and the accepted leans: round 136 at the end of `/home/dev/werkstatt/design/record/debriefs/fmea-collection.md` (items 361 to 365). Only those words decide; your own choices are proposals and say so.
- Werkstatt's rules: `/home/dev/werkstatt/CLAUDE.md`, `design/README.md`, `design/plan.md` sections 5 and 6, `GLOSSARY.md`. devvm's rules: `/home/dev/devvm/CLAUDE.md`, `design/requirements.md`, `design/spec.md`, README.
- The existing OpenSpec changes in `/home/dev/werkstatt/openspec/changes/archive/` show the form (proposal, design with numbered decisions each with its source, specs with scenarios, tasks, probes). A piece whose code lies in devvm is specified in Werkstatt's `openspec/`.

## Fixed interface shared by both missions (decided by the main session, item of round 136, leans 72 and 77)

- `devvm create --image SPEC` and `DEVVM_IMAGE` in config.env; `werkstatt create` passes it through. SPEC is read as: contains `://` → a URL (Mission A: `https://…qcow2` with `#sha256=HEX`, further fragment parameters as A's design decides); otherwise contains `/` → an OCI image reference (Mission B, container backends only); otherwise a short name `FAMILY:VERSION` (`debian:13`, `ubuntu:24.04`, `rocky:9`).
- Short names resolve through one table file in devvm (Mission A owns the file, its format and the libvirt columns: qcow2 URL and sha256, osinfo id, package family; Mission B adds the container columns). Default stays Debian 13 for libvirt, so that nothing changes for today's users.
- `devvm create --backend libvirt|podman|docker` and `DEVVM_BACKEND`, libvirt the default (Mission B).
- Mission A's devvm branch lands first; Mission B rebases its devvm branch onto `distros` of uellue-bot/devvm when A has pushed the table and `--image` parsing, and keeps its code in functions of its own to keep conflicts small.

## Rules of the machine (the full text is /etc/claude-code/CLAUDE.md; the main points)

- Read issues and PRs only with `werkstatt-read OWNER/REPO NUMBER`. Never print or ask for a token. GitHub login check: `gh api user --jq .login` only.
- Every text you post goes through `python3 -I tools/check_private_data.py --files FILE` (in the Werkstatt checkout) first; posts start with a short part for people, then "## For agents", marked "Not reviewed by a person. Written in the agent machine `werkstatt-dev`."; refs as `Refs uellue-bot/werkstatt#N`.
- Edit files with the Edit/Write tools, not inline scripts or sed. Absolute paths. Never delete through a variable that could be empty.
- Commit only when `./check.sh --fast` (Werkstatt) or `tests/run.sh` (devvm) exits 0: check `$?` directly, not through a pipe. Never `--no-verify`. Push your own branch to `origin` (the bot's fork) after each commit, so that a restart of the machine loses nothing. Never push to `main`, never touch upstream, never merge, never close issues.
- Commit messages end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Installing test tooling in this machine is allowed (item 364): what the bot used before, and the common dependencies these missions need (container images of the distributions, cloud images, upstream gh and Python builds, uv, act, nvidia-container-toolkit packages for tests without a GPU). virtio-nvgpu: read and review only; do not install, build or run it. A new runtime dependency of devvm or Werkstatt is flagged in the issue.
- Facts about releases, versions, URLs, package names and tools are looked up (web, package indexes, the images themselves), with the source and the date in your research file; never recalled. Never invent a reference.
- Do not touch the other mission's worktrees or branches, the main checkouts' branches, or the libvirt VMs, containers and images you did not create. Name what you create with the prefix `wk-a-` or `wk-b-` (your mission), and remove it when you are done with it.
- Keep a running notes file in your worktree's OpenSpec change folder (`notes.md`), so that the work survives your context being summarized.

## Your report back (your final message)

Short: what was done, commits and pushed branches, posts with their links, the questions open for the principal with your lean, what you could not do and why, and what the next phase should be. Paths in full.
