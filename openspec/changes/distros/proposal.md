# Proposal: every supported Debian, Ubuntu and Rocky release, as host and as guest

## For people

**What is built:** devvm and Werkstatt run on, and make VMs of, every Debian, Ubuntu LTS and Rocky release in standard support, not only Debian 13. On 2026-12-12 that is Debian 13, Ubuntu 22.04, 24.04 and 26.04, and Rocky 9 and 10 (Rocky 8: question 1 in `design.md`).

**For you:**
- `devvm create --image ubuntu:24.04` (or `DEVVM_IMAGE=rocky:9` in `config.env`) picks the guest. Without it, nothing changes: Debian 13, as today.
- `--image https://…/some.qcow2#sha256=HEX&family=debian` takes any cloud image you name, checked against its checksum.
- `werkstatt create --image SPEC` passes it on to devvm, so an agent machine can run Ubuntu or Rocky.
- On an Ubuntu or Rocky workstation, devvm's and Werkstatt's messages name that distribution's install commands, and gh comes from GitHub's own packages (the distributions' gh is too old or missing).
- CI tests each family, with the oldest and newest versions of Python, gh, QEMU and libvirt in the set.

**To decide:** the questions at the end of `design.md` (Rocky 8; the hallway-test tools on Rocky 10; gh from GitHub's repository in agent machines; Python 3.9 as the minimum; the `@docker` package placeholder). Each has a lean; the work goes on with the leans until you answer on uellue-bot/werkstatt#107.

## For agents

Not reviewed by a person. Written in the agent machine `werkstatt-dev`. Refs uellue-bot/werkstatt#107, uellue-bot/devvm#28. Source: round 136, item 361 (Mission A) and the accepted leans 70 to 74 [D 136: 361, 365]. Facts: `design/research/distros-2026-12.md` (2026-12-12, each with its source). Inventory of today's Debian assumptions: `notes.md` of this change.

## Why

- **Need (the principal, round 136, item 361):** "I'd like to support both as a host and as a guest all supported stable versions of Debian, Ubuntu and Rocky. Ubuntu stable doesn't mean variants … Also, test and support for host dependencies that are often installed directly from upstream such as gh and Python … In CI I'd like to have a sample that includes at least one of each flavor, and a span of very old and very new versions of our dependencies. Towards the user I imagine an option to insert a parameter or URL to specify the guest."
- **Persona:** "the manager" and "a colleague enrolling an agent account in a VM" (`design/stakeholders.md`), whose workstation may run Ubuntu or Rocky rather than Debian.
- **What the request named, and whether that is the whole need:** the parameter or URL for the guest is the principal's own idea of the solution ("I imagine"); the need is a guest of the user's choosing, with a choice not limited to ours. Three families are named; "supported stable" is read as the distributor's standard support on the day (lean 70).

## What Changes

- **devvm:** `create --image SPEC` and `DEVVM_IMAGE`; a table of short names (`images` in devvm's root); per-family packages in cloud-init (Docker on Rocky from Docker's repository) and in `setup-dev`; the host's family read from `/etc/os-release` for install hints, the QEMU user and SELinux; `virt-install --osinfo` with a fallback where the host's osinfo-db lacks the id. The variables `DEVVM_IMAGE_BASE_URL`, `DEVVM_IMAGE_RELEASE`, `DEVVM_IMAGE_VARIANT` and `DEVVM_OS_VARIANT` go.
- **Werkstatt:** `werkstatt create --image SPEC`; `init` and `disponent` name the host family's install commands; the enrolment installs per family (`enrolment/installs` gains a `dnf=` line, gh from GitHub's repository); Python 3.9 as the stated minimum.
- **CI of both:** lint and unit in containers of each release; e2e with one guest of each family; the oldest and newest Python and gh.
- **Docs:** devvm's README and requirements (operating conditions), Werkstatt's README, `docs/machine.md`, `docs/security.md`.
- Behaviour towards the user: unchanged without `--image` on a Debian host, except the messages that name install commands.

## Examples

E76 to E84 (`design/examples.md`).

## Premises nobody confirmed

- That the Ubuntu and Rocky cloud images accept devvm's NoCloud seed, boot with `--graphics none --video virtio` and grow their disk (research, "Not verified"; probe P1).
- That `qemu:///system` works unchanged against Rocky 9/10's `virtqemud` (probe P3).
- That pinned dated builds stay downloadable for the life of a devvm release (Ubuntu's and Rocky's folders of dated builds are pruned at times; not verified how long they stay).
- That standard GitHub runners keep offering KVM (two changelog posts, read through a summary).
- That Docker CE's RHEL repository serves Rocky as RHEL (Docker's install page names RHEL; Rocky only in the platform list).

## Harmless inputs the real flow must refuse or report

- `devvm create --image https://cloud.debian.org/…qcow2` without `#sha256=`: refused before any download (E79).
- `devvm create --image https://…#sha256=` with a wrong checksum: the download is not used (E78).
