## ADDED Requirements

### Requirement: devvm runs on every supported Debian, Ubuntu and Rocky host
devvm SHALL work on the hosts of the supported set of design decision 1 (on 2026-12-12: Debian 13, Ubuntu 22.04, 24.04 and 26.04, Rocky 9 and 10), with the distribution's QEMU, libvirt, virt-install and virtiofsd. Where a host's QEMU refuses the live snapshot of a VM with a shared folder (Ubuntu 24.04), devvm SHALL take the snapshot while the VM is off, say so in one line, and start the VM again; `reset` to such a snapshot SHALL wait for SSH as `start` does; the README's prerequisites SHALL say so. Source: round 136, item 361; lean 70; design, decision 1; the hallway test of 2026-12-12 (bugs 1 and 3) and the lean of its record.

#### Scenario: A VM with the shared checkout on an Ubuntu 24.04 host
- **WHEN** a user on an Ubuntu 24.04 host runs `devvm create` with the default shared checkout, later `devvm reset -y`
- **THEN** create ends with status 0 and the snapshot "clean", having said in one line that it took it while the VM was off; reset ends when SSH answers, without a clock error

#### Scenario: libvirt installed but not running (E80)
- **WHEN** a user on a Rocky 9 host has installed the dnf packages and not started libvirt's sockets, and runs `devvm setup`, `devvm ls -a` or a command on a VM
- **THEN** devvm says that libvirt is installed but not running and prints `sudo systemctl start virtqemud.socket virtnetworkd.socket virtstoraged.socket`; `ls -a` exits with a status other than 0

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
