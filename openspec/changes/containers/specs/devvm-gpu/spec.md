## ADDED Requirements

### Requirement: A host GPU in a container machine
`devvm create --gpu` SHALL give a Podman or Docker machine all of the host's NVIDIA GPUs (Docker `--gpus all`, Podman CDI `nvidia.com/gpu=all`), and SHALL check the host's prerequisite before it makes anything. Source: [D 136: 361, 363, 365 (lean 79)]; design, decision 12.

#### Scenario: The GPU in a Podman or Docker machine (E97)
- **WHEN** the principal runs `devvm create --backend podman --gpu` (and again with `--backend docker`) on the host with the RTX 3090 and the NVIDIA container toolkit
- **THEN** `devvm ssh nvidia-smi -L` in the machine lists the RTX 3090, and a CUDA computation from a pip wheel runs on it

#### Scenario: Docker without the NVIDIA runtime (E98)
- **WHEN** the user runs `devvm create --backend docker --gpu` and Docker's daemon has no runtime `nvidia`
- **THEN** devvm stops before it makes anything and names the command that configures the runtime

### Requirement: No GPU for libvirt machines yet
devvm SHALL refuse `create --gpu` for a libvirt machine, saying that it is not offered for VMs yet. Source: [D 136: 365 (lean 79): "for libvirt a plan"]; design, "libvirt and GPUs: the plan".

#### Scenario: A GPU asked for a VM (assumed)
- **WHEN** the user runs `devvm create --gpu` with the libvirt backend
- **THEN** devvm refuses with that reason, and nothing is made
