# Runbook: the GPU in a Podman and a Docker machine (Monday, on the principal's host)

Not reviewed by a person. Written in the agent machine `werkstatt-dev` for uellue-bot/werkstatt#108 (change `openspec/changes/containers/`, decision 12; examples E97, E98).

**What you do:** run the steps below on your host, in order, and paste each step's output into a comment on uellue-bot/werkstatt#108. Steps marked **host change** change your host's configuration; run or skip each (question Q3 of the change), and say which. Each says how to undo it. Part A needs nothing from devvm; part B runs devvm's branch `containers` from a clone of its own, beside your installed devvm, which it does not change.

Your host as you described it: NVIDIA GeForce RTX 3090, driver 550.163.01, CUDA 12.4, no display; nvidia-container-toolkit with its CDI tools [D 136: 363].

What was checked here, without a GPU (`werkstatt-dev`, 2026-12-12, nvidia-container-toolkit 1.20.2 from NVIDIA's apt repository, rootless Podman 5.4.2, Docker 26.1.5): `nvidia-ctk cdi list` prints the devices on standard output and its `level=info msg="Found N CDI devices"` line on standard error; devvm's three refusals of B4 below, word for word; and B2's create and status with a stand-in CDI specification that names `nvidia.com/gpu=all` but no device (Podman resolved it, the machine came up, status said `GPU:        all`). Not checked here: anything that needs the card.

## Part A: the GPU in plain containers (about 15 minutes)

**A1. What is installed** (reads only):

```
nvidia-smi -L
nvidia-ctk --version
podman --version; docker --version
nvidia-ctk cdi list
docker info --format '{{json .Runtimes}}'
ls -l /etc/cdi /var/run/cdi
systemctl status nvidia-cdi-refresh.service --no-pager
cat /etc/docker/daemon.json
```

What it should print: `GPU 0: NVIDIA GeForce RTX 3090 (UUID: GPU-…)`; the toolkit's version (`NVIDIA Container Toolkit CLI version 1.x.y`); the two tools' versions. `nvidia-ctk cdi list` should name `nvidia.com/gpu=all` (with toolkit 1.18 or later the service `nvidia-cdi-refresh` writes the specification itself, `/var/run/cdi/nvidia.yaml`); if it names nothing, A2 adds it. Docker's runtimes should include `"nvidia"`; if not, A4 adds it. A missing `/etc/docker/daemon.json` is fine.

**A2. Podman's CDI specification** (**host change**; only when A1's `nvidia-ctk cdi list` named no `nvidia.com/gpu=all`):

```
sudo nvidia-ctk cdi generate --output=/var/run/cdi/nvidia.yaml
nvidia-ctk cdi list
```

Should print `nvidia.com/gpu=0`, `nvidia.com/gpu=GPU-…` and `nvidia.com/gpu=all` (the `level=info` line comes on standard error). The path is NVIDIA's (their page "Support for Container Device Interface") and the one devvm's message names; `/var/run` is emptied at a reboot, so without the refresh service run this again after one, and after a driver update. Undo: `sudo rm /var/run/cdi/nvidia.yaml`.

**A3. The GPU in a rootless Podman container:**

```
podman run --rm --device nvidia.com/gpu=all docker.io/library/ubuntu:24.04 nvidia-smi -L
```

Should print the same line as `nvidia-smi -L` on the host. Undo: `podman rmi docker.io/library/ubuntu:24.04`.

**A4. Docker's NVIDIA runtime** (**host change**; only when A1 showed no `nvidia` runtime; restarting Docker stops its running containers unless live-restore is on):

```
[ ! -e /etc/docker/daemon.json ] || sudo cp -a /etc/docker/daemon.json /etc/docker/daemon.json.before-nvidia
sudo nvidia-ctk runtime configure --runtime=docker
sudo systemctl restart docker
docker info --format '{{json .Runtimes}}'
```

