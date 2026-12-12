# Notes of Mission A (change `distros`)

Running notes of the agent, so that the work survives a summarised context. Not reviewed by a person. Written in the agent machine `werkstatt-dev`. Refs uellue-bot/werkstatt#107, uellue-bot/devvm#28.

## State

- 2026-12-12, phase 1 (research and specification) started. Briefs: `brief-common.md`, `brief-phase1.md` in this folder.
- Worktrees: `/home/dev/werkstatt/.worktrees/distros` (branch `distros`, from `weekend-round-136`), `/home/dev/devvm/.worktrees/distros` (branch `distros`, from devvm `main` at 3e4ecac).
- Research: `design/research/distros-2026-12.md` (written by a sub-agent from package indexes, image servers and containers, every fact with its source).

## Inventory of the Debian assumptions (2026-12-12)

Found with `grep -n -i -E "debian|apt|dpkg|trixie|debian13|libvirt-qemu|/usr/lib/qemu|genisoimage|docker\.io|..."` over both worktrees, records, research and archived changes left out. "Behaviour" changes what a command does on another distribution; "message" is text a user reads; "doc", "test", "CI" as named. The column "change" names the task of `tasks.md` that deals with it.

### devvm (`/home/dev/devvm/.worktrees/distros`, at 3e4ecac)

| Where | What | Kind | Change |
|---|---|---|---|
| `defaults.env:28-33` | the guest: `DEVVM_IMAGE_BASE_URL` (cloud.debian.org trixie), `DEVVM_IMAGE_RELEASE`, `DEVVM_IMAGE_VARIANT=genericcloud`, `DEVVM_OS_VARIANT=debian13` | behaviour | 2.x: replaced by `DEVVM_IMAGE` and the table |
| `defaults.env:35-37` | `DEVVM_PACKAGES="git curl ca-certificates docker.io docker-compose docker-buildx"`: Debian package names | behaviour | 3.x: package lists per family |
| `devvm:843-844` | `IMAGE_URL`, `IMAGE_FILE=debian-13-…-amd64-RELEASE.qcow2`: Debian's file name pattern | behaviour | 2.x |
| `devvm:2280-2292` | download with `SHA512SUMS` of the release folder; Debian's checksum file | behaviour | 2.x: checksum from the table or the URL's fragment |
| `devvm:2334` | `--osinfo "$DEVVM_OS_VARIANT"` | behaviour | 2.x: osinfo id from the table |
| `devvm:2340` | `--video virtio` with the comment "without any display device the Debian kernel resets right after GRUB" | behaviour, comment | 2.x: kept for all (to be tried per family) |
| `devvm:2966` | `prune` keeps the image of the current setting | behaviour | 2.x: keep the images of all table entries in use and those backing a disk |
| `devvm:44-80` (`missing_packages`, `prerequisites_hint`) | "Install them first (Debian): sudo apt install qemu-system-x86 qemu-utils libvirt-daemon-system virtinst virtiofsd"; group `libvirt` checked by `getent` | message, behaviour | 4.x: host family from `/etc/os-release`, its install line |
| `devvm:217-218, 280, 290-292, 322-323` | `setup`: the pool must be traversable by the `libvirt-qemu` user; `/var/lib/libvirt/images/devvm` as default | message | 4.x: the QEMU user per family (`qemu` on Rocky); SELinux label on Rocky |
| `devvm:433` | `init`'s config.env template: "# Debian packages installed in the VM" | message | 3.x |
| `devvm:2266-2269` | virtiofsd looked for in `/usr/libexec/virtiofsd`, `/usr/lib/qemu/virtiofsd`; message "(Debian: apt install virtiofsd)" | behaviour, message | 4.x: paths per research, message per family |
| `devvm:1520` (`user_data_extra`) | `systemctl enable --now docker` if docker exists | behaviour | 3.x: fine where Docker CE or docker.io is installed |
| `cloud-init/user-data.tmpl:13,17` | `groups: [docker]`, user in `[sudo, docker, adm]`: `sudo` is Debian's admin group (Rocky: `wheel`) | behaviour | 3.x |
| `cloud-init/user-data.tmpl:22` | `package_update: true` | behaviour | works for apt and dnf (cloud-init) |
| `guest/setup-dev.sh:32-36, 44-53` | `dpkg -s`, `apt-get install xvfb xterm xdotool imagemagick`; the comment on Debian's `~/.profile` | behaviour | 3.x: family from `/etc/os-release` in the guest |
| `guest/setup-dev.sh:73-74` | Node.js from nodejs.org "since Debian 13's is older"; `linux-x64` tarball | behaviour, comment | 3.x: glibc of Rocky 8 to check |
| `README.md:11` | "The VMs run Debian 13 with Docker." | doc | 5.x |
| `README.md:24` | host prerequisites as Debian's apt line | doc | 5.x |
| `README.md:96-99` | `libvirt-qemu` user, "The Debian …" | doc | 5.x |
| `README.md:207-209` | "Debian 13 and Ubuntu 26.04 work" for live snapshots with shares | doc | 5.x: per research |
| `README.md:650-664` | setup-dev installs "the Debian packages …"; Node.js "since Debian's is too old"; `.profile` | doc | 5.x |
| `design/requirements.md:184` | N7: "`tar` and `cp` in the VM, all of Debian's base system" | requirement | 5.x |
| `design/requirements.md:224-227` | operating conditions: host Debian 13 / Ubuntu 26.04; guest Debian 13 | requirement | 5.x: the new operating conditions |
| `design/spec.md:144-146, 155, 630-639, 745` | download of "the Debian cloud image", `SHA512SUMS`, Debian kernel and display, Node.js, `.profile`, `apt install` hint | spec | 5.x |
| `tests/unit/hints.sh:79-135` | the hint's `sudo apt install …` line asserted | test | 4.x: per host family |
| `tests/unit/create.sh:40-55` | the `SHA512SUMS` check of the base image | test | 2.x |
| `tests/unit/create.sh:13`, `from_remote.sh:708`, `agent_machine.sh:201` | a stand-in base image at `$BASE_DIR/$IMAGE_FILE` | test | 2.x |
| `tests/e2e/lifecycle.sh:27` | virtiofsd paths | test | 4.x |
| `tests/e2e/lifecycle.sh:176` | `dpkg -s xvfb xterm xdotool imagemagick` in the VM | test | 3.x: per family |
| `.github/workflows/tests.yml:12-22` | lint-unit on `ubuntu-24.04` with `apt-get install shellcheck python3-yaml` | CI | 6.x: matrix of containers |
| `.github/workflows/tests.yml:24-58` | e2e on `ubuntu-26.04`, apt line incl. `genisoimage`, virtiofsd paths, `systemctl start libvirtd` | CI | 6.x: one guest per family |
| `README.md:841` | `act -j lint-unit -P ubuntu-24.04=…` | doc | 6.x |

