## ADDED Requirements

### Requirement: The guest is chosen by one SPEC, Debian 13 by default
`devvm create` SHALL take the guest from `--image SPEC`, else from `DEVVM_IMAGE` (settings in devvm's usual order), else `debian:13`. A SPEC containing `://` SHALL be read as a URL; otherwise one containing `/` as an OCI reference, which the libvirt backend SHALL refuse; otherwise as a short name `FAMILY:VERSION`. The variables `DEVVM_IMAGE_BASE_URL`, `DEVVM_IMAGE_RELEASE`, `DEVVM_IMAGE_VARIANT` and `DEVVM_OS_VARIANT` SHALL NOT be read; when one is set, create SHALL stop and name `DEVVM_IMAGE`. Source: round 136, item 361 and lean 72; design, decision 2.

#### Scenario: No image named (E76)
- **WHEN** a user on a Debian 13 host runs `devvm create` with neither `--image` nor `DEVVM_IMAGE`
- **THEN** the VM is made from the table's `debian:13` entry and runs Debian 13 with Docker

#### Scenario: A short name (E77)
- **WHEN** a user runs `devvm create --image ubuntu:24.04`
- **THEN** the VM runs Ubuntu 24.04, `devvm ssh` reaches it, the VM user has sudo, and `docker run hello-world` works

#### Scenario: An old variable (assumed)
- **WHEN** a project's `config.env` sets `DEVVM_IMAGE_RELEASE`
- **THEN** create stops before anything is made, and the message names `DEVVM_IMAGE` and the README's section on it

### Requirement: Short names resolve through one table
devvm SHALL resolve a short name through the file `images` in its root: one line per name, `NAME key=value …`, `#` starting a comment, with the keys `url` (a dated build), `sha256`, `osinfo`, `family` (`debian`, `ubuntu` or `el`) and `eol`; keys it does not know SHALL be ignored. A name the table lacks SHALL be refused before any download, with the names of the table. Every entry's `eol` SHALL lie in the future of the day the tests run. Source: fixed interface of round 136 (lean 72); design, decisions 1 and 4.

#### Scenario: An unknown short name (E79)
- **WHEN** a user runs `devvm create --image debian:12`
- **THEN** create stops before any download and lists the short names of the table

#### Scenario: An entry past its end (assumed)
- **WHEN** the tests run after the `eol` of an entry
- **THEN** a unit test fails and names the entry

### Requirement: A URL names its checksum and family
A URL SHALL be `https://` and SHALL carry a fragment of `&`-separated `key=value` pairs with `sha256=` (64 hex digits) and `family=` (`debian`, `ubuntu` or `el`), and MAY carry `osinfo=`. A URL without them, or with another key, SHALL be refused before any download, with the form in the message. A URL with a user or password before its host SHALL be refused, naming `~/.netrc`, which the download reads. A download whose sha256 differs SHALL NOT be used. `devvm images SPEC` SHALL check a SPEC as create does and make nothing. Source: round 136, item 361 ("a form of URL … to not limit the user to our choices") and lean 72; design, decision 3; review 1 of this change, findings 3 and 5.

#### Scenario: Credentials in the URL
- **WHEN** a user runs `devvm create --image 'https://u:p@example.org/x.qcow2#sha256=…&family=debian'`
- **THEN** create stops before anything is made, the message names `~/.netrc` and does not show the password

#### Scenario: A wrong checksum (E78)
- **WHEN** a user runs `devvm create --image 'https://example.org/x.qcow2#sha256=00…00&family=debian'` and the file's sha256 differs
- **THEN** create stops, no file is stored as a base image, and the message names the expected and the actual checksum

#### Scenario: No checksum (E79)
- **WHEN** a user runs `devvm create --image https://example.org/x.qcow2`
- **THEN** create stops before any download and shows `https://…qcow2#sha256=HEX&family=debian|ubuntu|el[&osinfo=ID]`

### Requirement: Base images are stored by checksum
devvm SHALL store a downloaded base image as `<pool>/base/sha256-HEX.qcow2` and SHALL reuse it for every SPEC with that checksum; a second create of the same image SHALL wait for a download in progress rather than start its own. `prune` SHALL keep every image that backs a VM disk, the image of the current setting, and every image changed (the later of mtime and ctime) in the last 7 days. Source: design, decision 6.

#### Scenario: A pool shared with another devvm (2026-12-12)
- **WHEN** another checkout's devvm, of an older version, has just downloaded `base/debian-13-genericcloud-amd64-20261026-2643.qcow2` for a create, and `devvm prune` of this version runs before that disk exists
- **THEN** prune says "keep … (changed in the last 7 days)" for it and deletes it only once it has been unused for 7 days

#### Scenario: Two names for one file (assumed)
- **WHEN** a user creates a VM with a short name and another with the URL and checksum of the same entry
- **THEN** the image is downloaded once and both disks are backed by the same file

### Requirement: An osinfo id the host does not know falls back
When the host's `virt-install --osinfo list` lacks the image's osinfo id, create SHALL pass `linux2024` and say so in one line. Source: research (`ubuntu26.04`, `rocky10` unknown on Debian 13 and Ubuntu hosts); design, decision 7.

#### Scenario: Ubuntu 26.04 on a Debian 13 host (E81)
- **WHEN** a user on a Debian 13 host runs `devvm create --image ubuntu:26.04`
- **THEN** create says that the host does not know `ubuntu26.04` and uses `linux2024`, and the VM works

### Requirement: Packages and the administrator group follow the guest's family
`DEVVM_PACKAGES` SHALL default to `git curl ca-certificates @docker`, and `@docker` SHALL stand for the family's Docker packages (Docker CE from Docker's repository on `el`, signed with Docker's key as devvm ships it; no key is fetched when a guest is made). The VM user SHALL be in the family's administrator group (`sudo` or `wheel`). `setup-dev` SHALL choose apt or dnf from the guest's `/etc/os-release`, enable EPEL and CRB on `el`, and, where a tool has no package (Xvfb, xdotool on Rocky 10), install the rest and say in one line which is missing. Source: lean 73; design, decisions 8 to 11.

#### Scenario: A Rocky guest (E77)
- **WHEN** a user runs `devvm create --image rocky:9` and then `devvm setup-dev`
- **THEN** Docker CE runs in the VM, the user is in `wheel` and `docker`, and Xvfb, xterm, xdotool and ImageMagick are installed

#### Scenario: A project's own packages (assumed)
- **WHEN** a project's `config.env` sets `DEVVM_PACKAGES="$DEVVM_PACKAGES build-essential"` and the guest is `ubuntu:26.04`
- **THEN** the VM has `docker-compose-v2` and `build-essential`, and cloud-init reports no package error
