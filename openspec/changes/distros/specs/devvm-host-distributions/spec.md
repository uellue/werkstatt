## ADDED Requirements

### Requirement: devvm runs on every supported Debian, Ubuntu and Rocky host
devvm SHALL work on the hosts of the supported set of design decision 1 (on 2026-12-12: Debian 13, Ubuntu 22.04, 24.04 and 26.04, Rocky 9 and 10), with the distribution's QEMU, libvirt, virt-install and virtiofsd. Where a host's versions lack a feature (live snapshots of a VM with shared folders on Ubuntu 22.04 and 24.04), devvm SHALL say so where the feature is used, and the README SHALL list it. Source: round 136, item 361; lean 70; design, decision 1.

#### Scenario: A Rocky host (assumed; probe P3)
- **WHEN** a user on a Rocky 9 host with SELinux enforcing installs the dnf packages devvm names, runs `devvm setup` with the default pool and `devvm create`
- **THEN** the VM is made through `qemu:///system`, and `devvm ssh` reaches it

### Requirement: Messages name the host's install commands and QEMU user
devvm SHALL read the host's family from `/etc/os-release` (`ID`, `ID_LIKE`) and name the family's install command for missing prerequisites (apt on Debian and Ubuntu, dnf on Rocky), the user QEMU runs as (`libvirt-qemu` or `qemu`) where the pool must be reachable, and, on a host with SELinux enforcing and a pool outside `/var/lib/libvirt/images`, the commands that label it `virt_image_t`. On an unknown family it SHALL print the Debian line marked "on Debian:". Source: round 136, item 361; research, section 4; design, decision 12.

#### Scenario: Missing packages on Rocky (E80)
- **WHEN** a user on a Rocky 10 host without libvirt runs `devvm ls`
- **THEN** devvm names the missing programs and a `sudo dnf install …` line, then the group `libvirt`

#### Scenario: Missing packages on Ubuntu 22.04 (E80)
- **WHEN** a user on an Ubuntu 22.04 host without libvirt runs `devvm ls`
- **THEN** the `sudo apt install …` line names only packages that Ubuntu 22.04 has (no `virtiofsd` package there)

#### Scenario: A pool in the home folder on Rocky (assumed)
- **WHEN** a user on a Rocky host with SELinux enforcing gives `devvm setup` a pool under `/home`
- **THEN** setup names the user `qemu` for the search permission and prints the `semanage fcontext` and `restorecon` lines for `virt_image_t`
