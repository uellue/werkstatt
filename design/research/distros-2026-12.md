# Linux distributions as hosts and guests of devvm and Werkstatt

Research for Werkstatt, 2026-12-12, in the agent machine `werkstatt-dev` (Debian 13). Not reviewed by a person.

**Method.** Release dates and support ends come from the distributions' own pages (debian.org, wiki.debian.org, ubuntu.com, docs.rockylinux.org) and the endoflife.date API as a cross-check. Package names and versions come from the distributions' repositories, queried in throwaway containers pulled on 2026-12-12: `docker.io/library/debian:13`, `docker.io/library/ubuntu:{22.04,24.04,26.04}` (`apt-get update; apt-cache policy PKG`, `apt-cache show PKG`) and `docker.io/rockylinux/rockylinux:{8,9,10}` (`dnf install epel-release`, CRB/PowerTools enabled, `dnf repoquery --latest-limit 1 --qf '%{name} %{epoch}:%{version}-%{release} %{repoid}' PKG`, `dnf repoquery --whatprovides PATH`). In some containers the packages were installed to read users, groups, file paths and defaults (`libvirt-daemon-system`/`libvirt-daemon-driver-qemu`, `libosinfo-bin`/`libosinfo`, `virtinst`, `cloud-init`, `virtiofsd`). Cloud image directories were listed with `curl` (directory pages, `curl -I` for sizes, the first bytes for the format); no full image was downloaded. Werkstatt's Python files were parsed with Python 3.6, 3.9, 3.10, 3.11 and 3.12 from `docker.io/library/python:<v>-slim` and checked with `vermin` 1.9.2. Upstream releases come from `gh api repos/OWNER/REPO/releases/latest` or `.../tags`. Web pages were read through a tool that summarises the page: their wording is the summariser's unless in quotation marks; quotations of long pages were checked with `curl | grep` where marked. All accesses on 2026-12-12. Where a fact could not be checked, it says "not verified". Container images and files made for this research were removed afterwards.

## Part for people

**Supported set on 2026-12-12** (standard support only; no Debian LTS, no Ubuntu ESM, no interim releases):

| Release | Codename | Released | End of standard support | Ends within 6 months? |
|---|---|---|---|---|
| Debian 13 | trixie | 2025-08-09 | 2028-08-09 (planned) | no |
| Ubuntu 22.04 LTS | Jammy Jellyfish | 2022-04-21 | May 2027 | **yes** |
| Ubuntu 24.04 LTS | Noble Numbat | 2024-04-25 | May 2029 | no |
| Ubuntu 26.04 LTS | Resolute Raccoon | 2026-04-23 | May 2031 | no |
| Rocky Linux 8 | Green Obsidian | 2021-05-01 | active support ended 2024-05-31; security support to 2029-05-31 | (security-only already) |
| Rocky Linux 9 | Blue Onyx | 2022-07-14 | active 2027-05-31, security 2032-05-31 | **active support: yes** |
| Rocky Linux 10 | Red Quartz | 2025-06-11 | active 2030-05-31, security 2035-05-31 | no |

Debian 12 (bookworm) left standard support on 2026-07-11 and is in LTS: out of the set. Rocky 8 is in the set only in its security phase (point release 8.10 is final, its cloud image is from 2024-05-28).

