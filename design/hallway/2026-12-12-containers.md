# Hallway test of devvm's container backends, 2026-12-12

Brief: `openspec/changes/containers/hallway-brief.md`. Usage: 12 minutes, about 162 k tokens in all (Opus 5.5); measured by the harness. Subject: devvm `containers` at 2b96ffc (a copy). Persona: the manager (interviewed). Expectations written 09:39:15Z, before the first experiment (09:39 to 10:05 UTC). Not reviewed by a person.

## Summary

About 60 experiments on Podman, Docker and one libvirt VM. E90 to E95, E97 and E98 behave as documented; refusals are clear, with exit 1. Found: two bugs that break the "a name is unique across backends" and "an outage of one backend hides only its machines" promises, a misleading failure of `create --from`, hints that drop `-n NAME` or propose commands containers refuse, and README gaps about what a rootless Podman machine reaches.

## Bugs, ranked (fixes and "what would have caught this" are added below each when done)

1. While Docker does not answer (`DOCKER_HOST=unix:///nonexistent`), a Docker machine's name counts as free: `create --backend podman` made a second `wk-hb-d`; afterwards every command on that name stopped. (Review 2's finding 4a, answered with "note and go on"; the principal's item 98.)
   - Fixed in devvm 28c6e61 (phase 5): `create` refuses while an installed backend did not answer at start-up, with the tool's words, the remedy and the new setting `DEVVM_CONTAINER_TOOLS` (default `podman docker`; `site.env` or the environment), which leaves a container tool out on purpose. Tests `test_create_refuses_while_a_tool_does_not_answer`, `test_a_tool_left_out_is_not_asked`. Tried by hand with `DOCKER_HOST=unix:///nonexistent`.
   - What would have caught this: taking review 2's finding 4a at its word (a clash it called a "safe failure" was a broken machine name for the user), or a unit test that makes a machine while a tool is down and then runs a command on that name.
2. An unreachable libvirt (`DEVVM_LIBVIRT_URI='qemu:///system?socket=/nonexistent'`, or no virsh on PATH) stops every command, `ls -a` and commands on container machines included, with "Cannot ask libvirt … whether wk-hb-main is an agent machine"; a Podman or Docker outage only hides their own machines.
   - Fixed in devvm 28c6e61: `libvirt_probe` asks libvirt once at start-up; one that does not answer is left out for the run as a container tool is (its VMs are not seen, `ls` and "No VM" give its words, `create` refuses), and is not asked later, so a VM is never taken for an ordinary one; a libvirt that answers and fails on the mark still stops devvm. Tests `test_an_unreachable_libvirt_hides_only_its_vms`, `test_a_libvirt_that_answers_later_is_not_asked`, and `test_libvirt_that_cannot_list_stops_the_command` (agent_machine.sh, now expecting the VM unseen; `test_a_mark_that_cannot_be_read_stops_the_command` unchanged). Tried by hand with the URI above.
   - What would have caught this: building the libvirt side with the same rule as the container tools (review 1, finding 1 was answered for the tools only), or an e2e step with a wrong `DEVVM_LIBVIRT_URI`.
3. `create --from` with `DEVVM_POOL_DIR` from the environment fails after "Stored the definition" with "Address it by name: devvm -n X create" although `-n X` was given (both backends); works with the pool from site.env.
   - Fixed in devvm 28c6e61: start-up looks for the stored definition in the pool of `DEVVM_POOL_DIR` from the environment when it is set there (before, in site.env's pool only, while every later step used the environment's). Test `test_a_pool_from_the_environment_holds_the_definition` (from_remote.sh). A libvirt fault as much as a container one.
   - What would have caught this: a test of each setting that start-up reads before the environment is applied again (`ENV_LIBVIRT_URI` had this treatment, the pool did not).
4. `setup-dev`'s next steps on a container propose `snapshot dev` / `reset dev`, which containers refuse.
   - Fixed in devvm 28c6e61: `setup_dev_next`. Test `test_setup_dev_names_no_snapshot_for_a_container`.
   - What would have caught this: a grep of every hint that names `snapshot` or `reset` when containers came (create's next steps had been changed, setup-dev's not).
5. Hints without `-n NAME` (against N5): the `save` refusal's "devvm stop", "To watch: devvm ssh sudo tail …", "make a VM: devvm create --backend libvirt" (which would also clash with the name).
   - Fixed in devvm 28c6e61: `prog_for_vm` in those hints; the advice to make a VM reads "make a VM of another name: devvm -n NAME create --backend libvirt". Tests `test_hints_on_a_container_repeat_the_name`, `test_snapshots_reset_and_save_are_refused`.
   - What would have caught this: a unit test per new hint run with `-n`, as N5 asks; the refusals were tested without it.
6. Wrong remedy when Docker's daemon does not answer: `sudo usermod -aG docker dev` for a member of the group. "Install the NVIDIA Container Toolkit" printed although `nvidia-ctk` is installed.
   - Fixed in devvm 28c6e61: `container_tool_remedy` goes by the user's groups (join the group; a new login; or the daemon itself, with `DOCKER_HOST` if set); the GPU hints say "The NVIDIA Container Toolkit is installed" when `nvidia-ctk` answers. Tests `test_the_remedy_for_docker_fits_the_groups`, `test_gpu_with_docker_needs_the_nvidia_runtime`, `test_gpu_with_podman_needs_a_cdi_specification`.
   - What would have caught this: writing the hint from the cases (not in the group, not yet in this session, daemon down) rather than from the one met first; libvirt's hint already made that distinction.