The last line should now include `"nvidia"`. `nvidia-ctk runtime configure` writes the runtime into `/etc/docker/daemon.json` (NVIDIA's installation guide). Undo: `sudo mv /etc/docker/daemon.json.before-nvidia /etc/docker/daemon.json` (or, where there was none before, `sudo rm /etc/docker/daemon.json`), then `sudo systemctl restart docker`.

**A5. The GPU in a Docker container:**

```
docker run --rm --gpus all docker.io/library/ubuntu:24.04 nvidia-smi -L
```

Should print the same line as in A3. Undo: `docker rmi docker.io/library/ubuntu:24.04`.

## Part B: devvm with `--gpu`

devvm's machine in a container has no systemd: `tini` is its first process and runs sshd, cloud-init provisions it once (your answer of round 137). devvm builds its image `localhost/devvm-debian-13:HASH` on the first create with each tool, which takes a minute or two.

**B1. devvm's branch, beside your installed devvm** (this runs code from the bot's fork, which only you may decide to run; it reads your `~/.config/devvm/site.env` and changes nothing in your devvm's clone):

```
git clone --branch containers https://github.com/uellue-bot/devvm ~/wk-b-devvm
git -C ~/wk-b-devvm log -1 --format='%h %s'
mkdir -p ~/wk-b-gpu-project && cd ~/wk-b-gpu-project && git init -q && git commit -q --allow-empty -m start
```

The second line should name the commit the status comment on #108 names. Undo: B5.

**B2. A Podman machine with the GPU** (needs A3 to have worked):

```
cd ~/wk-b-gpu-project
DEVVM_PACKAGES="git curl ca-certificates python3-venv" ~/wk-b-devvm/devvm -n wk-b-gpu-podman create --no-agent --backend podman --gpu
~/wk-b-devvm/devvm -n wk-b-gpu-podman status
~/wk-b-devvm/devvm -n wk-b-gpu-podman ssh nvidia-smi -L
~/wk-b-devvm/devvm -n wk-b-gpu-podman ssh 'python3 -m venv /tmp/v && /tmp/v/bin/pip -q install "cupy-cuda12x[ctk]" && /tmp/v/bin/python -c "import cupy; a = cupy.arange(10**6); print(cupy.cuda.runtime.getDeviceCount(), int((a * a).sum()))"'
~/wk-b-devvm/devvm ls -a
```

Should print: at create, `Creating wk-b-gpu-podman as a Podman container …`, `cloud-init done after N s`, `wk-b-gpu-podman is ready`; at status, `Backend:    Podman container` and `GPU:        all`; then the RTX 3090's line; then `1 333332833333500000` (the pip install downloads about a gigabyte); `ls -a` lists `wk-b-gpu-podman` with backend `podman`, state `running` and `127.0.0.1:PORT`, beside your VMs. (`cupy-cuda12x` matches the driver's CUDA 12.4; `[ctk]` takes the CUDA libraries from PyPI; the machine gets no CUDA of its own.)

**B3. The same with Docker** (needs A5 to have worked): B2 with `wk-b-gpu-docker` in place of `wk-b-gpu-podman` and `--backend docker`; status says `Docker container`.

**B4. Without the prerequisites** (reads only, nothing is made; each line ends with status 1). Run each only where its prerequisite is missing, that is, if you skipped A2 or A4:

```
cd ~/wk-b-gpu-project
~/wk-b-devvm/devvm -n wk-b-gpu-podman create --no-agent --backend podman --gpu
~/wk-b-devvm/devvm -n wk-b-gpu-docker create --no-agent --backend docker --gpu
~/wk-b-devvm/devvm -n wk-b-gpu-vm create --no-agent --gpu
```

Should print, as here without a GPU (E98):

```
create --gpu: no CDI specification names nvidia.com/gpu=all. Install the NVIDIA Container Toolkit, then, once, as root:
    nvidia-ctk cdi generate --output=/var/run/cdi/nvidia.yaml
Nothing was made.
```
```
create --gpu: Docker has no runtime nvidia. Install the NVIDIA Container Toolkit, then, once, as root:
    nvidia-ctk runtime configure --runtime=docker && systemctl restart docker
(the restart stops running containers). Nothing was made.
```
```
create --gpu is not offered for libvirt machines yet; for a GPU, make a container: devvm create --backend podman --gpu (or docker). Nothing was made.
```

The third one also holds with everything in place.

**B5. Clean up:**

```
~/wk-b-devvm/devvm -n wk-b-gpu-podman destroy -y
~/wk-b-devvm/devvm -n wk-b-gpu-docker destroy -y
podman images -q --filter label=devvm.image=1 | xargs -r podman rmi
docker images -q --filter label=devvm.image=1 | xargs -r docker rmi
rm -rf ~/wk-b-devvm ~/wk-b-gpu-project
```

The two image lines remove only the images devvm built (label `devvm.image=1`); `devvm prune` is not used here, as it also removes unused base images of your VMs. A2 and A4 stay until you undo them as they say.

## What to paste back

The output of each step you ran, and which you skipped and why. If a step fails, the step's number and its output are enough; the session works out the next step from there.
