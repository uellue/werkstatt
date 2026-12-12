# Runbook: the GPU in a Podman and a Docker machine (Monday, on the principal's host)

Not reviewed by a person. Written in the agent machine `werkstatt-dev` for uellue-bot/werkstatt#108 (change `openspec/changes/containers/`, decision 12; example E97).

**What you do:** run the steps below on your host, in order, and paste each step's output into a comment on uellue-bot/werkstatt#108. Steps marked **host change** change your host's configuration; skip them if you would rather not (question Q3 of the change), and say so. Part A needs nothing from devvm; part B needs devvm's branch `containers` with the code of phase 2, and is skipped if that code is not ready.

Your host as you described it: NVIDIA GeForce RTX 3090, driver 550.163.01, CUDA 12.4, no display; nvidia-container-toolkit with its CDI tools [D 136: 363].

## Part A: the GPU in plain containers (about 15 minutes)

**A1. What is installed** (reads only):

```
nvidia-smi -L
nvidia-ctk --version
podman --version; docker --version
nvidia-ctk cdi list
docker info --format '{{json .Runtimes}}'
ls -l /etc/cdi /var/run/cdi
```

What to look for: `nvidia-ctk cdi list` naming `nvidia.com/gpu=all`, and `nvidia` among Docker's runtimes. Either may be missing; A2 and A4 add them.

**A2. Podman's CDI specification** (**host change**, only when A1's `nvidia-ctk cdi list` named no `nvidia.com/gpu=all`):

```
sudo nvidia-ctk cdi generate --output=/etc/cdi/nvidia.yaml
nvidia-ctk cdi list
```

(NVIDIA's page writes to `/var/run/cdi/nvidia.yaml`, which is gone after a reboot; `/etc/cdi` keeps it. With toolkit 1.18 or later, `sudo systemctl restart nvidia-cdi-refresh.service` regenerates it instead.)

**A3. The GPU in a rootless Podman container:**

```
podman run --rm --device nvidia.com/gpu=all docker.io/library/ubuntu:24.04 nvidia-smi -L
```

Expected: one line naming the RTX 3090.

**A4. Docker's NVIDIA runtime** (**host change**, only when A1 showed no `nvidia` runtime; restarting Docker stops its running containers unless live-restore is on):

```
sudo nvidia-ctk runtime configure --runtime=docker
sudo systemctl restart docker
docker info --format '{{json .Runtimes}}'
```

**A5. The GPU in a Docker container:**

```
docker run --rm --gpus all docker.io/library/ubuntu:24.04 nvidia-smi -L
```

Expected: the same line as in A3.

**A6. The GPU with systemd as PID 1** (what devvm will do; the open question of the research, section 7). Podman:

```
mkdir -p ~/wk-b-gpu && cd ~/wk-b-gpu
printf '%s\n' 'FROM docker.io/library/debian:13' \
  'RUN apt-get update && apt-get install -y --no-install-recommends systemd systemd-sysv && rm -rf /var/lib/apt/lists/*' \
  'STOPSIGNAL SIGRTMIN+3' 'CMD ["/sbin/init"]' > Containerfile
podman build -t localhost/wk-b-gpu .
podman run -d --name wk-b-gpu --userns=keep-id --user 0:0 --passwd=false --device nvidia.com/gpu=all localhost/wk-b-gpu
sleep 5; podman exec wk-b-gpu systemctl is-system-running; podman exec wk-b-gpu nvidia-smi -L
podman rm -f wk-b-gpu
```

Docker (the variant of decision 4 of the change):

```
cd ~/wk-b-gpu && docker build -t wk-b-gpu .
docker run -d --name wk-b-gpu --cgroupns=private --tmpfs /run --tmpfs /run/lock --tmpfs /tmp \
  --cap-add=SYS_ADMIN --security-opt apparmor=unconfined --gpus all \
  --entrypoint /bin/sh wk-b-gpu -c 'mount -o remount,rw /sys/fs/cgroup && exec /sbin/init'
sleep 5; docker exec wk-b-gpu systemctl is-system-running; docker exec wk-b-gpu nvidia-smi -L
docker rm -f wk-b-gpu
```

Expected for both: `running` (or `degraded`; paste `systemctl --failed` then) and the RTX 3090.

**A7. Clean up:** `podman rmi localhost/wk-b-gpu; docker rmi wk-b-gpu; rm -r ~/wk-b-gpu`

## Part B: devvm with `--gpu` (when phase 2's code is on the branch)

**B1. devvm's branch, beside your installed devvm** (this fetches code from the bot's fork, which only you may decide to run):

```
git clone --branch containers https://github.com/uellue-bot/devvm ~/wk-b-devvm
git -C ~/wk-b-devvm log -1 --format='%h %s'
mkdir -p ~/wk-b-gpu-project && cd ~/wk-b-gpu-project && git init -q && git commit -q --allow-empty -m start
```

**B2. A Podman machine with the GPU:**

```
cd ~/wk-b-gpu-project
DEVVM_PACKAGES="git curl ca-certificates python3-venv" ~/wk-b-devvm/devvm -n wk-b-gpu-podman create --no-agent --backend podman --gpu
~/wk-b-devvm/devvm -n wk-b-gpu-podman ssh nvidia-smi -L
~/wk-b-devvm/devvm -n wk-b-gpu-podman ssh 'python3 -m venv /tmp/v && /tmp/v/bin/pip -q install "cupy-cuda12x[ctk]" && /tmp/v/bin/python -c "import cupy; a = cupy.arange(10**6); print(cupy.cuda.runtime.getDeviceCount(), int((a * a).sum()))"'
~/wk-b-devvm/devvm ls -a
```

Expected: the RTX 3090; then `1 333332833333500000`; `ls -a` lists `wk-b-gpu-podman` with backend podman beside your VMs. (`cupy-cuda12x` matches the driver's CUDA 12.4; latest 14.2.0 on PyPI, read 2026-12-12; `[ctk]` takes the CUDA libraries from PyPI.)

**B3. The same with Docker:** B2 with `wk-b-gpu-docker` and `--backend docker`.

**B4. Without the prerequisite** (only if you skipped A4): `~/wk-b-devvm/devvm -n wk-b-gpu-docker create --no-agent --backend docker --gpu` should stop before making anything and name the command of A4 (E98).

**B5. Clean up:**

```
~/wk-b-devvm/devvm -n wk-b-gpu-podman destroy -y
~/wk-b-devvm/devvm -n wk-b-gpu-docker destroy -y
rm -rf ~/wk-b-devvm ~/wk-b-gpu-project
```

## What to paste back

The output of each step you ran, and which you skipped and why. If a step fails, the step's number and its output are enough; the session works out the next step from there.
