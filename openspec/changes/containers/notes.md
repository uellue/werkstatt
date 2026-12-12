# Notes of Mission B (containers), running

Not reviewed by a person. Written in the agent machine `werkstatt-dev`. Refs uellue-bot/werkstatt#108, uellue-bot/devvm#29.

The brief of this phase is `brief-phase1.md` beside this file, with `brief-common.md`. The research is in `design/research/containers-gpu-2026-12.md`.

## Log

- 2026-12-12, phase 1. Sub-agents could not be started in this run (the permission classifier denied the Agent tool), so the web research was done in this session with WebFetch and WebSearch. `curl` to api.github.com was denied the same way; GitHub pages and raw files were read with WebFetch.
- Probes in `werkstatt-dev` (rootless Podman 5.4.2, Docker 26.1.5, cgroup v2), all `wk-b-` containers and images removed afterwards. Results in the research file, section 1 (P-B1 to P-B6).
- I read the mission's `rm` as devvm's `destroy`: devvm has no `rm` command.
- Phase 1 posted to #108: https://github.com/uellue-bot/werkstatt/issues/108#issuecomment-7646995816 (plan, decisions on the leans, Q1 to Q4). Next: probes 1.2 to 1.4, then devvm's code.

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
