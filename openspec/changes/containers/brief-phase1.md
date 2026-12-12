# Mission B, phase 1: research and specification

Read first: `/tmp/claude-20335/-opt-werkstatt-claude-home/bcc1711c-7d22-4638-8884-a5866c7b05ed/scratchpad/brief-common.md`.

Mission: Podman and Docker as backends of devvm beside libvirt, chosen at `create` in devvm and Werkstatt, the same afterwards (`devvm ls -a` lists all machines together with their backend; `ssh`, `push`, `fetch`, `cp`, `setup-dev`, `provision.sh`, `test`, `stop`, `start`, `rm` work); agent machines of Werkstatt may be containers (decided, item 362: the principal accepts the shared kernel and Docker's root daemon; the docs say so); `create --gpu` for Docker and Podman, tested on the principal's host on Monday (NVIDIA RTX 3090, driver 550.163.01, no display, nvidia-container-toolkit with CDI tools installed); for libvirt a plan. Issue: uellue-bot/werkstatt#108; devvm companion uellue-bot/devvm#29.

Worktrees: `/home/dev/devvm/.worktrees/containers` (branch `containers`), `/home/dev/werkstatt/.worktrees/containers` (branch `containers`, from `weekend-round-136`). Work only there. This machine has rootless Podman 5.4, Docker 26 and libvirt with KVM.

## This phase

1. **Research**, written to `/home/dev/werkstatt/.worktrees/containers/design/research/containers-gpu-2026-12.md`, with a source URL and access date per fact:
   - running systemd and sshd in a container under rootless Podman and under Docker (rootful; rootless Docker if relevant): what each needs (`--systemd`, cgroup namespace, tmpfs, capabilities), what breaks; uid mapping for bind mounts (`--userns=keep-id`, Docker's lack of it) so that files in the shared checkout belong to the user on both sides;
   - how devvm reaches a VM today (ssh config, IP from libvirt, `push`/`fetch` over ssh, `cp`, the seed, snapshots) and how each maps to a container: port publishing vs. a container network address, ssh vs. exec;
   - what the Disponent's container in Werkstatt (`enrolment/disponent/`, `bin/werkstatt disponent`) already does that can be reused;
   - GPUs: Docker `--gpus` with nvidia-container-toolkit; Podman with CDI (`nvidia-ctk cdi generate`, `--device nvidia.com/gpu=all`); what LiberTEM-holo's devcontainer does (https://github.com/LiberTEM/LiberTEM-holo/tree/master/.devcontainer, read it); libvirt with VFIO PCI passthrough (what the host must do: IOMMU, binding to vfio-pci, the GPU leaving the host) and with https://github.com/nestrilabs/virtio-nvgpu (read its code and docs carefully as a review: what it is, maturity, licence, what it installs and runs, risks; do not install, build or run it).
2. **An inventory** of the places in devvm that assume libvirt (commands, functions, tests, docs), file and line, as a section of `notes.md`; and in Werkstatt's `bin/werkstatt` and enrolment, where a machine is assumed to be a VM.
3. **The OpenSpec change `containers`** in `/home/dev/werkstatt/.worktrees/containers/openspec/changes/containers/`: proposal, design (numbered decisions with sources; how each devvm command behaves per backend; what is not offered for containers and how devvm says so; the container image devvm builds per short name, with systemd and sshd; Werkstatt's enrolment in a container), specs with scenarios (acceptance examples get IDs in `design/examples.md`; coordinate numbers by taking from E90 upward, since Mission A takes from E76), tasks, a GPU plan for Monday as a runbook the principal can follow step by step on the host (`design/runbooks/gpu-monday.md`), and the libvirt GPU plan with the virtio-nvgpu assessment. Run `openspec validate containers` and `./check.sh --fast`; commit and push.
4. **Post** to uellue-bot/werkstatt#108 one comment: the plan in short, the decisions taken on the principal's leans, and the questions only the principal can answer, each with your lean.

Stop after these four and report. Budget for this phase: about $60 of the mission's $400; stop early if you approach it, and say where you stopped.
