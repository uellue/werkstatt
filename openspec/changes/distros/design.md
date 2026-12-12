# Design of `distros`

Not reviewed by a person. Written in the agent machine `werkstatt-dev`. A decision marked [D 136: …] rests on the principal's words or a lean the principal accepted in round 136; one marked "lean" names the accepted lean of the chat (items 70 to 82 of round 136); one marked "proposal" is this agent's and is put to the principal on uellue-bot/werkstatt#107.

## Facts (from `design/research/distros-2026-12.md`, 2026-12-12)

- **The set:** Debian 13 (to 2028-08-09), Ubuntu 22.04 (to May 2027), 24.04 (to May 2029), 26.04 (to May 2031), Rocky 9 (active support to 2027-05-31, security to 2032), Rocky 10 (active to 2030). Debian 12 left standard support on 2026-07-11. Rocky 8's active support ended 2024-05-31; it gets security fixes to 2029, and its last cloud image is from 2024-05-28.
- **Images:** Debian `genericcloud` with `SHA512SUMS` (unsigned); Ubuntu `server-cloudimg-amd64.img` (qcow2) with `SHA256SUMS` and a detached signature; Rocky `GenericCloud-Base` with BSD-style `CHECKSUM` (SHA256) and a signature. All have dated builds and a "latest" alias.
- **osinfo:** Debian 13's and Ubuntu's osinfo-db do not know `ubuntu26.04` or `rocky10`; `virt-install` then fails with "Unknown OS name". `linux2024` is known on every host of the set.
- **Hosts:** QEMU 6.2 to 10.2 and libvirt 8.0 to 12.5 across the set; Ubuntu 22.04 has only the old C virtiofsd at `/usr/lib/qemu/virtiofsd`; Rocky runs QEMU as `qemu`, not `libvirt-qemu`, needs `virt_image_t` on disk images under SELinux, and enables `virtqemud`. virt-install builds the seed ISO with the first of `xorrisofs`, `genisoimage`, `mkisofs`; `xorriso` exists on every release.
- **gh:** the distributions ship 2.4.0 (Ubuntu 22.04), 2.45.0 or 2.46.0 (Ubuntu 24.04, Debian 13, Ubuntu 26.04), which gh's own install page calls broken, 2.104.0 in EPEL (Rocky 9, 10). Upstream 2.107.0 from `cli.github.com` apt and rpm repositories.
- **Python:** `/usr/bin/python3` is 3.9 (Rocky 9) to 3.14 (Ubuntu 26.04); Rocky 8's is 3.6 and not installed by default. Werkstatt's scripts need 3.8 (vermin) and do not parse with 3.6.
- **Guests:** Ubuntu 26.04 has no `docker-compose` package (Compose v2 is `docker-compose-v2` on Ubuntu); Rocky has no Docker packages, and Docker CE's RHEL repository serves 8, 9 and 10. Rocky has `wheel`, not `sudo`. Rocky 10 has neither Xvfb nor xdotool, even with EPEL and CRB, and needs an x86-64-v3 CPU.

## Decisions

1. **The supported set is looked up, not fixed in code.** It is the distributor's standard support on the day of a release of devvm [lean 70; D 136: 365]. Each entry of the short-name table carries the end date of its release's standard support; a test fails when an entry's date has passed, so that the table is pruned and a new release added at the next change. For Rocky, "standard support" is read as Rocky's *active support*, so Rocky 8 is out (question 1).

2. **`--image SPEC` and `DEVVM_IMAGE`, read in one order** [lean 72; fixed interface of the common brief]. SPEC containing `://` is a URL; otherwise one containing `/` is an OCI reference (Mission B; with the libvirt backend refused: "an OCI image needs --backend podman or docker"); otherwise a short name `FAMILY:VERSION`. `--image` wins over `DEVVM_IMAGE` from the environment, a project's `config.env` and `site.env`, in devvm's usual order. Default `DEVVM_IMAGE=debian:13` in `defaults.env`, so nothing changes without it. Proposal.

3. **A URL is pinned by its checksum and says its family** [lean 72: `https://…qcow2#sha256=…`]. Only `https://`. The fragment holds `&`-separated `key=value` pairs: `sha256=HEX` (64 hex digits) required; `family=debian|ubuntu|el` required, since package names and the package tool follow from it; `osinfo=ID` optional (default `linux2024`). An unknown key, a missing `sha256` or `family` is refused before any download, with the form in the message. No `file://` or local path: nobody asked (next step if needed). Proposal for the keys beyond `sha256`.

4. **One table of short names, `images` in devvm's root** [fixed interface; Mission A owns it]. One line per short name, `NAME key=value …`, `#` starts a comment. Keys of the libvirt backend: `url` (a dated build, never "latest"), `sha256` (of that file), `osinfo`, `family` (`debian`, `ubuntu`, `el`), `eol` (end of standard support, `YYYY-MM-DD` or `YYYY-MM`). Mission B adds its keys (e.g. `oci=`) on the same lines; key=value keeps both missions' edits to separate words of a line, and a reader ignores keys it does not know. An unknown short name is refused with the list of names. Proposal (the format).

