# Notes of Mission B (containers), running

Not reviewed by a person. Written in the agent machine `werkstatt-dev`. Refs uellue-bot/werkstatt#108, uellue-bot/devvm#29.

The brief of this phase is `brief-phase1.md` beside this file, with `brief-common.md`. The research is in `design/research/containers-gpu-2026-12.md`.

## Log

- 2026-12-12, phase 1. Sub-agents could not be started in this run (the permission classifier denied the Agent tool), so the web research was done in this session with WebFetch and WebSearch. `curl` to api.github.com was denied the same way; GitHub pages and raw files were read with WebFetch.
- Probes in `werkstatt-dev` (rootless Podman 5.4.2, Docker 26.1.5, cgroup v2), all `wk-b-` containers and images removed afterwards. Results in the research file, section 1 (P-B1 to P-B6).
- I read the mission's `rm` as devvm's `destroy`: devvm has no `rm` command.
- Phase 1 posted to #108: https://github.com/uellue-bot/werkstatt/issues/108#issuecomment-7646995816 (plan, decisions on the leans, Q1 to Q4). Next: probes 1.2 to 1.4, then devvm's code.
- 2026-12-12, phase 2 (brief `brief-phase2.md`). Course correction from the main session at 07:14 UTC: the principal asked about Q1 "is it necessary to run systemd? What about e.g. containerd?"; until their answer: (1) do not build Docker's systemd privilege (SYS_ADMIN, cgroupns, apparmor); (2) go on with what holds either way (create --backend, DEVVM_BACKEND, lookup, labels, ports, mounts, ls -a, refusals, prerequisite checks); (3) probe a machine without systemd under rootless Podman and Docker: `--init` as PID 1 running `sshd -D`, cloud-init's stages run once by an entrypoint, no added capability; record user, packages, host key, runcmd, `cloud-init status`, restart; note what in devvm's create path needs systemd.
- Then (main session, same morning): the principal decided item 83, "yes I'd say so": no systemd in containers, Podman and Docker alike; no added capabilities. PID 1 is the runtime's `--init` running `sshd -D`; cloud-init's stages once from a start script (if the probe says it does not hold: provisioning over ssh, my call, recorded as a decision). "containerd" meant supervisord: not now, only if a second long-running service is needed. Docker agent machines no longer wait for Q1: built like Podman's. Q1 answered: round 137, items 366 and 367 (the main session records them). Update design.md, specs, README.
- Probes P-B7, 1.2, 1.3, 1.4 (Debian only): section "Probes of phase 2" below.
- Unit tests first: `tests/unit/containers.sh` (31 tests); first run 3 passed, 28 failed. After the code, all 31 pass; `tests/run.sh` (private, lint, unit) exit 0. Two existing tests changed only for the column BACKEND (`tests/unit/save.sh`, `tests/e2e/lifecycle.sh`). `tests/lib.sh` now defines `podman` and `docker` as not installed (exit 127) in every test, so no unit test reaches the host's tools.
- My choices, not the principal's: `tini` from the image instead of `--init` (no `catatonit` on hosts); the `bootcmd` that removes Podman's `/etc/passwd` entry; `preserve_hostname: true`; a tool installed but not answering is skipped (named by `ls`), not a stop; `create --from` records the backend in the definition's `source` so that a remote's `.devvm/` cannot choose it; Docker's agent machines built as Podman's (allowed by round 137); `--gpu` not offered through `create --from` (no case yet).
- Names: devvm's e2e tests name their machines `devvm-e2e-…`, as the existing libvirt e2e does, and remove them; the brief's `wk-b-` prefix holds for what I made by hand (probes).
- Whole check at 119d586, `DEVVM_E2E_REQUIRED=1 tests/run.sh all` in `/home/dev/devvm/.worktrees/containers`: private data ok, shellcheck (34 files) ok, unit `containers.sh: 31 passed, 0 failed, 0 skipped` and every other unit file 0 failed, 0 skipped; e2e `containers.sh: 3 passed, 0 failed, 0 skipped`, `lifecycle.sh: 3 passed, 0 failed, 0 skipped`; last lines `All passed`, exit 0. In all: 462 tests passed, 0 failed, 0 skipped. Local differences from CI: the user is in the groups libvirt and docker, Podman is rootless with subuid entries; whether CI's e2e runner has Podman and Docker is not verified (the e2e job sets `DEVVM_E2E_REQUIRED=1`, so a missing tool would fail it).
- Clean-up afterwards: no container, volume or image of mine left in Podman or Docker (`wk-b-probe`, `localhost/devvm-debian-13:b954985a75dc` and Docker's `debian:13`, which I pulled, removed; Docker's build cache pruned, 1.8 GB, Docker had no other images). Mission A's `wk-a-` VMs untouched.
- devvm commits on `containers` of uellue-bot/devvm: d5e1c50 (code and tests), 119d586 (README, requirements, spec, usage, defaults.env). Not done in this phase: the review by an agent that did not write the code (task 5.1; sub-agents are refused in this run), the rebase onto `distros`, Werkstatt's tasks 4.x.

