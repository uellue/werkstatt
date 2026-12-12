# Tasks of the change containers

## 1. Probes, before the code

- [x] 1.1 systemd, sshd and the uid mapping under rootless Podman and rootful Docker (P-B1 to P-B5). Verified by: the research file, section 1.
- [x] 1.2 The seed copied into a created container before its first start (decision 6), under Podman and Docker; a restart of the machine leaves cloud-init's instance as it was. Verified by: probe P-B7 in `notes.md`: `cloud-init status --wait` exit 0 under both tools, before and after a restart (with `preserve_hostname: true` and no `local-hostname`).
- [x] 1.3 A container's labels cannot be changed after create (`podman container update`, `docker update`). Verified by: neither `--help` names a label option, in `notes.md`.
- [x] 1.4 Every short name of Mission A's table (debian:13, ubuntu:22.04, 24.04, 26.04, rocky:9, rocky:10) built by the Containerfile and made a machine with `devvm create --backend podman|docker --image NAME` (decision 5). Verified by: `scratch/all-images.sh`, logs `scratch/all-images-podman.log` and `-docker.log`, results in `notes.md` (phase 4); unit tests `test_every_short_name_has_a_container_image` and the other tests of the image in `tests/unit/containers.sh`.
- [x] 1.5 A machine without systemd (the main session's probe, item 83): tini as PID 1, sshd, cloud-init's stages from a start script, no added capability, under rootless Podman and Docker. Verified by: P-B7 in `notes.md`.

## 2. devvm, tests first (stub `podman` and `docker` in `tests/unit/`)

Tasks 2.1 to 2.7 are covered by `tests/unit/containers.sh` (31 tests) of devvm's branch `containers`, written before the code: their first run failed 28 of 31 (the 3 that passed did so for the old reasons: a refused create, the old hint without any backend, and no unlabelled container listed); all 31 pass at commit d5e1c50, with the other unit files unchanged but for the column BACKEND (`save.sh`).

- [x] 2.1 `create --backend`, `DEVVM_BACKEND`, the lookup across backends, the name refusal (E94), `ls -a` with BACKEND (E90, E99). Verified by: `test_an_unknown_backend_is_refused`, `test_a_name_of_a_vm_is_refused_for_a_container`, `test_a_name_of_a_container_is_refused_for_a_vm`, `test_a_name_in_*_stops_devvm`, `test_ls_*`.
- [x] 2.2 The container path of `create`: image build, labels, ports, mounts, volumes, resources, seed (decisions 2 to 8). Verified by: `test_create_makes_a_podman_container`, `..._docker_container_without_extra_privileges`, `test_the_image_is_reused`, `test_a_failed_create_removes_its_container`, `test_a_container_has_no_disk_size`; the e2e of 2.9.
- [x] 2.3 `ip`, `status`, `start`, `stop`, `destroy`, `prune` per backend (decision 9). Verified by: `test_ip_ssh_and_git_use_the_published_port`, `test_status_of_a_container`, `test_start_and_stop_a_container`, `test_destroy_removes_the_container_and_its_volumes`, `test_prune_removes_devvm_images_no_container_uses`; the e2e.
- [x] 2.4 Refusals of `snapshot`, `reset`, `save`, `test` without `--no-reset`; Docker's packages left out (E92, E93; decision 10). Verified by: `test_snapshots_reset_and_save_are_refused`, `test_test_without_no_reset_is_refused`, `test_docker_packages_are_left_out_of_a_container`; the e2e.
- [x] 2.5 The agent mark as a label, read at start-up (E95; decision 11). Verified by: `test_the_agent_mark_is_a_label_read_at_start_up`, `test_an_unreadable_label_stops_devvm`; e2e `test_podman_agent_machine`.
- [x] 2.6 `create --gpu` with its prerequisite checks; refused on libvirt (E97 by stub, E98; decision 12). Verified by: `test_gpu_*` (stubs only; the real GPU is task 3.1).
- [x] 2.7 Prerequisites per backend: libvirt's only where libvirt is used (E99). Verified by: `test_ls_on_a_host_without_libvirt`, `test_a_vm_on_a_host_without_libvirt_names_what_is_missing`, `test_a_backend_that_is_not_installed_is_named`; `hints.sh` unchanged and passing.
- [x] 2.8 README (Prerequisites, "Machines in containers", Agent machines with the shared kernel and Docker's root daemon, Developing devvm), `design/requirements.md` F16 and N7, `spec.md` section and open question 11, `defaults.env` (`DEVVM_BACKEND=libvirt`), usage text. Commit 119d586.
- [x] 2.9 e2e: `tests/e2e/containers.sh`, a Podman and a Docker machine through create, wait, ssh, cp, push, fetch, test, stop, start, destroy, and a Podman agent machine, in `werkstatt-dev`. Verified by: `DEVVM_E2E_REQUIRED=1 tests/run.sh all`, output in `notes.md`.

## 3. GPU on the principal's host (Monday)

- [ ] 3.1 The runbook `design/runbooks/gpu-monday.md`, followed by the principal. Verified by: their pasted outputs in the issue (E97). Ready in phase 3: part B with exact commands; the refusals of B4 checked here word for word without a GPU.

## 4. Werkstatt

- [x] 4.1 `werkstatt create --backend`; the prerequisite check (decision 13). Verified by: `tests/test_werkstatt.py`, class `Backend` (7 tests, written first: 10 failures before the code, all pass after).
- [x] 4.2 `docs/machine.md`, `README.md`: container agent machines, the shared kernel, Docker's root daemon [D 136: 362]; also `docs/security.md`. Done.
- [x] 4.3 A full enrolment in a Podman agent machine in `werkstatt-dev` (E96), then in a Docker one. Verified by: `tests/vm/enrolment-container.sh`, logs and outputs in `notes.md`. The first run found that the container's image had no `xz-utils` (Node.js's unpacking failed): added to `enrolment/installs` and to devvm's image. `werkstatt-done` passes all but the two pushes, which need the machine's GitHub token (not given in this machine).

## 5. Hand-over

- [x] 5.1 Review by an agent that did not write the code (beyond a few hundred lines). Verified by: `review-1-devvm.md` (devvm 3e4ecac..119d586), each finding answered there.
- [x] 5.2 devvm's branch rebased onto Mission A's `distros`; `tests/run.sh all` and Werkstatt's `./check.sh` with their outputs. Verified by: `notes.md`, phase 6 (devvm 03abd3f on `distros` fc4821d; Werkstatt on `distros` 1b126cd).
- [x] 5.3 The hand-over: an issue on uellue-bot/werkstatt assigned to the principal with both pull requests' titles and descriptions, linked from #108.