**Main gaps as host** (devvm: libvirt/KVM, `virt-install --cloud-init`, virtiofs; Werkstatt's host commands: Python, gh, git):

- **osinfo ids:** the osinfo-db of Debian 13, Ubuntu 24.04 and Ubuntu 26.04 (all 0.20250606) does not know `ubuntu26.04` or `rocky10`; Ubuntu 22.04 (0.20250124) neither. `virt-install --osinfo ubuntu26.04` then fails: `ERROR Unknown OS name 'ubuntu26.04'`. Rocky 9 and 10 (osinfo-db 20260812) know all ids of the set. `linux2024` is known everywhere; `linux2026` nowhere.
- **Ubuntu 22.04:** QEMU 6.2, libvirt 8.0, virt-install 4.0; no `virtiofsd` package (the old C virtiofsd of QEMU at `/usr/lib/qemu/virtiofsd`); gh 2.4.0; Python 3.10.
- **gh:** distribution packages are 2.4.0 (Ubuntu 22.04), 2.45.0 (Ubuntu 24.04), 2.46.0 (Debian 13, Ubuntu 26.04); gh's own install page says the "community-distributed `2.45.x` / `2.46.x` version is broken due to deprecated GitHub APIs". Rocky 8 has no gh at all, Rocky 9/10 have 2.104.0 in EPEL. Upstream: 2.107.0. The cli.github.com apt/rpm repositories are the way on every host.
- **Rocky (all):** QEMU runs as user `qemu`, not `libvirt-qemu` (devvm's messages name `libvirt-qemu`); the `libvirt` group exists; SELinux requires disk images labelled `virt_image_t` (libvirt docs), so a pool under a home folder needs labelling; virt-install's ISO tool `xorrisofs` is in `xorriso` (AppStream). Rocky 9/10 enable the modular daemon `virtqemud`, not `libvirtd`.
- **Rocky 8:** QEMU 6.2, libvirt 8.0, virt-install 3.2 (older than the Debian/Ubuntu ones), `/usr/bin/python3` absent by default and Python 3.6 when installed: Werkstatt's scripts do not parse with 3.6.

**Main gaps as guest** (devvm's cloud-init packages `git curl ca-certificates docker.io docker-compose docker-buildx`, setup-dev's `xvfb xterm xdotool imagemagick`, Werkstatt's enrolment):

- **Ubuntu 26.04:** `docker-compose` has no installable candidate, so devvm's default package list fails as a whole; the Compose v2 package is `docker-compose-v2`. On Ubuntu 22.04/24.04, `docker-compose` is the old Python Compose v1 (1.29.2), not Compose v2 as on Debian 13 (2.26.1).
- **Rocky (all):** none of `docker.io docker-compose docker-buildx` exists; Docker CE's RHEL repository (`docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin`, 29.10.2) resolves on Rocky 8, 9 and 10, or `podman-docker` from AppStream. The `sudo` group does not exist (`wheel` does); cloud-init creates missing groups listed under `groups:`, so the user gets an empty `sudo` group, and sudo rights come only from the `sudo:` line. setup-dev and the enrolment use `apt-get`/`dpkg`.
- **Rocky 10:** no Xvfb and no xdotool in BaseOS, AppStream, CRB or EPEL 10; ImageMagick only from EPEL; x86-64-v3 CPU required.
- **Rocky 8/9:** `xdotool` and `ImageMagick` from EPEL; Xvfb is `xorg-x11-server-Xvfb` (AppStream).
- **Python for Werkstatt's machine side:** minimum 3.8 by vermin; all files parse with 3.9 to 3.12, two fail with 3.6. `/usr/bin/python3` is 3.13.5 (Debian 13), 3.10.6 / 3.12.3 / 3.14.3 (Ubuntu 22.04 / 24.04 / 26.04), 3.6.8 (Rocky 8, not installed by default), 3.9.25 (Rocky 9), 3.12.16 (Rocky 10).
- **Node.js 22 and Claude Code** run on Rocky 8's glibc 2.28 (tried: `node --version` v22.24.0; the native installer gave `2.1.346 (Claude Code)`), although Claude Code's documented systems list only Ubuntu 20.04+, Debian 10+ and Alpine 3.19+ on Linux (plus an rpm repository "For Fedora and RHEL").

**Version span across the set (distribution packages) and upstream:**

| | Oldest | Newest | Upstream newest |
|---|---|---|---|
| gh | 2.4.0 (Ubuntu 22.04); none on Rocky 8 | 2.104.0 (EPEL 9/10) | 2.107.0 (2026-12-10) |
| Python 3 (`/usr/bin/python3`) | 3.6.8 (Rocky 8) | 3.14.3 (Ubuntu 26.04) | 3.15.3 (python.org, 2026-12-08); uv offers 3.8.20 to 3.15.2 |
| Docker | 26.1.5 `docker.io` (Debian 13); none on Rocky | 29.1.3 `docker.io` (Ubuntu) | 29.10.2 (Docker CE, 2026-12-10) |
| QEMU | 6.2 (Ubuntu 22.04, Rocky 8) | 10.2.1 (Ubuntu 26.04) | v11.1.4 (highest release tag) |
| libvirt | 8.0.0 (Ubuntu 22.04, Rocky 8) | 12.5.0 (Rocky 10) | v12.10.0 (highest release tag) |

## Details with sources

### 1. Releases in standard support

| Release | Source and what it says (accessed 2026-12-12) |
|---|---|
| Debian 13 | https://www.debian.org/releases/ : "The current stable distribution of Debian is version 13, codenamed _trixie_", "latest update, version 13.8, was released on November 21st, 2026"; table: release 2025-08-09, End of Life 2028-08-09, End of LTS 2030-06-30. https://wiki.debian.org/DebianReleases : 13 Trixie released 2025-08-09, no EOL date listed. |
| Debian 12 | debian.org/releases: "Current oldstable release, under LTS support", End of Life 2026-07-11, End of LTS 2028-06-30. wiki.debian.org/DebianReleases gives End of life **2026-07-12** (one day apart from debian.org). endoflife.date (`https://endoflife.date/api/v1/products/debian/`) gives 12's `eolFrom` as 2028-06-30, i.e. the LTS end, so its "eol" is not standard support. |
| Ubuntu | https://ubuntu.com/about/release-cycle : 22.04 "Released: Apr 2022", standard security maintenance to May 2027; 24.04 Apr 2024 to May 2029; 26.04 Apr 2026 to May 2031. Exact days from https://endoflife.date/api/v1/products/ubuntu/ : 22.04 released 2022-04-21, eol 2027-06-01; 24.04 2024-04-25, eol 2029-05-31, latest 24.04.5 (2026-09-10); 26.04 2026-04-23, eol 2031-05-29, latest 26.04.1 (2026-08-27). Interim 26.10 (eol 2027-07-15) excluded. |
| Rocky | https://docs.rockylinux.org/releases/ (wiki.rockylinux.org/rocky/version redirects to docs.rockylinux.org, whose `/rocky/version/` page was 404; this is the page found by search): 8 Green Obsidian 2021-05-01, active support ends 2024-05-31, EOL 2029-05-31, current 8.10 (2024-05-31); 9 Blue Onyx 2022-07-14, 2027-05-31, 2032-05-31, 9.9 (2026-11-16); 10 Red Quartz 2025-06-11, 2030-05-31, 2035-05-31, 10.3 (2026-11-16). Same dates in https://endoflife.date/api/v1/products/rocky-linux/ . |

Containers confirm the current point releases: `podman run --rm docker.io/library/ubuntu:26.04 cat /etc/os-release` → "Ubuntu 26.04.1 LTS"; Rocky images → "Rocky Linux 8.10", "9.9", "10.3".

Ending before 2027-06-12: Ubuntu 22.04 (standard support, May 2027) and Rocky 9's active support (2027-05-31; security fixes continue).

### 2. Official cloud images (qcow2, amd64)

| | Debian 13 | Ubuntu 22.04 / 24.04 / 26.04 | Rocky 8 / 9 / 10 |
|---|---|---|---|
| Dated build | `https://cloud.debian.org/images/cloud/trixie/<YYYYMMDD-NNNN>/debian-13-genericcloud-amd64-<YYYYMMDD-NNNN>.qcow2`, newest `20261209-2687` | `https://cloud-images.ubuntu.com/<codename>/<YYYYMMDD>/<codename>-server-cloudimg-amd64.img` (newest dirs: jammy `20261109`, noble `20261017`, resolute `20261129`; the jammy dated URL answered 200) | `https://dl.rockylinux.org/pub/rocky/<v>/images/x86_64/Rocky-<v>-GenericCloud-Base-<v.minor>-<YYYYMMDD>.0.x86_64.qcow2`: 8.10-20240528.0, 9.9-20261112.0, 10.3-20261112.0 |
| "Latest" alias | `.../trixie/latest/debian-13-genericcloud-amd64.qcow2` | `.../<codename>/current/<codename>-server-cloudimg-amd64.img`; also `https://cloud-images.ubuntu.com/releases/noble/release/ubuntu-24.04-server-cloudimg-amd64.img` (200) | `Rocky-<v>-GenericCloud-Base.latest.x86_64.qcow2`, also `Rocky-<v>-GenericCloud.latest...` (same size as `-Base`) and `-LVM` |
| Checksums | `SHA512SUMS` (sha512, GNU format); no `SHA512SUMS.sign`/`.gpg` in `latest/` (404) nor listed in the dated directory | `SHA256SUMS` + `SHA256SUMS.gpg` (detached signature) | per-image `<file>.CHECKSUM` and a directory `CHECKSUM`, BSD format `SHA256 (file) = hex`; signature `CHECKSUM.asc` (9, 10; begins `-----BEGIN PGP SIGNATURE-----`) or `CHECKSUM.sig` (8) |
| Variant to take | `genericcloud`: "Identical to generic but with a reduced set of hardware drivers in the kernel"; `generic` "should run in any environment using cloud-init"; `nocloud` "does not run cloud-init" (https://cloud.debian.org/images/cloud/) | `server-cloudimg-amd64.img` is qcow2: first bytes `Q F I \373` (the qcow2 magic) for jammy, noble and resolute (`curl -r 0-3 ... \| od -c`) | `GenericCloud-Base` (plain partitions) vs `-LVM`; difference beyond the name not verified |
| Size | genericcloud 343,736,320 B; generic 437,321,728 B | 717,777,408 / 621,284,352 / 845,607,424 B | 2,065,760,256 / 649,199,616 / 568,000,512 B |

Sizes from `curl -sIL URL | grep content-length` (and the `# ...: N bytes` line of Rocky's `.CHECKSUM`). devvm downloads the dated Debian image and checks it against `SHA512SUMS` (`/home/dev/devvm/.worktrees/distros/devvm` lines 843–844, 2280–2291; `defaults.env`: `DEVVM_IMAGE_RELEASE=20261026-2643`, `DEVVM_IMAGE_VARIANT=genericcloud`).

**cloud-init, NoCloud and the default user** (from the distributions' `cloud-init` packages installed in containers, not from the images themselves):

| | cloud-init version | `default_user` name in `/etc/cloud/cloud.cfg` | groups | growpart, resizefs modules |
|---|---|---|---|---|
| Debian 13 | 25.1.4-1+deb13u1 | `debian` | adm, audio, cdrom, dialout, dip, floppy, plugdev, sudo, video | yes |
| Ubuntu 22.04 | 26.1-0ubuntu1~22.04.2 | `ubuntu` | … lxd, netdev, plugdev, sudo, video | yes |
| Ubuntu 26.04 | 26.2-0ubuntu1~26.04.3 | `ubuntu` | adm, cdrom, dip, lxd, sudo | yes |
| Rocky 8 | 23.4-7 (release `el8_10` plus Rocky's suffix) | `cloud-user` | adm, systemd-journal | yes |
| Rocky 10 | 24.4-7.el10_2.1.rocky.0.1 | `cloud-user` | adm, systemd-journal | yes |

Whether Rocky's GenericCloud images override the default user (e.g. to `rocky`): not verified. devvm's `users:` list names only its own user, without `default`, so the image's default user is not created either way (cloud-init semantics, not verified here). Ubuntu's package sets `datasource_list: [ NoCloud, ConfigDrive, … ]`; Debian's and Rocky's packages set none in `cloud.cfg` (cloud-init's built-in list then applies). That the images accept a NoCloud seed ISO labelled `cidata`: verified for Debian 13 only by devvm's use; for Ubuntu and Rocky images not verified (the label itself: see section 4).

**Quirks**

- Serial console vs display: devvm passes `--graphics none ... --video virtio` with the comment "without any display device the Debian kernel resets right after GRUB" (`/home/dev/devvm/.worktrees/distros/devvm`, the `virt-install` call near line 2333). Not checked for Ubuntu or Rocky images.
- Rocky 10's CPU level: "The supported architectures are x86-64-v3, riscv64, aarch64, ppc64le, and s390x" for Rocky 10, "x86-64-v2, aarch64, ppc64le, and s390x" for Rocky 9 (https://docs.rockylinux.org/releases/). devvm uses `--cpu host-passthrough`, so a Rocky 10 guest needs a host CPU with x86-64-v3 (this machine: `/lib64/ld-linux-x86-64.so.2 --help` shows "x86-64-v3 (supported, searched)").
- virtio drivers: the Debian `genericcloud` kernel has a reduced driver set (quote above); virtio for the others not verified.

### 3. osinfo ids

`osinfo-query os short-id=<id>` in containers after installing `libosinfo-bin osinfo-db` (Debian/Ubuntu) or `libosinfo osinfo-db` (Rocky):

| id | Debian 13 (osinfo-db 0.20250606-1) | Ubuntu 22.04 (0.20250124-0ubuntu0.22.04.1) | Ubuntu 24.04 (0.20250606-0ubuntu0.24.04.1) | Ubuntu 26.04 (0.20250606-1ubuntu2) | Rocky 9 (20260812-1.el9) | Rocky 10 (20260812-1.el10) |
|---|---|---|---|---|---|---|
| debian13 | yes | yes | yes | yes | yes | yes |
| ubuntu22.04, ubuntu24.04 | yes | yes | yes | yes | yes | yes |
| **ubuntu26.04** | no | no | no | no | yes ("Ubuntu 26.04") | yes |
| rocky8, rocky9 | yes | yes | yes | yes | yes | yes |
| **rocky10** | no | no | no | no | yes | yes |
| linux2022, linux2024 | yes | yes | yes | yes | linux2024 yes | linux2024 yes |
| linux2026, debian14 | no | no | no | no | no | no |

Rocky 8's osinfo-db is 20250606-1.el8_10 (`dnf repoquery`); ids not queried there. Debian 12 (`debian12`) is known everywhere checked.

`virt-install` with an unknown id fails: on this machine (virt-install 5.0.0, osinfo-db 0.20250606-1) `virt-install --osinfo ubuntu26.04 --name x --print-xml --memory 512 --import --disk none --network none` → `ERROR    Unknown OS name 'ubuntu26.04'. See \`--osinfo list\` for valid values.` `virt-install --osinfo list` includes `generic`, `linux2024`, `linux2022`, … The man page (`man virt-install`, section `--osinfo`): `require=on|off` "If on, virt-install errors if no OS value is set or detected"; `--osinfo detect=on,name=OSNAME` uses OSNAME as fallback when detection fails; "If no OS is detected, we will fail in most common cases. This fatal error was added in 2022 … set the environment variable VIRTINSTALL_OSINFO_DISABLE_REQUIRE=1". Detection "is presently only attempted for URL and CDROM installs", so for `--import` of a cloud image an explicit known id (or `linux2024`/`generic`) is needed.

### 4. Releases as host

Versions are the apt candidate or the newest dnf version, with EPEL and CRB/PowerTools enabled on Rocky; repository in brackets for Rocky (A = AppStream, B = BaseOS, E = EPEL).

| Package (Debian name / Rocky name) | Debian 13 | Ubuntu 22.04 | Ubuntu 24.04 | Ubuntu 26.04 | Rocky 8 | Rocky 9 | Rocky 10 |
|---|---|---|---|---|---|---|---|
| qemu-system-x86 / qemu-kvm | 10.0.13 | 6.2 | 8.2.2 | 10.2.1 | 6.2.0 (A, module `virt:rhel`) | 10.1.0 (A) | 10.1.0 (A) |
| qemu-utils / qemu-img | 10.0.13 | 6.2 | 8.2.2 | 10.2.1 | 6.2.0 | 10.1.0 | 10.1.0 |
| libvirt-daemon-system, libvirt-clients / libvirt, libvirt-client | 11.3.0 | 8.0.0 | 10.0.0 | 12.0.0 | 8.0.0 (A, module) | 11.10.0 | 12.5.0 |
| virtinst / virt-install | 5.0.0 | 4.0.0 | 4.1.0 | 5.1.0 | 3.2.0 | 5.1.0 | 5.1.0 |
| virtiofsd | 1.13.2 | none (C virtiofsd in `qemu-system-common`: `/usr/lib/qemu/virtiofsd`) | 1.10.0 | 1.13.2 | none (`/usr/libexec/virtiofsd` in `qemu-kvm-common` 6.2.0) | 1.13.3 (A) | 1.13.3 (A) |
| virtiofsd path | `/usr/libexec/virtiofsd` and `/usr/lib/qemu/virtiofsd` | `/usr/lib/qemu/virtiofsd` | both, as Debian | both | `/usr/libexec/virtiofsd` | `/usr/libexec/virtiofsd` | `/usr/libexec/virtiofsd` |
| xorriso | 1.5.6 | 1.5.4 | 1.5.6 | 1.5.6 | 1.4.8 (A) | 1.5.4 (A) | 1.5.6 (A) |
| genisoimage | 1.1.11 | 1.1.11 | 1.1.11 | 1.1.11 | 1.1.11 (A) | 1.1.11 (E) | 1.1.11 (E) |
| python3-yaml / python3-pyyaml | 6.0.2 | 5.4.1 | 6.0.1 | 6.0.3 | 3.12 | 5.4.1 | 6.0.1 |
| openssh-client(s) | 10.0p1 | 8.9p1 | 9.6p1 | 10.2p1 | 8.0p1 | 9.9p1 | 9.9p1 |
| curl | 8.14.1 | 7.81.0 | 8.5.0 | 8.18.0 | 7.61.1 | 7.76.1 | 8.12.1 |
| git | 2.47.3 | 2.34.1 | 2.43.0 | 2.53.0 | 2.43.7 (A) | 2.52.1 (A) | 2.52.1 (A) |
| python3 | 3.13.5 | 3.10.6 | 3.12.3 | 3.14.3 | 3.6.8 (`python36`, A; also python38, python39, python3.11, python3.12) | 3.9.25 (also 3.11, 3.12, 3.14 in A; 3.13 in E) | 3.12.16 (also 3.14 in A; 3.13 in E) |
| gh | 2.46.0 | 2.4.0 | 2.45.0 | 2.46.0 | none | 2.104.0 (E) | 2.104.0 (E) |
| podman | 5.4.2 | 3.4.4 | 4.9.3 | 5.7.0 | 4.9.4 (A, module) | 5.8.5 | 6.1.4 |
| glibc | 2.41 | 2.35 | 2.39 | 2.43 | 2.28 | 2.34 | 2.39 |

Commands: `apt-cache policy PKG` and `dpkg -s libc6` in the Debian/Ubuntu containers; `dnf repoquery ...`, `rpm -q glibc`, `dnf module list` in the Rocky containers; paths from `dpkg -L`/`ls` after installing, `rpm -ql virtiofsd`, `dnf repoquery --whatprovides '*/libexec/virtiofsd'`, and for Ubuntu 22.04 `apt-get download qemu-system-common; dpkg -c ...` (lists `./usr/lib/qemu/virtiofsd`).

Package dependencies: on Ubuntu 22.04/24.04, `virtinst` `Depends: e2fsprogs, xorriso, gir1.2-libosinfo-1.0, python3-gi, python3-libvirt, python3-libxml2, python3-requests`; on Debian 13 and Ubuntu 26.04 `virtinst` is a transitional package depending on `virt-install` (`apt-cache show virtinst`). Ubuntu 26.04's `qemu-system-x86` additionally depends on `ubuntu-virt`.

**Seed ISO for `--cloud-init`.** virt-manager's `virtinst/install/installerinject.py` (https://raw.githubusercontent.com/virt-manager/virt-manager/main/virtinst/install/installerinject.py, and the installed copy `/usr/share/virt-manager/virtinst/install/installerinject.py` in Debian 13 (5.0.0), Ubuntu 22.04 (4.0.0), 24.04 (4.1.0), 26.04 (5.1.0)): `programs = ["xorrisofs", "genisoimage", "mkisofs"]`, the first found by `shutil.which`, and `if cloudinit: cmd.extend(["-V", "cidata"])`. `xorrisofs`/`mkisofs` come from `xorriso` on all seven releases (Rocky: `dnf repoquery --whatprovides '*/bin/mkisofs'` → `xorriso` in AppStream, `genisoimage` in EPEL on 9/10, AppStream on 8). Rocky's `virt-install` requirements on an ISO tool: `dnf repoquery --requires virt-install | grep -Ei 'iso|xorr'` printed nothing, so whether it pulls in xorriso: not verified.

**python3-yaml:** devvm does not use it; its only Python use is `python3 -c` on `qemu-img info --output=json` (`grep -n 'yaml\|python3 -c' /home/dev/devvm/.worktrees/distros/devvm` → line 2972 only).

**QEMU user and groups** (after installing libvirt in the container; `grep /etc/group /etc/passwd`):

| | QEMU runs as | `libvirt` group | `kvm` group |
|---|---|---|---|
| Debian 13 | `libvirt-qemu` (uid 64055) | yes | yes |
| Ubuntu 22.04 / 24.04 / 26.04 | `libvirt-qemu` (uid 64055) | yes | yes |
| Rocky 8 / 9 / 10 | `qemu` (uid 107, member of `kvm`; Rocky 9/10 `/usr/lib/sysusers.d/libvirt-qemu.conf`: `u qemu 107:qemu "qemu user"`, `m qemu kvm`) | yes (`/usr/lib/sysusers.d/libvirt.conf`: `g libvirt -`; Rocky 8 group created by the package) | yes (gid 36) |

devvm's messages name the `libvirt-qemu` user (`/home/dev/devvm/.worktrees/distros/devvm` lines 218, 280, 290, 323). libvirt's documentation: "The directories containing disk images must either have their ownership set to match the user/group configured for QEMU" or allow search by others, `chmod o+x` (https://libvirt.org/drvqemu.html).

**Daemons.** Rocky 8 ships `libvirtd` and `virtqemud` units; Rocky 9 and 10 presets enable the modular daemon: `/usr/lib/systemd/system-preset/*.preset` after `dnf install libvirt-daemon-kvm` contains `enable virtqemud.socket`, `enable virtqemud-ro.socket`, `enable virtqemud-admin.socket`, `enable virtqemud.service` and a comment "Compatibility with libvirtd sockets for old clients". libvirt's page (https://libvirt.org/daemons.html): the monolithic socket is `/var/run/libvirt/libvirt-sock`, the QEMU modular one `/var/run/libvirt/virtqemud-sock`; `virtproxyd` provides "backcompatibility for clients using the UNIX socket path of the monolithic daemon"; "the RPC client still prefers connecting to the monolithic daemon". Whether `qemu:///system` works unchanged on Rocky 10 (it is expected to via socket activation): not verified on a running host.

**SELinux (Rocky).** https://libvirt.org/drvqemu.html : "It is required that any disk image assigned to a QEMU virtual machine is labelled with system_u:object_r:virt_image_t"; `/var/lib/libvirt/images` "has this label"; for other locations the administrator must label; sVirt "will also automatically relabel exclusive access disk images"; `<shared>` disks get `svirt_image_t:s0`, `<readonly>` disks `svirt_content_t:s0`. Red Hat's pattern for a pool elsewhere (RHEL 6 Virtualization Security Guide, https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/6/html-single/virtualization_security_guide/index , found by search, read through the summariser): `semanage fcontext -a -t virt_image_t "/virtstorage(/.*)?"` then `restorecon -R -v /virtstorage`; the RHEL 5 guide advises against storage in home directories. A current RHEL 9/10 statement on pools in home folders, and SELinux labels for virtiofs shares: not verified.

### 5. Upstream sources for host dependencies

- **gh:** latest release `v2.107.0`, published 2026-12-10T22:12:56Z (`gh api repos/cli/cli/releases/latest`). Official repositories (https://raw.githubusercontent.com/cli/cli/trunk/docs/install_linux.md , checked with `curl | grep`): apt `deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main`, key `https://cli.github.com/packages/githubcli-archive-keyring.gpg`; rpm `https://cli.github.com/packages/rpm/gh-cli.repo` (`dnf config-manager addrepo --from-repofile=` for DNF5, `--add-repo` for DNF4). Line 275 and 466: "As of November 2025, GitHub CLI maintainers strongly recommend [official Debian packages](#debian) especially as the community-distributed `2.45.x` / `2.46.x` version is broken due to deprecated GitHub APIs." EPEL is not mentioned on that page.
- **Python:** https://www.python.org/downloads/source/ lists source tarballs only ("Python Source Releases"; no Linux binary builds named); "Latest Python 3 Release - Python 3.15.3", dated Dec. 8, 2026. uv: "As Python does not publish official distributable CPython binaries, uv instead uses pre-built distributions from the Astral `python-build-standalone` project" (https://docs.astral.sh/uv/concepts/python-versions/). `uv` 0.13.14 (latest, 2026-12-10, `gh api repos/astral-sh/uv/releases/latest`) offers for `linux-x86_64-gnu` the newest patch of each minor: 3.8.20, 3.9.25, 3.10.22, 3.11.18, 3.12.16, 3.13.18, 3.14.10, 3.15.2 (`uv python list --all-versions --only-downloads` in `python:3.12-slim`). python-build-standalone latest release `20261211` (2026-12-11). glibc minimum of these builds: not verified.
- **Docker CE:** Debian 13 and 12 (https://docs.docker.com/engine/install/debian/); Ubuntu 26.10, 26.04, 24.04, 22.04 (https://docs.docker.com/engine/install/ubuntu/); RHEL 8, 9, 10 with `dnf config-manager --add-repo https://download.docker.com/linux/rhel/docker-ce.repo`, Rocky not named on that page (https://docs.docker.com/engine/install/rhel/); Rocky is listed among supported platforms on https://docs.docker.com/engine/install/ . With that repository added in the Rocky 8, 9 and 10 containers (`baseurl=https://download.docker.com/linux/rhel/$releasever/$basearch/stable`), `dnf repoquery` resolves `docker-ce` 29.10.2, `docker-ce-cli` 29.10.2, `containerd.io` 2.4.3, `docker-buildx-plugin` 0.39.1, `docker-compose-plugin` 5.8.1 on all three. Upstream: `docker-v29.10.2`, 2026-12-10T21:46:02Z (`gh api repos/moby/moby/releases/latest`).
- **Claude Code** (https://code.claude.com/docs/en/setup): operating systems "Ubuntu 20.04+", "Debian 10+", "Alpine Linux 3.19+" (plus macOS, Windows); native installer `curl -fsSL https://claude.ai/install.sh | bash`; signed apt, dnf ("For Fedora and RHEL", `baseurl=https://downloads.claude.ai/claude-code/rpm/stable`) and apk repositories. No glibc version is stated. Tried on Rocky 8 (`podman run docker.io/rockylinux/rockylinux:8 bash -c 'curl -fsSL https://claude.ai/install.sh | bash; ~/.local/bin/claude --version; ldd --version'`): installed, `2.1.346 (Claude Code)`, `ldd (GNU libc) 2.28`.
- **QEMU, libvirt upstream:** highest non-rc tags `v11.1.4` (`gh api --paginate repos/qemu/qemu/tags`) and `v12.10.0` (`gh api repos/libvirt/libvirt/tags`); release dates not looked up.

### 6. Releases as guest

**devvm's default packages** (`DEVVM_PACKAGES="git curl ca-certificates docker.io docker-compose docker-buildx"`, `/home/dev/devvm/.worktrees/distros/defaults.env` line 37; cloud-init `packages:` from `user_data_extra`):

| | Debian 13 | Ubuntu 22.04 | Ubuntu 24.04 | Ubuntu 26.04 | Rocky 8/9/10 |
|---|---|---|---|---|---|
| docker.io | 26.1.5 | 29.1.3 | 29.1.3 | 29.1.3 | none (`docker` not available) |
| docker-compose | 2.26.1 (Compose v2) | 1.29.2 (Compose v1) | 1.29.2 (v1) | **no candidate** (`apt-cache policy` → `Candidate: (none)`) | none |
| docker-compose-v2 | none | 2.40.3 | 2.40.3 | 2.40.3 | none |
| docker-buildx | 0.13.1 | 0.30.1 | 0.30.1 | 0.30.1 | none |
| docker-buildx-plugin | none | none | none | none | Docker CE repo 0.39.1 |
| git, curl, ca-certificates | yes | yes | yes | yes | yes (B/A) |
| podman-docker | — | — | — | — | 4.9.4 / 5.8.5 / 6.1.4 (A) |

**setup-dev and enrolment tools** (`xvfb xterm xdotool imagemagick`, `/home/dev/devvm/.worktrees/distros/guest/setup-dev.sh`; Werkstatt's enrolment adds `gh` and installs with `apt-get`, `enrolment/place.d/20-installs` line 180):

| | Debian 13 | Ubuntu 22.04 | Ubuntu 24.04 | Ubuntu 26.04 | Rocky 8 | Rocky 9 | Rocky 10 |
|---|---|---|---|---|---|---|---|
| Xvfb (`xvfb` / `xorg-x11-server-Xvfb`) | 21.1.16 | 21.1.4 | 21.1.12 | 21.1.22 | 1.20.11 (A) | 1.20.11 (A) | **none** (no package provides `*/bin/Xvfb`) |
| xterm | 398 | 372 | 390 | 407 | 331 (A) | 366 (A) | 389 (A) |
| xdotool | 3.20160805.1 | same | same | same | 3.20150503.1 (E) | 3.20211022.1 (E) | **none** |
| imagemagick / ImageMagick | 7.1.1.43 | 6.9.11.60 | 6.9.12.98 | 7.1.2.18 | 6.9.13.61 (E) | 6.9.13.61 (E) | 7.1.2.36 (E) |
| nodejs (distribution) | 20.19.2 | 12.22.9 | 18.19.1 | 22.22.1 | 10.24.0 default, streams up to 26 (module) | 16.20.2 default, streams 18–26 (module) | 22.23.5 (A) |
| `/usr/sbin/runuser` | util-linux | util-linux | util-linux | util-linux | util-linux 2.32.1 (B) | 2.37.4 (B) | 2.40.2 (B) |

Node.js 22 from nodejs.org: "GNU/Linux | x64 | kernel >= 4.18, glibc >= 2.28 | Tier 1 | e.g. Ubuntu 20.04, Debian 10, RHEL 8", and "Binaries produced on these systems are compatible with glibc >= 2.28 and libstdc++ >= 6.0.25" (https://raw.githubusercontent.com/nodejs/node/v22.x/BUILDING.md). Tried: newest 22.x from `https://nodejs.org/dist/index.json` was v22.24.0; its `node-v22.24.0-linux-x64.tar.xz` runs in `rockylinux:8` (`node --version` → `v22.24.0`).

**Python for Werkstatt's machine side.** Files: every file with a Python shebang or `.py` suffix under `bin/`, `enrolment/` (recursively) and `tools/` of `/home/dev/werkstatt/.worktrees/distros`: 23 files; shebangs `#!/usr/bin/python3 -I` (16), `#!/usr/bin/env python3` (3), `#!/usr/bin/env -S python3 -I` (3), one `.py` without. Parsed with `ast.parse` (what `py_compile` does first) in `python:<v>-slim`: 3.6.15 fails on `enrolment/commands/werkstatt-done` and `tools/check_text.py` (`SyntaxError: invalid syntax`); 3.9.25, 3.10.22, 3.11.18, 3.12.16: no failures. `vermin --no-tips --violations -t=3.6-` (vermin 1.9.2): "Minimum required versions: 3.8" (named expressions in `tools/check_text.py`; `subprocess.run(capture_output, text)` 3.7); with `--eval-annotations -t=3.9-` no violations. So the minimum is 3.8 by static analysis; run-time use of newer library functions beyond vermin's knowledge: not verified. `/usr/bin/python3` per release: see section 4; on Rocky 8 `/usr/bin/python3` does not exist in the base image (`ls` → no such file; `/usr/libexec/platform-python` → 3.6.8), and `dnf install python3` installs `python36` 3.6.8, which fails.

**Groups, sudo, shell** (base container images; cloud images not checked):

- `sudo` group: Debian 13 and Ubuntu have `sudo` (gid 27); Rocky 8/9/10 have `wheel` (gid 10) and `adm`, no `sudo` (`grep /etc/group`). devvm's user-data puts the user in `groups: [sudo, docker, adm]` and gives `sudo: ALL=(ALL) NOPASSWD:ALL` (`/home/dev/devvm/.worktrees/distros/cloud-init/user-data.tmpl`). cloud-init's `add_user` (Rocky 10's cloud-init 24.4, `cloudinit/distros/__init__.py`): `create_groups` defaults to true and `for group in groups: if not util.is_group(group):` creates it; so on Rocky an empty `sudo` group is created and the `sudo:` rule (written to `/etc/sudoers.d` by cloud-init, not verified on Rocky) gives the rights.
- `/etc/sudoers.d`: absent in the Rocky base containers because `sudo` is not installed there; `sudo` is in BaseOS (1.9.5p2 / 1.9.17p2 / 1.9.17). Presence in the cloud images: not verified.
- `groupadd`, `runuser`, `mount -t virtiofs` (fstab line `TAG TARGET virtiofs defaults,nofail`), `systemctl daemon-reload` and `systemctl enable --now docker` in devvm's `guest_setup_script`/`user_data_extra` (`/home/dev/devvm/.worktrees/distros/devvm` lines 1442–1535) are the same on all families (shadow-utils/util-linux/systemd on Rocky: `dnf repoquery --whatprovides`); `systemctl enable --now docker` needs Docker CE's `docker.service` on Rocky (with `podman-docker` there is no `docker` service; devvm guards with `command -v docker`, which `podman-docker` provides — then `enable --now docker` fails; not tried). virtiofs needs guest kernel Linux 5.4 or later (https://libvirt.org/kbase/virtiofs.html); all releases of the set have newer kernels (not looked up per release).
- `~/.local/bin`: Debian 13 and Ubuntu `/etc/skel/.profile` lines 25–26 add it in login shells only if it exists (`if [ -d "$HOME/.local/bin" ]`). Rocky 8/9/10 `/etc/skel/.bashrc` lines 9–11: `if ! [[ "$PATH" =~ "$HOME/.local/bin:$HOME/bin:" ]]; then PATH="$HOME/.local/bin:$HOME/bin:$PATH"` (in every interactive bash). devvm's user-data sets `shell: /bin/bash`; `useradd`'s default shell is `/bin/sh` on Debian/Ubuntu (`/etc/default/useradd`), Ubuntu 22.04's `adduser` `/bin/bash`.

### 7. GitHub Actions runners

- Images (https://raw.githubusercontent.com/actions/runner-images/main/README.md): Ubuntu 26.04 x64 (`ubuntu-latest`, `ubuntu-26.04`), Ubuntu 24.04 (`ubuntu-24.04`), Ubuntu 22.04 (`ubuntu-22.04`), each also `-arm`. The README marks none as deprecated or beta and gives no dates; it supports "2 GA images and 1 beta image at a time". A deprecation announcement for 22.04: not checked (the announcement list could not be read: this machine's reading guard refuses `gh search issues --json title`).
- KVM: GitHub changelog 2023-02-22, "Hardware accelerated Android virtualization on Actions Linux larger hosted runners" (https://github.blog/changelog/2023-02-22-hardware-accelerated-android-virtualization-on-actions-windows-and-linux-larger-hosted-runners/), and 2024-04-02, "GitHub Actions: Hardware accelerated Android virtualization now available" (https://github.blog/changelog/2024-04-02-github-actions-hardware-accelerated-android-virtualization-now-available/), extending it to the standard 2-vCPU Linux runners with a udev rule for `/dev/kvm`; both read through a search summary only. devvm's own workflow uses it: `/home/dev/devvm/.worktrees/distros/.github/workflows/tests.yml` runs `runs-on: ubuntu-26.04` with `KERNEL=="kvm", GROUP="kvm", MODE="0666"` in `/etc/udev/rules.d/99-kvm4all.rules`. A community issue (actions/runner-images#12933, read with `werkstatt-read actions/runner-images 12933`, text of `josecelano`, created 2025-09-01, not edited) asks GitHub to document nested virtualisation, which it says works with Multipass. No GitHub documentation page stating nested virtualisation on standard runners was found.
- Container jobs: "Use `jobs.<job_id>.container` to create a container to run any steps in a job that don't already specify a container", e.g. `runs-on: ubuntu-latest` / `container: node:18` (https://docs.github.com/en/actions/how-tos/write-workflows/choose-where-workflows-run/run-jobs-in-a-container). The page as summarised does not state the Linux-runner requirement; lint and unit in `debian:13` or `rockylinux/rockylinux:9` containers are therefore possible as far as this page goes, not tried.

### Not verified

- Whether the Ubuntu and Rocky cloud images accept devvm's NoCloud seed, boot with `--graphics none --video virtio`, and grow the root partition (cloud-init packages enable growpart, images not booted).
- Rocky images' default user (package default `cloud-user`).
- `qemu:///system` against `virtqemud` on a Rocky 10 host; SELinux labelling for a pool in a home folder and for virtiofs shares on Rocky 9/10 (only RHEL 5/6 guides and libvirt's general page found).
- Whether Rocky's `virt-install` pulls in an ISO tool.
- The glibc minimum of python-build-standalone builds; release dates of QEMU 11.1.4 and libvirt 12.10.0.
- A runner-images deprecation date for `ubuntu-22.04`.
