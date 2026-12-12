## ADDED Requirements

### Requirement: A backend chosen at create
devvm SHALL make a machine with libvirt, Podman or Docker as `create --backend` or `DEVVM_BACKEND` says, libvirt by default, and SHALL keep that backend for the machine's life. Source: [D 136: 361, 365 (lean 77)]; design, decision 1.

#### Scenario: A Podman machine beside VMs (E90)
- **WHEN** the user runs `devvm create --backend podman` in a checkout on a host that also has libvirt VMs
- **THEN** `devvm ls -a` lists the container and the VMs in one table with the column BACKEND, and `devvm ssh`, `cp`, `push`, `fetch` and `setup-dev` work on the container as on a VM

#### Scenario: The default stays libvirt (assumed)
- **WHEN** the user runs `devvm create` with no backend set anywhere
- **THEN** a libvirt VM is made, as before this change

### Requirement: One name space across backends
A machine name SHALL be unique across libvirt, Podman and Docker, and devvm SHALL act only on containers it labelled as its own. Source: design, decision 2.

#### Scenario: A name already taken (E94)
- **WHEN** a libvirt VM `p-x` exists and the user runs `devvm -n p-x create --backend docker`
- **THEN** devvm refuses, naming libvirt as the place that holds `p-x`, and nothing is made

#### Scenario: A host without libvirt (E99)
- **WHEN** a host has Podman but no libvirt and the user runs `devvm ls -a`
- **THEN** devvm lists the Podman machines and does not stop for libvirt's missing prerequisites

#### Scenario: A tool that does not answer (hallway test of 2026-12-12, bug 1)
- **WHEN** Docker is installed but does not answer, a Docker machine `d-x` exists, and the user runs `devvm -n d-x create --backend podman`
- **THEN** devvm refuses, with Docker's words, how to make it answer, and `DEVVM_CONTAINER_TOOLS=podman` as the way to leave Docker out on purpose; nothing is made

#### Scenario: libvirt does not answer (hallway test of 2026-12-12, bug 2)
- **WHEN** libvirt does not answer and the user runs `devvm ls -a`, or a command on a Podman machine
- **THEN** devvm lists or acts on the containers and says that libvirt's VMs are not seen, with libvirt's words; a libvirt VM is not found for the rest of that command, even where libvirt answers again; `ls` then exits with a failure after its table

#### Scenario: libvirt installed but not running (rebase onto `distros`)
- **WHEN** libvirt's socket is missing at start-up and the user runs `devvm ls -a`, a command on a machine that is not found, or `devvm create`
- **THEN** each says that libvirt is installed but not running and prints the command that starts it, as the `distros` branch's messages do

### Requirement: No systemd and no added capability
devvm SHALL run a container machine without systemd and without any capability or security option beyond the tool's defaults, with Podman and Docker alike: tini as the first process, sshd in the foreground, cloud-init's stages once on the first start. Source: [D 137: 366, 367]; design, decision 4; probe P-B7.

#### Scenario: A Docker machine (assumed)
- **WHEN** the user runs `devvm create --backend docker`
- **THEN** the container is made without `--privileged`, `--cap-add`, `--security-opt` or `--cgroupns`, its first process is `tini`, and `devvm wait` reports cloud-init done

### Requirement: The same commands over ssh
devvm SHALL reach a container machine through its sshd, from the workstation only: for Podman on a port published on `127.0.0.1`, for Docker at the container's address on a network of its own with nothing published; with the same host key checks and forwarding refusals as for a VM. Source: [D 136: 365 (lean 76)]; the principal, 2026-12-12, item 90; design, decision 3.

#### Scenario: A Docker machine from the LAN (review 1, finding 2)
- **WHEN** a host on the LAN, or a libvirt VM, routes a connection to a Docker machine's address, port 22
- **THEN** the workstation does not forward it, and `docker port` of the machine lists nothing

#### Scenario: Agent forwarding into a container (assumed)
- **WHEN** the user runs `devvm ssh -A` on a container machine without `DEVVM_SSH_FORWARD_AGENT=1`
- **THEN** devvm refuses as it does for a VM

### Requirement: The checkout shared with the user's uid
devvm SHALL share the checkout and bind mounts into a container so that files written on either side belong to the host user on both. Source: [D 136: 365 (lean 76)]; design, decisions 4 and 7; probes P-B1, P-B5.

#### Scenario: A file written in the machine (E91)
- **WHEN** the machine's user creates a file in the shared workspace of a Podman or Docker machine
- **THEN** on the host the file belongs to the host user and the host user's group

### Requirement: What containers do not offer is said
devvm SHALL refuse `snapshot`, `reset`, `save`, and `test` without `--no-reset` on a container machine with one message that names the machine, its backend and what to do instead, and SHALL leave Docker's packages out of a container's packages, saying so. Source: [D 136: 365 (lean 76)]; design, decisions 9 and 10.

#### Scenario: A snapshot asked of a container (E92)
- **WHEN** the user runs `devvm snapshot` on a Podman machine
- **THEN** devvm says that snapshots are not offered for containers and how to make a VM instead, and exits with a non-zero status

#### Scenario: Tests in a container (E93)
- **WHEN** the user runs `devvm test` on a container machine
- **THEN** devvm refuses the reset and names `devvm test --no-reset`, and `devvm test --no-reset` runs the project's tests in the machine

### Requirement: An agent machine in a container
devvm SHALL make an agent machine as a Podman or Docker container on `create --agent --from … --backend`, mark it with a label set at create, and treat it as it treats an agent machine VM. The README and Werkstatt's docs SHALL say that a container shares the host's kernel and that Docker's daemon runs as root. Source: [D 136: 362]; design, decision 11.

#### Scenario: An agent machine with Podman (E95)
- **WHEN** the user runs `devvm -n a-x create --agent --from REMOTE --backend podman`
- **THEN** the container shares no folder of the host, `devvm ssh -A` into it is refused, and `devvm status` names it an agent machine

#### Scenario: Werkstatt makes a container agent machine (E96)
- **WHEN** the principal runs `werkstatt create --from REMOTE --backend podman NAME`
- **THEN** the machine is a Podman container, the enrolment completes in it, and `werkstatt-done` runs there as in a VM
