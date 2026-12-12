# Tasks of the change containers

## 1. Probes, before the code

- [x] 1.1 systemd, sshd and the uid mapping under rootless Podman and rootful Docker (P-B1 to P-B5). Verified by: the research file, section 1.
- [ ] 1.2 The seed copied into a created container before its first start (decision 6), under Podman and Docker; a restart of the machine leaves cloud-init's instance as it was. Verified by: `cloud-init status` exit 0 with the image's `iproute2` and no `hostname:`.
- [ ] 1.3 A container's labels cannot be changed after create (`podman container update`, `docker update`). Verified by: their output, in `notes.md`.
- [ ] 1.4 Debian 13, Ubuntu 24.04 and Rocky 9 images built by the Containerfile (decision 5), each reaching `systemctl is-system-running` = running. Verified by: the outputs in `notes.md`.

## 2. devvm, tests first (stub `podman` and `docker` in `tests/unit/`)

- [ ] 2.1 `create --backend`, `DEVVM_BACKEND`, the lookup across backends, the name refusal (E94), `ls -a` with BACKEND (E90, E99). Verified by: the tests fail before the code.
- [ ] 2.2 The container path of `create`: image build, labels, ports, mounts, volumes, resources, seed (decisions 2 to 8).
- [ ] 2.3 `ip`, `status`, `start`, `stop`, `destroy`, `prune` per backend (decision 9).
- [ ] 2.4 Refusals of `snapshot`, `reset`, `save`, `test` without `--no-reset`; Docker's packages left out (E92, E93; decision 10).
- [ ] 2.5 The agent mark as a label, read at start-up (E95; decision 11).
- [ ] 2.6 `create --gpu` with its prerequisite checks; refused on libvirt (E97 by stub, E98; decision 12).
- [ ] 2.7 Prerequisites per backend: libvirt's only where libvirt is used (E99).
- [ ] 2.8 README (Prerequisites, Usage, Shared folders, Agent machines with the shared kernel and Docker's root daemon), `design/requirements.md` and `spec.md` items, `defaults.env`.
- [ ] 2.9 e2e: a Podman and a Docker machine through create, wait, ssh, cp, push, fetch, stop, start, destroy, in `werkstatt-dev`. Verified by: `DEVVM_E2E_REQUIRED=1 tests/run.sh all`.

## 3. GPU on the principal's host (Monday)

- [ ] 3.1 The runbook `design/runbooks/gpu-monday.md`, followed by the principal. Verified by: their pasted outputs in the issue (E97).

## 4. Werkstatt

- [ ] 4.1 `werkstatt create --backend`; the prerequisite check (decision 13). Tests in `tests/test_werkstatt.py` first.
- [ ] 4.2 `docs/machine.md`, `README.md`: container agent machines, the shared kernel, Docker's root daemon [D 136: 362].
- [ ] 4.3 A full enrolment in a Podman agent machine in `werkstatt-dev` (E96).

## 5. Hand-over

- [ ] 5.1 Review by an agent that did not write the code (beyond a few hundred lines).
- [ ] 5.2 devvm's branch rebased onto Mission A's `distros`; `tests/run.sh all` and Werkstatt's `./check.sh` with their outputs.
