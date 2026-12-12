## ADDED Requirements

### Requirement: create passes the machine's backend to devvm
`werkstatt create` SHALL take `--backend libvirt|podman|docker` once, show it in the summary before the first step, and pass it to `devvm create --agent --from`; without it, devvm's default holds (`DEVVM_BACKEND`, else libvirt). For `podman` or `docker` it SHALL check, before any step on GitHub, that the tool is installed and answers and that devvm makes containers, and stop with what to do when one of them is missing. Source: [D 136: 361 ("A switch specified in `create` for werkstatt and devvm"), 362]; design, decision 13.

#### Scenario: A Podman agent machine (E96)
- **WHEN** the principal runs `werkstatt create -n agent-1 --from https://github.com/OWNER/REPO --backend podman` and answers every step with `y`
- **THEN** the summary shows `Backend: podman`, step `machine` runs `devvm -n agent-1 create --agent --from https://github.com/OWNER/REPO --backend podman`, and the later steps run as for a VM

#### Scenario: An unknown backend (assumed)
- **WHEN** `--backend lxc` is given, or `--backend` twice
- **THEN** `create` exits with status 2 before any question, saying `libvirt, podman or docker`, and nothing was made

#### Scenario: Docker does not answer (assumed)
- **WHEN** `--backend docker` is given and `docker ps` fails, for example for a user outside the group `docker`
- **THEN** `create` stops before the first step on GitHub, shows Docker's words, and says that the group `docker` is as good as root on the host, with the command that adds the user

#### Scenario: A devvm without container backends (assumed)
- **WHEN** `--backend podman` is given and `devvm ls -a` shows no column BACKEND
- **THEN** `create` stops before the first step on GitHub and says that this devvm makes no containers