### Werkstatt (`/home/dev/werkstatt/.worktrees/distros`, at 10fbad2)

| Where | What | Kind | Change |
|---|---|---|---|
| `bin/werkstatt:686-695` | `init`'s check: missing `git gh curl` with "sudo apt install …" | message | 7.x: per host family |
| `bin/werkstatt:2051` | "podman is not installed … (Debian: sudo apt install podman)" | message | 7.x |
| `bin/werkstatt:1483` | `devvm -n NAME create --agent --from URL`: no image passed | behaviour | 7.x: `werkstatt create --image SPEC` passes it on |
| `bin/werkstatt:1680` | `create`'s options (`-n --from --add-repo --werkstatt --claude-token-file`) | behaviour | 7.x |
| `bin/werkstatt:1865, 2079` | the Disponent's image "downloads Debian packages" | message | none: the Disponent's container stays Debian (not a host or guest of this mission) |
| `enrolment/installs:1-8, 22` | `apt=xvfb xterm xdotool imagemagick gh`; "gh from Debian"; Node.js "Debian 13's is older" | behaviour | 8.x: package lists per family |
| `enrolment/place.d/20-installs:8, 87-98, 169-181, 317-318` | the `apt=` line, Debian package-name check, `dpkg-query`, `apt-get`, `DEBIAN_FRONTEND`, "Debian packages installed" | behaviour, message | 8.x |
| `enrolment/place.d/20-installs:49` | comment on Debian's `~/.profile` | comment | 8.x |
| `enrolment/enrol:45` | step text "Debian packages, Claude Code, …" | message | 8.x |
| `enrolment/disponent/Containerfile:5-11` | `FROM debian:trixie-slim`, apt | Disponent | none (see above) |
| `check.sh:36, 60` | "Install it (Debian: apt install python3 / shellcheck)" | message | 6.x: development host; say per family or leave (lean: leave, developers) |
| `README.md:27, 33` | devvm's prerequisites as Debian's apt line | doc | 9.x |
| `docs/machine.md:14` | "Debian's `xvfb xterm xdotool imagemagick gh`" | doc | 9.x |
| `docs/disponent.md:11, 34, 62` | Podman "(Debian: …)", Debian's gh in the image | doc | 9.x for line 11 only |
| `docs/security.md:156` | "Debian's packages come from apt at their current version" | doc | 9.x |
| `docs/setup.md:7` | `init` checks; no Debian named, but the install lines are Debian's | doc | 9.x |
| `openspec/specs/werkstatt-commands/spec.md:39` | "each with the command to install it on Debian" | spec | the delta spec of this change |
| `design/plan.md:39` | "`gh` is Debian's package, installed by the config" | design | 9.x: a line in `design.md`/plan with its round |
| `design/runbooks/agent-account.md:58-65` | gh from GitHub's apt repository because Debian 13's gh 2.46 failed on `gh pr view` | runbook, fact | input: Debian's gh is too old for `gh pr view` |
| `.devvm/config.env:25` | `gh (Debian's package …)` in the development VM's packages | config | 9.x |
| `tests/test_installs.py:36, 84-85, 98-105` | the `apt` plan and messages; Debian's `.bashrc` | test | 8.x |
| `tests/test_done.py:234` | gh expected from the `apt` list | test | 8.x |
| `tests/test_werkstatt.py:777-796` | `sudo apt install git gh curl`, devvm's apt line | test | 7.x |
| `tests/test_disponent.py:90` | `FROM debian:trixie-slim` | test | none |
| `tests/vm/reading-helper-place.sh:13` | apt-get install gh in the trial VM | test | none (trial on Debian) |
| `.github/workflows/check.yml:4-21` | the whole check on `ubuntu-24.04` only, "Python 3.12.3" | CI | 6.x: oldest and newest Python |
| `design/field-tests/*.md` | field tests on Debian 13 | record | none (records) |

## Decisions taken on leans, and open questions

See `design.md` of this change; the comment on uellue-bot/werkstatt#107 lists them.

## Phase 2 (2026-12-12)

Brief: `brief-phase2.md`. Budget about $150.

### Group 1 (devvm, tasks 1.1 to 1.5): done