7. `status` of an existing Docker machine while Docker is down says "No VM wk-hb-d".
   - Fixed in devvm 28c6e61: after "No VM", each backend this run does not see is named with its words ("Docker did not answer, so its machines are not seen: …"). Test `test_a_machine_of_a_tool_that_does_not_answer_is_said_so`.
   - What would have caught this: the same reading as bug 2: every message that says a machine is missing has to say which backends were not asked.

## Surprises and gaps

- `prune` keeps devvm's image of the current default (`debian:13`) though no container uses it; the README says it removes those no container uses.
- `status -v` appends about 330 lines of raw inspect JSON; headings say "VM:" for a container.
- `cp :/etc/os-release` refused (a relative link leads out; documented, applies to VMs too).
- The container user is in a group `docker` though Docker is left out.
- Docker drops the base image after the build; the README's "rmi … docker.io/library/debian:13" implies it stays.
- `ls -a` lists a hand-made labelled duplicate twice without a mark; lines reach 85 columns.
- The `ssh -A` refusal recommends `push`/`fetch` on a machine where they refuse (shared checkout).
- `ip` help says "127.0.0.1:PORT for a container"; Docker gives `ADDR:22`.
- The ':' refusal comes after the size block and offers no way on (`DEVVM_SHARE_WORKSPACE=0` works).
- Ctrl-C during `create` prints nothing and leaves a running, half-made container (`devvm wait` completes it).
- `images SPEC` cannot check an OCI reference or show a short name's container image.
- No GPU presence check behind `--gpu`.
- README: what a rootless Podman machine reaches (the host's services on all interfaces via 169.254.1.2 and the LAN address, Docker machines, libvirt VMs) is not said.

### What became of the surprises and gaps (phase 5, devvm 28c6e61)

- `prune`: the README changed, not the code: `prune` keeps the image of the current `DEVVM_IMAGE`, as it keeps the current base image of VMs.
- `status -v`: a summary of the tool's inspect (id, times, labels, mounts, networks) and "All details: TOOL inspect NAME"; the heading reads "Machine:" for a container ("VM:" stays for a VM, which scripts may read). Template tried on Podman 5.4.2 and Docker 26.1.5 (Podman's templates take `.Id` but no function of it). Found on the way: `status` outside a checkout stopped on an unset name; fixed, test in `test_status_of_a_container`.
- `ssh -A` refusal: on a machine that shares the checkout it says to commit in the machine and push from the host. Test `test_the_ssh_a_refusal_fits_a_shared_checkout`.
- `ip` help: "Podman: 127.0.0.1:PORT, Docker: ADDRESS:22".
- The ':' refusal: before the size, with the way on (`DEVVM_SHARE_WORKSPACE=0 … create` for the checkout, the entry of `DEVVM_MOUNTS` otherwise). Test `test_a_path_with_a_colon_is_refused_for_a_container`.
- Docker's base image: the README says that Docker's build keeps no base image and looks the tag up at each build, so removing devvm's image is enough (probe: `docker build --progress=plain` shows "load metadata for docker.io/library/debian:13" on every build).
- What a rootless Podman machine reaches: a README paragraph (probe of phase 5: the host's sshd at 169.254.1.2 and at libvirt's bridge address, not at 127.0.0.1; inside, the host's LAN address is the container's own).
- `ls -a`: a name held twice is marked on each row ("also a Docker container: devvm acts on neither"). Test `test_ls_marks_a_name_held_twice`. The width of 85 columns is left as it is.
- Ctrl-C during `create`: before the first start the clean-up removes the container; after it, create says that the machine provisions on, with `wait` and `destroy` as the ways on. Test `test_an_interrupted_create_says_how_to_go_on`; tried by hand with `timeout -s INT 8`.
- Left out, as no case asks for them yet: `images SPEC` for an OCI reference or a short name's container image; a GPU presence check behind `--gpu` (Monday's runbook); the group `docker` of the container's user; `cp :/etc/os-release` (documented, as for VMs).

## What held

Labels, no privilege, `127.0.0.1::22` for Podman and no published port for Docker; ownership of shared files (E91); `cp`; `push`/`fetch` with and without a shared checkout; `test` refusal and `--no-reset` quoting and exit status (E93); `setup-dev` on Debian (Podman) and Rocky 9 (Docker); `use`; `add-work` refused identically on all three backends; `stop`/`start` keep state and port; `destroy` removes volumes and networks; `prune` touched only `devvm-*` images; refusals of snapshot, reset, save, URL images (E92); the agent container (E95: no mounts, no identity, `ssh -A` refused even with `DEVVM_SSH_FORWARD_AGENT=1`); `--gpu` refusals per backend (E98); wrong `--backend` values; name clashes across backends (E94).

## Questions the tester asked, and the answers

1. prune on the shared pool: use an own pool; removing `localhost/devvm-*` is fine; base images must stay. Result: as asked.
2. add-work on an ordinary container: must behave as on a VM. Result: identical refusal.

## For the principal

- Item 98 (refuse `create` when an installed tool does not answer?): bug 1 shows the cost of "note and go on". New lean: refuse, with the message naming a setting that leaves a tool out on purpose (for a host where the user is not in `docker`).

## Left behind

The tester's `--trust-unread-definition` added a line to `~/.config/devvm/trusted-definitions` of `werkstatt-dev` for a scratch path; harmless, left as is.
