# Proposal: Podman and Docker as backends of devvm, and a host GPU in a machine

## For people

**What it is:** `devvm create --backend podman` or `--backend docker` makes a container instead of a VM. Afterwards it is used as a VM is: `devvm ls -a` lists all machines together with their backend, and `ssh`, `cp`, `push`, `fetch`, `wait`, `setup-dev`, `test --no-reset`, `start`, `stop` and `destroy` work. `werkstatt create --backend` makes an agent machine in a container. `create --gpu` passes the host's NVIDIA GPU into a Podman or Docker container.

**For you:**
- libvirt stays the default; nothing changes unless you choose a backend.
- Inside, a container runs systemd and sshd, and cloud-init provisions it from the same user-data as a VM. Your checkout is a bind mount; files belong to you on both sides.
- Not for containers at first: snapshots, `reset`, `save`, a disk size, Docker inside. devvm says so when asked.
- A container shares the host's kernel, and Docker's daemon runs as root; the docs say so [D 136: 362].
- GPU: Docker with `--gpus all`, Podman with CDI. Tested on your host on Monday with `design/runbooks/gpu-monday.md`. For libvirt: a plan (VFIO passthrough); virtio-nvgpu is not ready for us.

**To decide:** Q1 to Q4 at the end of `design.md`. Q1 matters most: under Docker, systemd needs `CAP_SYS_ADMIN` without AppArmor, more than Docker's root daemon you accepted.

## For agents

Not reviewed by a person. Refs uellue-bot/werkstatt#108, uellue-bot/devvm#29. Sources: round 136 [D 136: 361, 362, 363, 364, 365], the research `design/research/containers-gpu-2026-12.md`, the inventory in `notes.md`. The `--image` interface and the short-name table are Mission A's (`brief-common.md`); this change adds the container column and the OCI reference.

## Why

- The principal: "I'd like to seamlessly use podman and docker as additional backends to libvirt in devvm. A switch specified in `create` for werkstatt and devvm, and after that it works the same" [D 136: 361].
- "an option to pass in a host GPU, like devcontainer allows in LiberTEM-holo … definitely for Docker … if we can do the same with podman and libvirt it would be great" [D 136: 361].
- Agent machines may be containers [D 136: 362].

## What Changes

- devvm (`/home/dev/devvm`, branch `containers`): `create --backend`, `DEVVM_BACKEND`; machine lookup across libvirt, Podman and Docker; a container image built per short name (`container/Containerfile`); the container path of `create`, `ls`, `status`, `ip`, `start`, `stop`, `destroy`, `prune`; refusals for `snapshot`, `reset`, `save`, `test` without `--no-reset`; `create --gpu`; prerequisites per backend; README sections; `design/requirements.md` and `spec.md` items with this change as source; unit tests with stub `podman` and `docker`, e2e tests with real containers.
- Werkstatt: `werkstatt create --backend`; the prerequisite check; `docs/machine.md` and `README.md` on container agent machines; `design/examples.md` E90 to E99; `design/runbooks/gpu-monday.md`.

## Capabilities

### New Capabilities

- `devvm-container-backends`: machines as Podman or Docker containers, the same commands afterwards.
- `devvm-gpu`: a host GPU in a container machine; the libvirt plan.

### Modified Capabilities

- None by delta here. `devvm-agent-machine` gains the container mark through `devvm-container-backends` (requirement "An agent machine in a container").

## Impact

- New optional host dependencies: Podman, Docker, nvidia-container-toolkit (decision 14), flagged in the issue.
- The libvirt path stays as it is; its tests must pass unchanged but for the column BACKEND of `ls`.
- Mission A's devvm branch `distros` lands first; this branch is rebased onto it once it has the table and `--image`.