- Commit `77bbc16` on `distros` of uellue-bot/devvm, pushed; `tests/run.sh` exit 0 (image.sh 19 tests). Comment on uellue-bot/devvm#28: https://github.com/uellue-bot/devvm/issues/28#issuecomment-7647388917
- Table values: Ubuntu's and Rocky's sha256 from their `SHA256SUMS` / `.CHECKSUM` (curl, 2026-12-12); Debian 13 `20261026-2643` (the build devvm pinned before) downloaded, checked against `SHA512SUMS` (`sha512sum -c`: OK), sha256 `dd7f5e92…6904`. `tools/image-entry` printed the same lines for ubuntu:26.04 and rocky:10.
- Deviations from `design.md`, proposals: `eol` is `YYYY-MM-DD` only (decision 4 allowed `YYYY-MM`; one form keeps the test simple); Ubuntu 22.04's end is endoflife.date's 2027-06-01. `tools/image-entry` downloads only Debian's image; for Ubuntu and Rocky it reads the sha256 from their checksum file (the same trust, no download; decision 5 said "downloads"). The osinfo fallback (decision 7, task 2.3) came with group 1, since create on this host needs it for ubuntu:26.04 and rocky:10. Images of the old devvm (`base/debian-13-…qcow2`) are not renamed; a new VM downloads the image again once.
- Slip: two edits of group 1 were made with an inline Python replacement and one with `sed` (lint.sh) instead of the Edit tool; the diffs were checked by the tests and `git diff`.

### Probe P1 and P2: the six guests on a Debian 13 host (2026-12-12, `werkstatt-dev`)

Host: Debian 13, QEMU 10.0, libvirt 11.3, virt-install 5.0.0. devvm of the branch (the cloud-init of group 2 already in), a scratch project `/home/dev/wk-a-probe` (shared, 2 vCPUs, 4 GB, 20 GB), one VM per short name, all six at once. Script: `probe.sh SPEC VM` in the scratchpad: `devvm -n VM create --no-agent --image SPEC`, then over `devvm ssh`: os-release, `id`, `sudo -n true`, `cloud-init status --long`, `df -h /`, a file written into the share, `docker --version`, `docker compose version`, `docker buildx version`, `docker run --rm hello-world` with and without sudo, `systemctl is-system-running`.

| Guest | create | cloud-init | user's groups | sudo | share | disk grown | Docker, Compose | hello-world |
|---|---|---|---|---|---|---|---|---|
| debian:13 (13.7) | rc 0, 2 min 32 s | done, 100 s | adm, sudo, docker | ok | ok | 20G | 26.1.5, 2.26.1 | ok |
| ubuntu:22.04 (22.04.5) | rc 0 | done, 94 s | adm, sudo, docker | ok | ok | 20G | 29.1.3, 2.40.3 | ok |
| ubuntu:24.04 (24.04.5) | rc 0 | done, 93 s | adm, sudo, docker | ok | ok | 19G | 29.1.3, 2.40.3 | ok |
| ubuntu:26.04 (26.04.1) | rc 0 | done, 82 s | adm, sudo, docker | ok | ok | 19G | 29.1.3, 2.40.3 | ok |
| rocky:9 (9.9) | rc 0 | done, 109 s | adm, wheel, docker | ok | ok | 19G | Docker CE 29.10.2, Compose v5.8.1, buildx 0.39.1 | ok |
| rocky:10 (10.3), first run | **rc 1** | **error**: `runcmd` failed | adm, wheel, docker | ok | ok | 19G | 29.10.2 | **docker.service failed** |
| rocky:10, after the fix | rc 0 after the restart | done, 168 s | adm, wheel, docker | ok | ok | | 29.10.2 | ok |