5. **The table pins sha256 for every family.** Debian publishes only SHA512SUMS; the sha256 of a Debian entry is computed after its download was checked against SHA512SUMS over HTTPS. A script `tools/image-entry` (devvm) does this for a new entry: downloads the dated build, checks it against the distribution's checksum file, prints the line. Signatures of the checksum files are not checked (Debian's is not signed; the pin in a reviewed commit is the trust anchor). Proposal.

6. **Base images are stored by checksum:** `<pool>/base/sha256-HEX.qcow2`. Two URLs of the same file share it, a changed file never overwrites another. `prune` keeps every image that backs a VM disk (as today), the image of the current setting, and every image changed in the last 7 days (the later of mtime and ctime: a download, a rename, libvirt's relabelling when a VM starts on it). Images downloaded by today's devvm keep their names and are kept while a disk uses them. The age rule came in phase 3: a pool is shared by devvm checkouts of different versions, and the branch's prune deleted an image that Mission B's devvm had just downloaded for a create (no disk used it yet, and this table does not name old file names). Keeping every image named by any known table was the other way; it cannot know an older or newer checkout's table, and the age rule covers a create in progress whatever its version. Proposal.

7. **osinfo with a fallback.** devvm passes the table's or URL's id if `virt-install --osinfo list` knows it, otherwise `linux2024` and one line saying so (osinfo only tunes device defaults; virtio is set explicitly). Proposal, from the research fact that `ubuntu26.04` and `rocky10` are unknown on most hosts.

8. **Packages per family, with one placeholder** [lean 73]. `DEVVM_PACKAGES` keeps its meaning and its default becomes `git curl ca-certificates @docker`. `@docker` stands for the family's Docker: `docker.io docker-compose docker-buildx` (debian), `docker.io docker-compose-v2 docker-buildx` (ubuntu), Docker CE from Docker's repository (`docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin`, the repository added by cloud-init's `yum_repos` with Docker's key) on `el`. A project that writes `DEVVM_PACKAGES="$DEVVM_PACKAGES build-essential"` keeps working on Debian and Ubuntu; one that leaves out `$DEVVM_PACKAGES` drops Docker, as today. Other names are the guest's own; a project that supports several families sets its packages next to its `DEVVM_IMAGE`. Proposal (the placeholder; question 5).

9. **The guest's user is an administrator on every family:** cloud-init's `groups:` names the family's admin group (`sudo` on debian and ubuntu, `wheel` on el) beside `docker` and `adm`; the `sudo:` rule stays. Proposal, from the research (Rocky has no `sudo` group).

10. **Guest-side scripts read the family from `/etc/os-release`** (`ID`, `ID_LIKE`): devvm's `setup-dev.sh` and Werkstatt's `20-installs` choose apt or dnf from it, not from what the host passed. A VM made before this change keeps working. On el, EPEL and CRB are enabled for `xdotool` and `ImageMagick`. Proposal.

11. **Rocky 10 guests have no Xvfb and no xdotool.** `setup-dev` and the enrolment install the rest and say in one line that the kaizen hallway test by eye is not available in this guest. Proposal (question 2).

12. **The host's family decides the install lines, the QEMU user and SELinux hints.** devvm and `werkstatt init` read `/etc/os-release` on the host and print apt lines on debian and ubuntu, dnf lines on el (with EPEL where needed), and an unknown family gets the Debian line with "on Debian:" as today. `devvm setup` names `libvirt-qemu` or `qemu`; on a host with SELinux enforcing, a pool outside `/var/lib/libvirt/images` gets the `semanage fcontext … virt_image_t` and `restorecon` lines. virtiofsd is looked for in `/usr/libexec` and `/usr/lib/qemu` as today (covers all). Proposal.

13. **Host dependencies from upstream are supported as well as the distributions'** [lean 71; D 136: 361]. gh: the minimum is the oldest gh that passes Werkstatt's checks (to be found in CI; the distributions' 2.45/2.46 are known to fail `gh pr view`), and `init` says where to get it (`cli.github.com` packages) when the installed one is older. Python: minimum 3.9 for Werkstatt's host and machine scripts (Rocky 9's `/usr/bin/python3`), from the distribution, python.org or uv; scripts keep `#!/usr/bin/env -S python3 -I` and `/usr/bin/python3 -I`. Docker CE: in guests, as decision 8; on the host Mission B's concern. Claude Code: its native installer, as today. Proposal (the minimums; question 4).

14. **gh in agent machines from GitHub's repository on every family.** `enrolment/installs` gets a line `gh=cli.github.com`: the enrolment adds GitHub's apt or rpm repository with its key and installs gh from it. Distribution packages stay with `apt=` and a new `dnf=` line, one of which applies. Proposal (question 3), since it adds a package source to every agent machine (`docs/security.md`).

15. **`werkstatt create --image SPEC`** passes SPEC to `devvm create --agent --image SPEC`, unchanged and unchecked by Werkstatt [fixed interface]. Without it devvm's default holds.

16. **CI: a sample of each family and the span of versions** [lean 74; D 136: 361]:
    - devvm `lint-unit`: a matrix of container jobs on `ubuntu-24.04` runners, `debian:13`, `ubuntu:22.04`, `ubuntu:26.04`, `rockylinux/rockylinux:9`, `rockylinux/rockylinux:10`, each with its own bash, coreutils and python3 (shellcheck once, on one job, where the distribution has it).
    - devvm `e2e`: on `ubuntu-26.04` (QEMU 10.2, libvirt 12.0) with guests `debian:13`, `ubuntu:24.04`, `rocky:9`, one job each; and one job on `ubuntu-22.04` (QEMU 6.2, libvirt 8.0, the oldest of the set) with `debian:13`, live snapshots with shares skipped there as on 24.04.
    - Werkstatt `check`: a matrix of containers as above with each distribution's python3, plus Python 3.9 and the newest release by uv; gh at the oldest supported version and the newest release.
    - Rocky and Debian hosts with real VMs: nested trials in `werkstatt-dev`, not CI.
    The cost of runner minutes is GitHub's free tier for public repositories; the workflows run on pull requests only, as today. Proposal (the sample).

17. **Text:** devvm's README and `design/requirements.md` (operating conditions, N7) and Werkstatt's README, `docs/machine.md`, `docs/security.md` and `design.md` (a line with [D 136: 361]) say which releases are supported and how to choose. Proposal.

18. **git 2.34 as the minimum**, the oldest of the supported set (Ubuntu 22.04's 2.34.1; the others ship 2.43 to 2.53). Werkstatt's whole check passes with it after two changes for 2.34: `werkstatt-code-files` reads the quiet declaration with `check-attr --cached` from an index of BASE's tree (`--source` needs 2.40), and `werkstatt-update` names a forged object that git 2.34 already finds in the fetch as it names one that git fsck finds. `werkstatt init` names an older git as missing. Proposal (from the main session's brief of phase 3).

## Probes, before the code

- **P1** Ubuntu 24.04, 26.04, Rocky 9 and 10 cloud images boot in `werkstatt-dev` with devvm's virt-install line and a NoCloud seed; ssh, sudo, a share and Docker work; the disk grows. Outcome in `probes.md`.
- **P2** Docker CE from Docker's RHEL repository through cloud-init's `yum_repos` on Rocky 9 and 10.
- **P3** devvm on a nested Rocky 9 and Rocky 10 host: `qemu:///system` with `virtqemud`, SELinux enforcing with the default pool, a guest made and reached.

## Questions for the principal, answered

All six answered by the principal in round 137 (items 368 to 373: questions 1 to 6 in this order): "84-89 yes, go with your leans, sounds sensible. In particular the dependencies, sounds good like this." Each lean below is thereby the principal's decision: Rocky 8 is out of the set (its URL still works with `--image`) [D 137: 368]; Rocky 10 guests go without Xvfb and xdotool, said in one line [D 137: 369]; gh from GitHub's repository in agent machines on every family [D 137: 370]; Python 3.9 as Werkstatt's minimum, tested in CI [D 137: 371]; the `@docker` placeholder [D 137: 372]; the two new dependencies, Docker's repository in Rocky guests and GitHub's gh repository in agent machines, accepted [D 137: 373]. Decisions 1, 8, 11, 13 and 14 above rest on these answers.

1. **Rocky 8:** in security support only since 2024-05-31, its last image from May 2024, Python 3.6. Lean: out of the set; a user can still pass its URL.
2. **Rocky 10 lacks Xvfb and xdotool** (no package in Rocky 10, EPEL 10 or CRB). Lean: such guests get the rest and a line that the hallway test by eye is unavailable there.
3. **gh in agent machines from GitHub's repository** (a new package source in every machine). Lean: yes, on every family; the distributions' gh is broken (2.45/2.46) or missing.
4. **Python 3.9 as Werkstatt's minimum,** tested in CI. Lean: yes. (Answered for all six: see above.)
5. **`@docker` in `DEVVM_PACKAGES`** so that a project's `$DEVVM_PACKAGES …` keeps working on every family. Lean: yes.
6. **New runtime dependencies:** none for devvm on a host; in guests, Docker's repository on Rocky [lean 73] and GitHub's gh repository (question 3). Flagged; they stay out of `main` until the principal says so [lean 82].
