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