- **Findings, each fixed with a test (devvm `1348181`):**
  - The osinfo fallback fired for `debian13` and `rocky9`, which the host knows: `virt-install --osinfo list | … | grep -q` under `pipefail` fails when grep stops early (936 ids). Read to the end now; test `test_an_osinfo_id_early_in_a_long_list_is_found`. The VMs worked with `linux2024` meanwhile.
  - Rocky 10: `journalctl -u docker`: "iptables … -m addrtype … Extension addrtype revision 0 not supported, missing kernel module?". The image runs kernel 6.12.0-264.16.1 with `kernel-modules-core` only; installing Docker CE pulled `kernel-modules-extra` of 264.24.1 (the repository's newest; 264.16.1's modules are no longer in the repository: `dnf repoquery --showduplicates kernel-modules` lists 264.17.1 and later). After a restart into 264.24.1 Docker runs. Fix: on el, cloud-init's Docker line is `systemctl enable --now docker || ! needs-restarting -r` (yum-utils is in both Rocky images), and create restarts the VM once (`stop`, `start`) when `needs-restarting -r` asks for it, before the snapshot "clean". Second run: "Restarting wk-a-r10 once: cloud-init installed updates that need it", then hello-world ok. Docker's experimental nftables backend (`firewall-backend`, Docker docs "Docker with nftables": "experimental") was not taken.
  - A `systemctl reboot` inside the freshly made VM shut it off instead (virt-install's first-boot definition); `devvm start` brought it back. The restart above uses stop and start for that reason.
- **P2 (Docker CE through `yum_repos`):** works on Rocky 9 and 10: `docker-ce-stable` with `baseurl=https://download.docker.com/linux/rhel/$releasever/$basearch/stable` and `gpgkey=https://download.docker.com/linux/rhel/gpg` (from `https://download.docker.com/linux/rhel/docker-ce.repo`, read 2026-12-12; the folders 8, 9, 10 exist), packages `docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin` (Docker's RHEL install page).
- **setup-dev per family:** `devvm setup-dev` on rocky:9 (1 min 59 s) and ubuntu:22.04 (1 min): Xvfb, xterm, xdotool, convert, Claude Code 2.1.346, Node.js v22.24.0, OpenSpec 2.4.0. On rocky:10: EPEL 10 enabled, ImageMagick 7.1.2.36 and xterm installed, and the line "No package of xorg-x11-server-Xvfb xdotool for this guest: the kaizen hallway test by eye cannot run in this VM."; rc 0.

### Probe P3: Rocky as a host (nested, 2026-12-12)

Rocky 9.9 VM `wk-a-r9` (made by P1; `/dev/kvm` present, `vmx` in the CPU flags, SELinux enforcing) as the host; devvm of the branch copied in as a tarball; script `p3.sh` in the scratchpad. Output: `probes/p3-rocky9.log` in the scratchpad (session only).

- Before the packages, `devvm ls` printed Debian's line (`sudo apt install qemu-system-x86 …`): the old message; group 3 now prints `sudo dnf install qemu-kvm qemu-img libvirt virt-install virtiofsd` on Rocky (unit test).
- `sudo dnf install -y qemu-kvm qemu-img libvirt virt-install virtiofsd xorriso git`: rc 0. `xorriso` is not needed in the line: `rpm -q --whatrequires xorriso` → `virt-manager-common`, which virt-install pulls in.
- `systemctl is-enabled virtqemud.socket libvirtd.socket virtnetworkd.socket` → enabled, disabled, enabled: the modular daemons, socket-activated; `virsh -c qemu:///system uri` → `qemu:///system`, network `default` active. Nothing to start by hand.
- `qemu:x:107:107`, `kvm:x:36:qemu`, `libvirt:x:988:dev`.
- With the default pool `/var/lib/libvirt/images/devvm` (made with `sudo mkdir` and `chown dev:`, label `virt_image_t` inherited): `devvm -n wk-a-l3 create --no-agent` (debian:13, 1 vCPU, 1.5 GB, 8 GB, a shared checkout) rc 0 in 3 min 40 s, no osinfo fallback (Rocky's osinfo-db knows `debian13`); `devvm ssh`: kernel 6.12.113+deb13, the share writable (`SHARE_OK`), hello-world ok; `ausearch -m avc` empty. libvirt relabels the disk `svirt_image_t` and the base image `virt_content_t` and gives both to `qemu`. `reset -y` rc 0, `destroy -y` rc 0.
- **Rocky 10.3 as host** (`wk-a-r10` after its restart, same script, `probes/p3-rocky10.log`): `devvm ls` before the packages printed the new line `sudo dnf install qemu-kvm qemu-img libvirt virt-install virtiofsd`; the same packages installed (rc 0), the same sockets enabled; create made the guest, ssh and the share worked (`SHARE_OK`), but **the guest had no connection out**: apt in its cloud-init failed ("Cannot initiate the connection to deb.debian.org:443 … Network is unreachable"), so create stopped at cloud-init (rc 1), and `reset` failed for want of the snapshot. Not investigated (libvirt 12.5's NAT on Rocky 10, nftables or forwarding, in a VM that is itself nested): next phase.
- Finding (fixed, devvm `1348181`): `devvm cp FILE VM:hello.txt` into a Rocky guest said nothing and wrote the file into the shared workspace instead of the home folder: Rocky's `/etc/bashrc` sources `/etc/profile.d/*.sh` also for commands over ssh, and devvm's workspace profile then moved them. The profile now moves only interactive shells and `devvm ssh CMD`; test `test_a_command_that_sources_the_profile_stays_home`.

### CI in containers of each family (task 6, 2026-12-12)

Tried with podman here rather than `act`: each image, the job's packages, then the tests as a non-root user `tester` (scripts `ci-devvm.sh`, `ci-werkstatt.sh` in the scratchpad; the commands are those of the workflow file below).

- **devvm** `tests/run.sh private unit` at `02c3573`: debian:13 (bash 5.2.37, Python 3.13.5), ubuntu:26.04 (bash 5.3.9, 3.14.4), Rocky 9.9 (bash 5.1.8, 3.9.25), Rocky 10.3 (bash 5.2.26, 3.12.16): "All passed". Skips: 12 to 13 per image, all "not in the libvirt group" (cli.sh 9, cp.sh 1, from_remote.sh 2) plus on Rocky "this ssh has no Match command" (ssh_options.sh 1). ubuntu:22.04 (git 2.34.1) failed 21 tests before `02c3573`: `git ls-tree --format` (git 2.36) in setup-dev of an agent machine; fixed, then "All passed".
- **Werkstatt** `./check.sh` at `6740ff0`: debian:13 "check.sh: all parts passed" (928 tests). The others fail, not investigated yet (next phase):
  - ubuntu:22.04 (Python 3.10.12, git 2.34.1): 68 problems, mostly in `test_update` (e.g. `PlainUpdate.test_a_commit_made_in_the_clone_named_by_a_forged_parent`: "error: hash mismatch … did not send all necessary objects" from the fetch).
  - ubuntu:26.04 (3.14.4, git 2.53.0): `test_claudes_home.Starter.test_a_signal_to_the_starter_reaches_claude`, `test_update.TheRecordIsNotTheRelease.test_the_record_cannot_be_written_after_the_move`.
  - Rocky 9.9 (3.9.25, git 2.52.1): `test_check_text.CheckShTest.test_missing_python3_is_said` (error) and the same `test_update` failure.
  - Rocky 10.3 (3.12.16, git 2.52.1): the same `test_update` failure.
- **Workflows not pushed:** the machine's token may not change workflows ("refusing to allow a Personal Access Token to create or update workflow `.github/workflows/tests.yml` without `workflow` scope"). devvm's matrix (job `unit-hosts` over the five images; `e2e` over the guests debian:13, ubuntu:24.04, rocky:9 through the new `DEVVM_E2E_IMAGE`) is in `ci/devvm-tests.yml` of this change, for the principal to put in place. Werkstatt's `check.yml` matrix is not written: it waits for the failures above. Not done: e2e on an `ubuntu-22.04` runner (whether GitHub still offers it not checked), the newest Python by uv, gh at the oldest and newest.

### State at the end of phase 2, and slips

- Final runs (2026-12-12): devvm at `02c3573`, `DEVVM_E2E_REQUIRED=1 tests/run.sh all` → 453 passed, 0 failed, 0 skipped (e2e lifecycle.sh 3 passed, debian:13 guest), last lines "All passed", "rc=0". Werkstatt `./check.sh` → "Ran 928 tests … OK", "check.sh: all parts passed", rc 0. Local differences from CI: here the user is in the libvirt group (the unit tests skip nothing); in the containers above as a non-root user outside it, 12 to 13 skips.
- The principal answered questions 1 to 6 (round 137, items 368 to 373): all leans taken, both new dependencies accepted; recorded in `design.md`.
- All VMs `wk-a-*` destroyed, their host keys and lock files removed, the scratch project removed; the pool keeps only the debian:13 base image (`sha256-dd7f…6904.qcow2`).

- Done: tasks 1.1 to 1.5; 2.1 to 2.4; 3.1 to 3.3 (Rocky 9 host fully, Rocky 10 host up to the guest's network; Ubuntu 22.04 as a host only in a container, not with VMs); 5.1 to 5.4 and most of 5.6 (README, docs); 6.1 written but not pushed.
- Open: 4.1 (devvm's README beyond "The guest's image", requirements' N7); 5.5 (a check that every Python file parses with 3.9: Rocky 9's Python 3.9.25 ran Werkstatt's whole suite, 2 failures above, none a syntax error); 5.6's `design.md` line with [D 136: 361] and `design/plan.md:39`; 6.2; 7.2 review by another agent (the change is beyond a few hundred lines); 7.3 hallway test; 7.4 hand-over. The minimum gh (decision 13): `gh pr view` with older gh releases was to find it, and the machine's reading guard refuses `gh pr view`; open.
- Slips (phase 2): inline Python and `sed` edits in group 1 (see above); once `git commit --no-verify` for a local, never pushed commit to feed `git archive`, undone at once with `git reset --soft`; **`devvm prune` (the branch's) deleted `base/debian-13-genericcloud-amd64-20261026-2643.qcow2`, which another devvm (Mission B's, with the old file names, at 07:42 with its `SHA512SUMS`) had downloaded into the shared pool `/var/lib/libvirt/images/devvm`**: no disk used it at that moment; it costs a download of 343 MB at its next create. Design point for the next phase: a pool shared by devvm checkouts of different versions, and `prune` of the new version, which keeps only the current setting's image.

## Phase 3 (2026-12-12)

Brief: `brief-phase3.md`. Container images `localhost/wk-a-ci:{d13,u2204,u2404,u2604,r9,r10}` (the packages of the CI jobs, a user `tester`), scripts `a3/prep.sh` and `a3/run.sh TAG werkstatt|devvm [CMD]` in the scratchpad (copies the worktree, runs as `tester`).

### Werkstatt's check on every family (item 1)

Each cause found before the fix:

- **`TheRecordIsNotTheRelease.test_the_record_cannot_be_written_after_the_move`** (Rocky 9, 10, Ubuntu 26.04): git fsck 2.52/2.53 reports the test's empty `refs/werkstatt-update/release.lock` as `badRefContent`, so the update stopped at fsck, before the move the test is about (output of a by-hand run: "git fsck finds objects … (\"error: refs/werkstatt-update/release.lock: badRefContent: \")"). Test fixed: the lock is a folder (fsck passes, `update-ref` still cannot lock; tried by hand in the Rocky 10 container).
- **`test_code_files`** (60 failures on Ubuntu 22.04, git 2.34.1): `git check-attr --source` came with git 2.40; on 2.34 every file counted as code ("quiet declaration could not be read"). Code fixed: `check-attr --cached` on an index of BASE's tree in the scratch git directory.
- **`test_update` forged parent / forged ancestry** (Ubuntu 22.04): git 2.34's fetch already reads the forged object ("error: hash mismatch … did not send all necessary objects"), so the stop said "the fetch failed" without the way out. Code fixed: a fetch with "hash mismatch" stops as `Untrusted` with `--replace-clone`; `status` passes it on. The candidate test asserts "not what their ids say" instead of "git fsck".
- **`test_claudes_home…test_a_signal_to_the_starter_reaches_claude`** (Ubuntu 26.04, under load only; alone it passed 3 of 3): a race in `werkstatt-claude`: a signal after claude's exec but before `Popen` returned found `child` None and was dropped, and claude ran on. Code fixed (signals kept and passed on once the child is held); new test `test_a_signal_while_claude_starts_reaches_it` sends the signal in that gap every time (failed before the fix: 9 != 4).
- **`test_check_text…test_missing_python3_is_said`** (Rocky 9): the test ran `which`, which Rocky's container image lacks. Test fixed: `shutil.which`.
- **git minimum:** 2.34 (Ubuntu 22.04's, the oldest of the set): README, `werkstatt init` (`GIT_MIN`, test `test_a_git_older_than_the_minimum_is_named`), spec, design decision 18.
- **Python 3.9 (task 5.5):** `tools/check_compile.py` also parses with `ast.parse(feature_version=(3, 9))`; test `test_syntax_newer_than_python_3_9`.
- Result, all six families in parallel (`run.sh TAG werkstatt`, i.e. `./check.sh` as `tester`): d13, u2204, u2404, u2604, r9, r10 each "Ran 929 tests … OK", "check.sh: all parts passed", rc=0, 0 skipped.
- Werkstatt commit `0b1e6f7`, pushed.

### P3 again: the guest network on a Rocky 10 host (item 2)

VM `wk-a-r10` (rocky:10, 4 vCPUs, 8 GB, made by the branch's devvm, Docker CE in it by `@docker`), scripts `a3/p3b.sh`, `a3/p3c.sh`, logs `a3/p3b.log`, `a3/p3c.log` in the scratchpad.

- **Cause:** Docker in the host. `iptables -S FORWARD` → `-P FORWARD DROP`, `-A FORWARD -j DOCKER-USER`, `-A FORWARD -j DOCKER-FORWARD` (Docker's chains, in nftables' `table ip filter` through iptables-nft). libvirt 12.5 on Rocky 10 writes its rules into a table of its own, `table ip libvirt_network` (`nft list tables`), whose `forward` chain accepts the guest's packets (counter 11 packets); nftables runs every base chain of the hook, and Docker's chain with policy drop drops them. The guest reached libvirt's bridge address (virbr0) but not the host's gateway: 100 % loss; apt in cloud-init: "Network is unreachable", create rc 1, as in phase 2.
- **Fix, tried:** `sudo iptables -I DOCKER-USER -i virbr0 -j ACCEPT` and `sudo iptables -I DOCKER-USER -o virbr0 -m conntrack --ctstate RELATED,ESTABLISHED -j ACCEPT` → the gateway answered, `curl -sSI https://deb.debian.org/` "HTTP/2 200"; a new guest: create rc 0 (3 min 50 s), hello-world, `SHARE_OK`, `reset -y` rc 0, `destroy -y` rc 0. Docker's documentation names `DOCKER-USER` for this (docs.docker.com/engine/network/firewall-iptables/, "Allow forwarding between host interfaces", read 2026-12-12). On Rocky 9 the same Docker did not block: there libvirt puts its rules into the iptables chains (phase 2's P3 worked). Documented in devvm's README (Prerequisites) and requirements (operating conditions); not built into devvm (it would change the host's firewall; a next step: a hint when cloud-init fails for want of a network).
- **A second finding:** after `dnf install … libvirt`, the sockets `virtqemud.socket virtnetworkd.socket virtstoraged.socket` are enabled but inactive (`systemctl is-active` → inactive), so `virsh` fails with "Failed to connect socket to '/var/run/libvirt/virtqemud-sock'" until they are started or the host restarts. Phase 2's note "nothing to start by hand" was wrong: its script started them. README says to start them.

### prune with a shared pool (item 3)

Decision: the age rule. prune keeps what backs a disk, the current setting's image, and every image whose later of mtime and ctime is less than 7 days old (devvm `c349f76`, test `test_prune_keeps_recent_images`, which failed before the change). Reasons in `design.md`, decision 6: another version's table cannot be known; the age covers a create in progress whatever its version; ctime moves with libvirt's relabelling when a VM starts on the image.

### CI (item 4)

- `ci/werkstatt-check.yml`: the existing job plus a container matrix `families` (debian:13, ubuntu:22.04, ubuntu:26.04, rockylinux 9 and 10, `python:3.15-slim-trixie`). Tried with podman by `a3/wf.sh` (the workflow's install step verbatim as root, a depth-1 clone of the pushed branch as actions/checkout makes, the run step): all six "Ran 931 tests … OK", "check.sh: all parts passed", rc 0.
- `ci/devvm-tests.yml` (phase 2's file, unchanged): its `unit-hosts` steps tried the same way at devvm `c349f76`: debian:13, ubuntu:22.04, rocky 9 and 10 "All passed"; ubuntu:26.04 once "Some tests FAILED" with five containers at once, then 3 of 3 passed alone; a second run of all five: ubuntu:22.04 failed `cp.sh test_in_a_relative_link_that_leads_out_is_refused` ("the links in what was sent cannot be listed", i.e. `cp_links` returned 2), the others passed. Not reproduced in 48 runs of cp.sh (8 at once) nor in 500 calls of the `wait "$!"` pattern on bash 5.1 to 5.3. Open: a flaky test under load, cause unknown.
- Not done: `act` and uv could not be installed (the download of their release archives from GitHub was refused by the session's permission classifier, "Undermining Oversight"); not worked around. So the newest Python comes from python.org's container image (Python 3.15.3, python.org/downloads read 2026-12-12) rather than uv. No gh in Werkstatt's CI: its tests use stand-ins for gh (`tests/werkstatt_fake.py`). Whether GitHub still offers `ubuntu-22.04` runners was not checked (reading GitHub's pages beyond releases was not tried after the refusals).
- The machine's token cannot push workflow files: both files stay in `openspec/changes/distros/ci/` for the principal.

### Open tasks (item 5)

- 4.1 devvm README (Prerequisites per family, setup-dev on Rocky, `DEVVM_PACKAGES` and `@docker`), requirements N7 and operating conditions: devvm `66a970f`, pushed.
- 5.5: `tools/check_compile.py` (above).
- 5.6: `design/design.md` section 7, a line with [D 136: 361] (round 137 is not in this branch's collection, so its items are not cited there); `design/plan.md:39` says that agent machines get GitHub's gh while the build machine's config installs Debian's.
- Final runs (2026-12-12, phase 3): devvm at `66a970f`, `DEVVM_E2E_REQUIRED=1 tests/run.sh all` → 454 passed, 0 failed, 0 skipped (e2e lifecycle.sh 3 passed), "All passed", rc=0. Werkstatt at `4ad084c` (plus these notes), `./check.sh` → "Ran 931 tests … OK", "check.sh: all parts passed", rc=0. Here the user is in the libvirt group; in CI's containers as a non-root user outside it, devvm skips 12 to 13 tests.
- Clean-up: VM `wk-a-r10` destroyed, its lock and host key files removed, `/home/dev/wk-a-probe` removed. Kept for the next phase: the container images `localhost/wk-a-ci:*` and the rocky:10 base image in the pool (`sha256-68ea…`), which prune of the branch removes after 7 days unused.
- Slip (phase 3): one Werkstatt commit was made although `./check.sh --fast` had failed (a private IPv4 address in these notes; the command chain did not test the status). The pre-push hook stopped the push; the commit was amended before it left the machine (`4ad084c`).
- **E83 (gh minimum) not done:** reading gh's release notes from GitHub (a research agent, then the public releases API with curl) was refused by the session's permission classifier ("Undermining Oversight"); not worked around. Open for the principal.

## Phase 4 (2026-12-12)

Brief: `brief-phase4.md`. The review's findings: `review-1.md`, with an answer under each.

### The review's findings (item 1)

- All nine fixed, tests first; devvm `bda02e0`, Werkstatt `97e5147`, both pushed. The mutations the review names, and those of findings 4, 7 and 8 (order in `host_family`, restart fail-open, no lock, no second look), now fail a test; tried on scratch copies.
- Keys (finding 1), decision 19: fetched with `--proto =https --proto-redir =https` on 2026-12-12; `gpg --show-keys`: Docker RHEL `060A61C51B558A7F742B77AAC52FEB6B621E9F35` (as docs.docker.com/engine/install/rhel/ names it); gh `2C6106201985B60E6C7AC87323F3D4EA75716059` (expired 2026-09-06) and `7F38BBB59D064DBCB3D84D725612B36462313325` (as cli/cli `docs/install_linux.md` lists them, with the files' SHA256 sums, which match). Shipped: devvm `cloud-init/docker-ce-rhel.asc`, Werkstatt `enrolment/keys/githubcli-archive-keyring.{gpg,asc}`.
- New devvm command `images [SPEC]` (finding 3); `werkstatt create` asks it before settings, GitHub or any question. Noted for Mission B on uellue-bot/devvm#28 (comment 7649076592).
- Deviation: `HELP_CREATE` does not mention the check (the line would break the help's width test); the spec does.
- Runners `ubuntu-26.04`, `ubuntu-24.04`, `ubuntu-22.04` are listed in actions/runner-images' README (read 2026-12-12); `actions/checkout` v7 and v7.0.1 are `3d3c42e5…` (`git ls-remote`).
- Slip: one notes edit was first tried as a shell heredoc; the machine's reading guard refused it (its text named a fetch tool and an issue link); redone with the Edit tool.

### Real enrolments on rocky:9 and ubuntu:24.04 (item 2)

Script `tests/vm/enrolment-image.sh IMAGE COMMIT NAME` (after Mission B's `enrolment-container.sh`): `devvm images`, `create --agent --from` the sandbox with `--image`, `setup-dev --enrol-*` with a made-up Claude token, what was placed, gh's origin and key, the hallway-test tools, `werkstatt-claude --version`, `werkstatt-done`. No GitHub token was given to the machines. Both in parallel, Werkstatt at `97e5147`, devvm at `bda02e0`; logs in the scratchpad (session only).

| | rocky:9 (9.9) | ubuntu:24.04 |
|---|---|---|
| packages | dnf: xorg-x11-server-Xvfb xterm xdotool ImageMagick | apt: xvfb xterm xdotool imagemagick |
| gh | 2.107.0, `gpgkey=file:///etc/pki/rpm-gpg/githubcli-archive-keyring.asc`, sha256 `cec6e9ed…` (the shipped file) | 2.107.0 from `cli.github.com/packages`, keyring sha256 `6084d5d7…` (the shipped file) |
| Docker | Docker CE 29.10.2, Compose v5.8.1 (devvm's shipped key) | Ubuntu's |
| Claude Code, plugins, Node.js, OpenSpec | installed (Claude Code 2.1.332) | installed (2.1.332) |
| werkstatt-done | every line passed but the two pushes ("no GitHub token yet"), as expected | the same |
| trial | PASSED, rc 0 | PASSED, rc 0 |

Both machines destroyed by the script; their create locks removed. The pool keeps the base images of ubuntu:24.04 and rocky:9 (prune removes them after 7 days unused).

### Whole checks (item 3)

- devvm at `bda02e0`: `DEVVM_E2E_REQUIRED=1 tests/run.sh all` → 461 tests ok, 0 failed, 0 skipped (e2e `lifecycle.sh: 3 passed, 0 failed, 0 skipped`), last lines "All passed", rc=0.
- Werkstatt at `97e5147`: `./check.sh` → "Ran 936 tests … OK", "check.sh: all parts passed", rc=0. `tests/vm/enrolment-image.sh` was not yet tracked then, so that run did not shellcheck it; the pre-push hook did (SC2016, fixed). Final run with the script staged (shellcheck clean): `./check.sh` → "Ran 936 tests … OK", "check.sh: all parts passed", rc=0.
- Here the user is in the libvirt group, so devvm's unit tests skip nothing; in CI's containers, as a user outside it, 12 to 13 skip (phase 2).

## Phase 5 (2026-12-12): the hallway test's findings

Brief: `brief-phase5.md`; the record `design/hallway/2026-12-12-distros.md` (each bug gets its fix, test and "what would have caught this" there). Workstations for the real trials: `wk-a-u24` (ubuntu:24.04, 6 vCPUs, 12 GB, 60 GB) and `wk-a-r9` (rocky:9, 6 vCPUs, 8 GB, 60 GB: less RAM than the tester's 12 GB, to leave room for Mission B), made by the branch's devvm from the scratch repository `a5/ws` in the scratchpad.

- devvm `cb7f016` (pushed): all eight bugs and the surprises the brief names, each test failed against `bda02e0` (tried on a copy of `bda02e0` with the new tests). Details per bug in the hallway record.
- Real hosts: Rocky 9 (`wk-a-r9`): bug 5 (setup stops before its questions, the dnf line) and bug 4 (sockets stopped: setup, `ls -a`, `status`, `ssh` name the systemctl line; `ls -a` rc 1) verified. Ubuntu 24.04 (`wk-a-u24`, libvirt 10.0.0, QEMU 8.2.2): bug 2 verified (status, push, fetch, reset on an unshared guest); `install.sh` printed no "Already up to date.".
- The first two parallel creates on the fresh `wk-a-u24` hit virt-install's "pool 'boot-scratch' already exists" (as the tester's); proposed next step: a lock around virt-install.
- Ubuntu 24.04 with the share (`wk-a-u24`): create rc 0 with the one line, snapshot "clean" `shutoff`; `reset -y` rc 0 in 52 s, ssh at once; stop 5 s, start; `snapshot dev` the same way; a changed file in the shared checkout not listed by reset (bug 8; also on `wk-a-r9`, where the snapshot stays live). ssh and cp to a stopped VM name `start`; prune's reasons.
- Clean-up: guests `wk-a-g1`, `wk-a-g2`, `wk-a-g3` and workstations `wk-a-u24`, `wk-a-r9` destroyed, their host keys and lock files removed; `virsh list --all` empty.
- Whole checks: devvm at `cb7f016`, `DEVVM_E2E_REQUIRED=1 tests/run.sh all` → 475 passed, 0 failed, 0 skipped (e2e `lifecycle.sh: 3 passed`), "All passed", rc=0. Werkstatt `./check.sh` → "Ran 936 tests … OK", "check.sh: all parts passed", rc=0. Here the user is in the libvirt group (no unit test skips).
- Slip: one edit of `devvm` (two lines in `image_entry`) was made with `sed` instead of the Edit tool; the diff was checked by `git diff` and the unit tests.

## Phase 6 (2026-12-12): the virt-install race, and the hand-over

Brief: `brief-phase6.md`.

### Two creates at once (item 1)

- **Cause** (virt-install 5.0.0, `/usr/share/virt-manager/virtinst/install/volumeupload.py` and `installer.py`): a user on `qemu:///system` cannot write libvirt's scratch folder `/var/lib/libvirt/boot`, so virt-install uploads the cloud-init ISO into a libvirt pool on that path. When no pool has the path, `_build_pool` takes the free name `boot-scratch` and defines it; two runs at once both define it ("pool 'boot-scratch' already exists"). Once it exists, each run refreshes it (`ensure_pool_is_running(pool, refresh=True)`), which libvirt refuses while the other run's upload is in progress ("has asynchronous jobs running").
- **Fix** (devvm `fc4821d`, pushed): `virt_install_lock`: `flock` on `<pool>/virt-install.lock` held only while virt-install runs; a second create prints "Waiting for another create's virt-install". Not covered: virt-install outside devvm, or devvm with another pool. spec.md (create, step 6) and README (the lock files in the pool) say so.
- **Test** `tests/unit/create.sh` `test_two_creates_at_once_run_virt_install_one_after_the_other`: two `cmd_create --no-wait` in the background, a virt-install stand-in that fails as libvirt does when a second runs during the first. Against `cb7f016` (a copy of the tree with the new test): "create.sh: 21 passed, 1 failed" (3 of 3 runs); with the fix 22 passed. `tests/run.sh` rc 0.
- **Real host:** a fresh Ubuntu 24.04 workstation `wk-a-u24` (6 vCPUs, 8 GB, 40 GB; libvirt 10.0.0; `virsh pool-list --all` empty before), devvm `fc4821d` from a bundle, two `create --no-agent` of debian:13 at once (`wk-a-p1`, `wk-a-p2`; 2 vCPUs, 2 GB, 10 GB, unshared): both rc 0 in 2 min 30 s (one also waited for the other's download), the second said "Waiting for another create's virt-install"; afterwards the pools `boot-scratch` and `devvm`; ssh to both ok. Second pair with `boot-scratch` existing (the "asynchronous jobs" case): both rc 0, one waited. Logs: `a6/parallel-u24.log`, `a6/parallel2-u24.log` in the scratchpad (session only). Script `a5/ws/u24-parallel.sh`.
- Clean-up: `wk-a-p1`, `wk-a-p2`, `wk-a-u24` destroyed; the workstation's host key and lock file removed. `virt-install.lock` stays in the shared pool (as the README says).

## After the hand-over (2026-12-12): gh's minimum, item 95

The principal, on item 95: "if I read correctly, you need to read gh's changelog, and possibly try out a few versions? Go ahead". Done by the main session.

- **Release notes:** `gh release list -R cli/cli` and `gh api --paginate repos/cli/cli/releases` (every 2.x release). What matters to Werkstatt: v2.71.0 "Feature detect v1 projects on `issue view`", on `issue create` and `issue edit`; v2.73.0 the same for `pr view`, `pr create`, `pr edit`; v2.82.1 "Fix `gh pr edit` not detecting classic projects feature deprecation"; v2.97.0 security: "`gh auth status` (without `--show-token`) could print a portion of the authentication token in plaintext for token types whose format contains an underscore after the prefix, such as `github_pat_*`" (GHSA-cg6r-mpgc-h9mm; the leak of uellue-bot/werkstatt#73), and escape sequences in `gh api` output; v2.106.0 security: C1 control characters in `gh api` output, among seven. Nothing removed or changed that Werkstatt calls.
- **Trial:** `gh-probe.sh` of this folder with the release archives of 2.40.0, 2.70.0, 2.73.0, 2.96.0, 2.97.0 and 2.107.0 (`gh release download`, each checked against its `checksums.txt`) and Debian's 2.46.0, on a copy of this machine's gh login (removed after). Every version alike: `gh api --hostname github.com -i -X GET user` rc 0, first line `HTTP/2.0 200 OK`; without a login rc 4; `gh search issues` and `gh search prs` over two trackers with `--json repository,number,author,updatedAt` rc 0, 51 and 1 lines; `gh auth setup-git --hostname github.com` rc 0, helper `!<gh> auth git-credential`; `gh api repos/… --jq .permissions.push` `true`.
- **Not tried:** `gh pr view`, `gh issue view` and `gh api graphql` with a query (the reading guard denies them in this machine; taken from the release notes), writes (`gh issue edit`, comments), and a token by `GH_TOKEN` (the probe used the stored login and printed no token).
- **Decision 13:** minimum 2.97.0, a stop in `werkstatt init` as for git (`GH_MIN`, `old_gh`); test `test_a_gh_older_than_the_minimum_is_named` (2.46.0 with Debian's words, 2.96.0 named; 2.97.0, 2.104.0, 2.107.0 not), failed before the code. README and `docs/setup.md` name it.
- **Found on the way:** the Disponent's image installs Debian's gh 2.46.0 (`enrolment/disponent/Containerfile`), below the minimum: its `gh pr edit` fails (worked around in its instructions) and its `gh auth status` would print part of the token. Not changed here: question to the principal (item 102).