- 2026-12-12, phase 3 (brief `brief-phase3.md`). Logs in this folder's `scratch/` (ignored by git through `.git/info/exclude`).
  - Werkstatt 239181c: `werkstatt create --backend libvirt|podman|docker` (tests first: class `Backend` of `tests/test_werkstatt.py`, 7 tests, 10 failures before the code); README, `docs/machine.md`, `docs/security.md`; `tests/vm/enrolment-container.sh`; `enrolment/installs` gets `xz-utils`.
  - My choices, not the principal's: the check of `--backend podman|docker` runs before any step on GitHub (tool on PATH, `TOOL ps -q`, `devvm ls -a` with BACKEND); without `--backend` werkstatt passes none (devvm's default); `xz-utils` in the enrolment's own list (it relies on it) and in devvm's image (devvm's `setup-dev` relies on it too), with `curl`.
  - E96 trial, first run (Podman, Werkstatt 1015304): the enrolment stopped at 20-installs, `tar (child): xz: Cannot exec`. After the fix (Werkstatt 239181c, devvm 119d586) both Podman and Docker: create, setup-dev with the whole enrolment, record, key, instruction text, commands, PID 1 `tini`, `werkstatt-claude --version` all PASSED; `werkstatt-done` passed every line but the two pushes ("no GitHub token yet"), as expected without the machine's token (the trial script's filter wrongly counted the summary line; fixed).
  - E96 trial again with devvm dbda42e (= 2334129 but for the workflow file) (Docker on its own network): `tests/vm/enrolment-container.sh` "The trial PASSED" for Podman (`IP: 127.0.0.1:41633`) and Docker (`IP: <its network's address>:22`), logs `scratch/enrolment-container-*-20261212T0817*.log` and `T0818*`; machines destroyed by the script.
  - Podman `--gpu` with a stand-in CDI specification (`nvidia.com/gpu=all`, no device, put in `/var/run/cdi/wk-b-fake.yaml` and removed after): create resolved it, status `GPU: all`; machine destroyed.
  - Main session, mid-phase: the review `review-1-devvm.md`; findings 1 and 3 to 7 to fix, finding 2 then answered by the principal (item 90, "yes, go with your lean"). Answers are under each finding there. devvm 9588e10 (finding 1), 2334129 (2 to 7; first committed as dbda42e with the CI workflow change, which GitHub refused for the bot's token without the `workflow` scope; the workflow change is now `devvm-ci-containers.patch` beside this file, the rest unchanged).
  - Whole check of devvm at dbda42e (2334129 differs only by the workflow file): `DEVVM_E2E_REQUIRED=1 tests/run.sh all` in `/home/dev/devvm/.worktrees/containers`: private data ok, shellcheck ok, every unit file 0 failed, 0 skipped (containers.sh 37, devvm_start.sh 3), e2e `containers.sh: 4 passed, 0 failed, 0 skipped`, `lifecycle.sh: 3 passed, 0 failed, 0 skipped`, last line `All passed`, exit 0; 475 tests passed in all. Log `scratch/devvm-all-1.log`. Local differences from CI as in phase 2.
  - Werkstatt's whole `./check.sh` at 51568da: `Ran 930 tests`, `check.sh: all parts passed`, 0 skipped.
  - Status comment of phase 3: https://github.com/uellue-bot/werkstatt/issues/108#issuecomment-7648218580 (Q2 to Q6).
  - Clean-up: devvm's images `localhost/devvm-debian-13:*` (three hashes) removed from Podman and Docker; no `wk-b-` container, network or CDI file left. Kept as test tooling: nvidia-container-toolkit 1.20.2 and its apt source; the base images `docker.io/library/debian:13`. The reviewer's `wk-rb-` and Mission A's `wk-a-` items untouched.
  - Next phase: the rebase onto `distros` when Mission A has pushed the table and `--image` (task 5.2, 1.4); Monday: the runbook with the principal; Q2 to Q6 open.
  - Finding 1, deviation from the review's fix: a tool that does not answer at start-up is left out for the run instead of stopping devvm, so that a host with Docker and a user outside the group `docker` keeps its VMs; one that answered and fails later stops devvm.
  - Finding 3: cloud-init writes a module's semaphore before running it, so a provisioning cut off by a stop is not repeated; status then reports a recoverable error ("Unexpected start time found for Final Stage"), `wait` returns with it, and `devvm-start` writes a line saying so into the output log (reproduced by hand with `wk-b-prov`, removed).
  - Finding 2 probe: `scratch/probe-f2.sh` and `.log`; results in `review-1-devvm.md`.
  - GPU: nvidia-container-toolkit 1.20.2 installed in this machine from NVIDIA's apt repository (key at `/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg`, list `/etc/apt/sources.list.d/nvidia-container-toolkit.list`); `nvidia-ctk cdi list` prints devices on stdout and its info line on stderr; devvm's three `--gpu` refusals checked word for word (runbook B4). NVIDIA's install guide and CDI page read 2026-12-12 (toolkit version 1.20.2-1 named there; CDI spec path `/var/run/cdi/nvidia.yaml`; the refresh service regenerates it).

## Probes of phase 2 (2026-12-12, `werkstatt-dev`: rootless Podman 5.4.2, Docker 26.1.5)

Scripts and logs: the session's scratchpad (`nosd/probe.sh`, `probe-podman.log`, `probe-docker.log`); the image is devvm's `container/Containerfile` and `container/devvm-start` as committed. All `wk-b-` containers and images removed afterwards.

- **P-B7, no systemd (the main session's probe, item 83):** image from `debian:13` with `tini openssh-server sudo cloud-init iproute2 ca-certificates`, `ENTRYPOINT ["/usr/bin/tini", "--"]`, `CMD ["/usr/local/sbin/devvm-start"]`. The start script runs `cloud-init init --local` and `cloud-init init` before sshd, `modules --mode=config` and `--mode=final` in the background, then `exec sshd -D -e`. No added capability, no cgroup option. Podman: `--userns=keep-id --user 0:0`; Docker: no extra option. Both: `ps` shows PID 1 `tini`, PID 7 `sshd`; ssh up after 2 s; `cloud-init status --wait` exit 0, `status: done`, `extended_status: done`, `boot_status_code: enabled-by-sysvinit`, `DataSourceNoCloud [seed=/var/lib/cloud/seed/nocloud]`; user `dev` uid 20335, groups dev(1001), adm, sudo, docker; `sudo -n true` works; `packages: [git]` installed; `runcmd` ran; the host key from the seed accepted with `StrictHostKeyChecking=yes`; a file written in the bind-mounted share is 20335:1001 on the host. After 7 to 8 s all done.
  - Restart (`stop`, `start`): stop took under 1 s (tini forwards SIGTERM to sshd); after start, sshd only, `cloud-init status --wait` exit 0 at once, `status: done` (state kept in the container's file system). Podman kept the port, Docker gave a new one (32770, then 32771): devvm reads the port at every connection.
  - Three findings that shaped the code: (1) Podman's `--init` needs `catatonit` on the host, which this machine lacks (`exec: "catatonit": executable file not found`); Debian's `tini` in the image does the same for both tools without a host package. (2) `podman create` has no `--passwd` (only `podman run` has it, 5.4.2's `--help`), and Podman then writes `dev:!*:20335:1001::/:/bin/sh` into `/etc/passwd`, so cloud-init skipped the user (home `/`, keys in `/.ssh`, no sudo). Fixed by a first `bootcmd` line that removes a `dev` entry whose home is `/`. (3) The hostname: with `local-hostname` in meta-data, cloud-init reported "Failed to non-persistently adjust the system hostname" (exit 2) even with `preserve_hostname: true`; without `local-hostname` and `hostname:`, exit 0. The tool sets the hostname (`--hostname`).
  - What needs systemd in devvm's create path: `systemctl daemon-reload` in the generated setup.sh (after the fstab mounts; a container gets neither), and `systemctl enable --now docker` in runcmd (guarded by `command -v docker`; a container gets no Docker packages, decision 10). Nothing else: `wait` uses `cloud-init status --wait`, which works as shown.
- **1.2, the seed copied into a created container** (`podman cp` / `docker cp` of the folder's contents to `/var/lib/cloud/seed/nocloud/`, which the image creates; before that, `podman cp` failed: "could not be found on container"): taken by NoCloud on the first start, under both tools, see P-B7. The start script deletes `user-data` (it holds the private host key) once the init stages have installed the key; `docker cp` keeps the host user's uid on the copied files.
- **1.3, labels after create:** neither `podman container update --help` nor `docker container update --help` names a label option (output: "(no label option in … --help)"); labels are fixed at create.
- **1.4:** Debian 13 built by `container/Containerfile` with both tools and provisioned as above. Ubuntu and Rocky are left to Mission A's short-name table (brief of phase 2); without systemd, `systemctl is-system-running` no longer applies.

## Inventory: where devvm assumes libvirt

At commit 3e4ecac of `/home/dev/devvm/.worktrees/containers` (file `devvm`, 3790 lines; line numbers of that commit).

### Prerequisites and start-up

- 44-75 `missing_packages`, `prerequisites_missing`, `prerequisites_hint`: virsh, virt-install, qemu-img and the group libvirt are required for every command that uses libvirt; `ls -a` checks them first. A container-only host has none of them.
- 29-40 `in_libvirt_group`, `libvirt_group_hint`.
- 104-143 `META_URI`, `vm_mark`: whether a machine is an agent machine is read from libvirt's metadata of the domain (`virsh metadata`), at start-up, before any project file.
- 832-860: `LIBVIRT_DEFAULT_URI`, `VIRSH_DEFAULT_CONNECT_URI` unset; `DISK=$POOL/$NAME.qcow2`, `BASE_DIR`, `HOSTKEY`, `KNOWN_HOSTS`; `SSH_OPTS` (`HostKeyAlias` keeps known_hosts independent of the address, which suits a container's `127.0.0.1:PORT`).
- `defaults.env`: `DEVVM_LIBVIRT_URI`, `DEVVM_NETWORK`, `DEVVM_IMAGE_*`, `DEVVM_OS_VARIANT` (Mission A replaces the image lines with `--image`).

### Lookup, state, address

- 975-990 `vm_exists`, `require_vm`: `virsh list --all --name`.
- 1069-1072 `vm_ip`: `virsh domifaddr --source lease`.
- 1076-1091 `has_managed_save`, `vm_state`: `virsh dominfo`, `virsh domstate`; states `running`, `paused`, `shut off`, `saved`.
- 1093-1120 `require_ip`: the state words and `/var/log/libvirt/qemu/NAME.log` in its message.
- 1212-1248 `vm_ssh`, `vm_run`, `vm_git`: ssh to `USER@IP` with `SSH_OPTS`; no port. Everything else (wait, cp, push, fetch, test, setup-dev, add-work, status's reads in the guest) goes through these three.
- 3031, 3055 `cmd_push`, `cmd_fetch`: `USER@IP:REPO` through `vm_git`.

### Create

- 1296-1440 `add_fs`, `plan_mounts`, `print_shares`, `vm_shares`, `missing_shares`, `check_shares`: shares are virtiofs tags; `vm_shares` reads `virsh dumpxml`.
- 1442-1545 `guest_setup_script`, `mount_fs`, `mount_vol`, `user_data_extra`: the guest mounts virtiofs tags and volume folders itself (cloud-init `mounts`/`runcmd`).
- 1546-1555 `vm_workspace`, `vm_workspace_host`: the workspace is kept in libvirt metadata.
- 1605-1635 `ensure_network`: `virsh net-info`, `net-start`.
- 2139-2200 `write_mark`, `create_cleanup`, `remove_unmarked_vm`: `virsh metadata --set`, `destroy`, `undefine --remove-all-storage`.
- 2216-2396 `cmd_create`: `virsh dominfo` (exists?), virtiofsd check, base image download and sha512, `qemu-img create` overlay, cloud-init seed rendered into a temporary folder, `virt-install`, workspace metadata, `require_ip`, `cmd_wait`, clone for `--from`, `cmd_snapshot clean`.
- 1829-2010 `create_from_remote`: `virsh list`, `virsh dominfo`.

### Wait, snapshots, lifecycle

- 2398-2456 `probe_ssh`, `cmd_wait`: `virsh domstate` in the probe; `cloud-init status --wait` in the guest (exit 2, "recoverable errors", counts as failure).
- 2461-2467 `eject_cdroms`.
- 2469-2560 `snapshot_exists`, `list_snapshots`, `cmd_snapshot`: `virsh snapshot-*`.
- 2679-2706 `cmd_reset`: `managedsave-remove`, `snapshot-revert`.
- 2712-2783 `cmd_status`: `virsh dominfo`, snapshot list, disk size from the qcow2.
- 2784-2813 `cmd_destroy`: `virsh destroy`, `undefine --managed-save --snapshots-metadata --remove-all-storage`.
- 2814-2841 `cmd_start`: `virsh resume`, `virsh start`.
- 2857-2872 `cmd_save`: `virsh managedsave`.
- 2873-2897 `cmd_stop`: `virsh shutdown`, polls `domstate`.
- 2933-2962 `cmd_ls`: `virsh list --all --name`, the qcow2's size, snapshots.
- 2964-2989 `cmd_prune`: qcow2 base images only.
- 3449-3504 `cmd_test`: resets to a snapshot unless `--no-reset`; already refuses the reset for a machine made from a remote, with a hint (the pattern to reuse).

### Texts

- 874-968 `usage`: "VM" throughout, "virsh's details" in `status -v`.
- `README.md`: Prerequisites (21), Shared folders (149, virtiofs), Long-lived VMs (241), Agent machines (495), Developing devvm (806); 48 lines name libvirt, virsh, virtiofs or snapshots.
- `cloud-init/user-data.tmpl`: `hostname:` (fails in a container, probe P-B4), `groups: [docker]`, packages with `docker.io`.

### Tests

Unit tests stub `virsh` (count of lines naming virsh or libvirt): agent_machine.sh 137, hints.sh 17, from_remote.sh 14, use.sh 13, create.sh 12, cli.sh 11, ssh_options.sh 11, save.sh 8, snapshots.sh 7, enrolment.sh 4, cp.sh 4, ssh_probe.sh 4, mounts.sh 3, unpushed.sh 3, test_command.sh 2, add_work.sh, push_fetch.sh, install.sh, settings.sh 1 each. `tests/e2e/lifecycle.sh` 28 (real VMs).

## Inventory: where Werkstatt assumes a VM

At commit 10fbad2 of `/home/dev/werkstatt/.worktrees/containers`.

- `bin/werkstatt` reaches a machine only through devvm: `create --agent --from` (line 1481), `add-work` (1493), `setup-dev` with the enrolment (1536), `ssh` (1545, 1561, 1807), `status` parsed for the definition and enrolment (1325-1347, 1721-1740). No virsh call. Changes needed: pass `--backend` (and `--image`) to `devvm create`; the prerequisite check (686-715) runs `devvm ls -a`, which today fails without libvirt.
- Help texts (lines 11, 42-43, 78, 88, 99, 106) say "VM" and "machine"; 688-689 name libvirt and the group libvirt as devvm's prerequisites.
- `enrolment/place.d/*`: no systemctl, docker, reboot or KVM call outside the Disponent's folder (grep for `systemctl|docker|reboot|loginctl|/dev/kvm`). The enrolment runs over `devvm ssh` and needs bash, python3, git, gh, sudo: present in the container image (to be confirmed in phase 2 with a full enrolment).
- `enrolment/disponent/` and `bin/werkstatt disponent` (2044-2180): the Disponent's container. Reusable ideas: rootless Podman, image built from the checkout, the `podman()` wrapper with its error messages, `--cap-drop=all` and `no-new-privileges` (not possible for a systemd machine, see the research), a named volume for state.
- Docs: `README.md` and `docs/machine.md` speak of the agent machine as a VM; the shared kernel and Docker's root daemon must be said there (item 362).
