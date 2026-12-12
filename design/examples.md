# Acceptance examples

Examples with IDs for what Werkstatt and devvm's enrolment have to do, each as "when ..., then ...". They were written in the repository of the kaizen plugin (`uellue/skills`, `design/examples.md`) while this work began there, and keep the IDs they had; the copy there is removed when that repository's branch is rebuilt. An OpenSpec scenario that covers an example cites its ID. New examples continue the numbering at E70.

Where a line names `design/requirements-workstreams.md`, that file is `requirements.md` here; "ledger" numbers are rows of the plugin's ledger in `uellue/skills`.

From the walk-through of a colleague enrolling an agent account (`walkthroughs/colleague-enroll-agent-account.md`, 2026-11-20). Priorities are the agent's lean.

History for E52 to E57: they are worded for `devvm setup-bot` and for one token per bot. Not so now: "No `devvm setup-bot` now. The enrolment is Werkstatt's, behind a hook of devvm" (the principal, answer 3 R of `openspec/stage-3-answers.md`), built as `werkstatt init`, `create` and `add`, with one token per machine for all its forks. They become scenarios of the enrolment where they fit, or wait.

- **E52** (should, the agent's lean; ledger 325, walk-through `colleague-enroll-agent-account`, step 1): when a colleague runs `devvm setup-bot` without arguments, then before changing anything it names the three variants (a bot with its own forks, a new bot account, an account on an organisation's repository), what each needs before starting and who must be at the browser, and asks which applies.
- **E53** (must, the agent's lean; same walk, step 4; run 0): when `setup-bot` asks for the token, then it reads it from stdin without echo, never as an argument, writes it only to gh's store in the VM, and says that the VM's later snapshots hold it and that revoking it on GitHub is the remedy.
- **E54** (should, the agent's lean; same walk, step 6; run 0's decision on shared folders): when `setup-bot` runs in a VM that shares the host's checkout, then it stops before asking for a token and says how to create a VM without a shared folder.
- **E55** (must, the agent's lean; same walk, step 9; run 0, step 6): when the bot works on its own fork, then `setup-bot` ends with a check that a push to the upstream repository is refused and a push to the fork succeeds, and reports each result; a refused push to the fork or an accepted push upstream fails the enrollment.
- **E56** (should, the agent's lean; same walk, step 8): when `setup-bot` runs a second time on the same VM, then the remotes, gh's default repository and the git identity are the same as after the first run, and the old token is replaced, not added.
- **E57** (should, the agent's lean; same walk, steps 3 and 5): when a step has no API (the fork's Issues and interaction limit, the bot's notifications), then `setup-bot` prints the page to open, as which account, and what to set, waits for the colleague's confirmation, and checks the result where an API can read it.

From the walk-through of a LiberTEM release (`design/walkthroughs/libertem-maintainer-release.md`, 2026-11-24, the principal interviewed; topic ledger 326). Priorities are the agent's lean.

- **E58** (should, the agent's lean; walk libertem-maintainer-release, step 3): when a release candidate is tagged, then every box of the checklist's step 2 ends with a result and its evidence (passed, failed, or flagged for a person), none left unticked, and the maintainer's look goes to the flagged ones.
- **E60** (should, the agent's lean; same walk, step 1): when a release issue is opened, then the open issues and pull requests appear sorted into proposed resolutions (addressed already; clearly not, and recent) and "for review" (old, unclear, detailed, not looked at recently), each with its reason.

From the requirements of topic ledger 326 (`design/requirements-workstreams.md`, section 2.1), proposed by an agent and confirmed by the principal on 2026-11-24.

- **E61** (should; requirements-workstreams U1, N2): when the principal opens the morning view, then every workstream on every machine appears in one list with its name, its state and what is asked of the principal.
- **E62** (should; U2, N10, N11, N16): when an idea is dropped without naming a project, then a routing proposal comes back, the principal confirms it in a word, and a one-line confirmation says where it went.
- **E63** (should; U3, N3): when a workstream needs more than a quick answer from the principal, then it waits in the queue and no notification is sent.
- **E64** (must; U5, N40): when an approved act changes, then the approval is asked for again.
- **E65** (must; U7, N44; widened by the principal): when a new issue asks to download or open a file, or contains code or text that could be instructions to agents, then a safety check is reported before anything from it runs.
- **E66** (must; U7, N46; as worded by the principal): when a CI run started by an agent fails, then the agent notifies the operator, perhaps offering actions, and does not rerun it in a loop or hammer the infrastructure.

From the topic "a board for the principal" (`requirements.md`, section 6, 2026-12-09). Priorities are the agent's lean.

- **E67** (must; section 6, cards and columns): when the principal opens the board, then every active workstream of the bot's repositories appears once, as its lead issue, in *for the principal*, *agent working* or *waiting on someone else*, and the rest stands apart in *Backlog* and *Next*.
- **E68** (must; section 6, who moves the cards): when an agent hands a workstream over to the principal, assigning them, then the same hand-over moves its card to *for the principal*. Where the **Disponent** runs, E70 takes its place.
- **E69** (must; section 6, interfaces and safety): when an agent in a machine reads the board, then every card's title comes through `werkstatt-read`, marked by its author, and a GraphQL query of its own is still refused.
- **E70** (must; section 7, who moves the cards): when an agent hands a workstream over by assigning the principal, then the **Disponent** moves its card to *for the principal* on its next look, and the agent machine wrote nothing to the board.
- **E71** (must; section 7, beyond Werkstatt): when a pull request on one of the principal's upstream repositories has passed CI and waits for a merge (a dependabot update, say), then it shows up flagged on the board, and the **Disponent** neither commented on it nor merged it.
- **E72** (must; section 7, restart and logins): when the **Disponent**'s sandbox is rebuilt, then the session starts again with its token and nothing but a token, takes up its work from the board and the trackers, and its own memory is listed for the principal to review; a full login exists only between the principal's log-in for Remote Control and their log-out.
- **E73** (must; section 6, the board tools): when the Disponent puts the cards of one workstream into the board's field "Workstream" with one call and `--dry-run` first, then the dry run lists each card with the value it would get and writes nothing, and the real call sets them all; a value the field does not offer is refused with the field's options.
- **E74** (must; section 6, the board tools): when the Disponent reads the board, then each card shows its labels, assignees, state, draft, last update and field values, the title still marked by its author, and the open items of the bot's repositories that have no card are listed apart.
- **E75** (should; section 6, the board tools): when the Disponent labels a pull request of the bot's repositories, then the label is set, with the tool its instructions name.

From the principal's Mission A of round 136, item 361 (other distributions as host and guest, 2026-12-12; change `distros`). Priorities are the agent's lean.

- **E76** (must; round 136: 361, nothing changes for today's users): when a user on a Debian 13 host runs `devvm create` without `--image` and without `DEVVM_IMAGE`, then the VM runs Debian 13 with Docker, as before the change.
- **E77** (must; round 136: 361, the guest named by a parameter): when a user runs `devvm create --image ubuntu:24.04` (or `rocky:9`), then the VM runs that release, `devvm ssh` reaches it, the user has sudo, and `docker run hello-world` works in it.
- **E78** (must; round 136: 361, a URL of the user's choice): when a user names a cloud image by `https://…qcow2#sha256=HEX&family=debian` and the downloaded file has another checksum, then create stops, the file is not used, and the message names both checksums.
- **E79** (must; round 136: 361): when a user gives a URL without `sha256=` or without `family=`, or a short name the table lacks, then create stops before any download and shows the form of SPEC, or lists the short names.
- **E80** (must; round 136: 361, every supported host): when devvm's prerequisites are missing on an Ubuntu or Rocky host, then the message names that distribution's install command (apt or dnf), and on Rocky the QEMU user `qemu`; `devvm setup` says so before its first question. When libvirt is installed but not running (Rocky after `dnf install`, whose sockets start only at the next boot), then `setup`, `ls` and every command on a VM name the `systemctl start …` command that starts it, and `ls` exits with a status other than 0 (hallway test of 2026-12-12, bugs 4 and 5).
- **E81** (should; round 136: 361): when the host's virt-install does not know the image's osinfo id (`ubuntu26.04` on a Debian 13 host), then create uses a generic id, says so in one line, and the VM works.
- **E82** (must; round 136: 361, Werkstatt): when the principal runs `werkstatt create --image ubuntu:24.04 …`, then the agent machine runs Ubuntu 24.04 and its enrolment ends with `werkstatt-done` reporting every step done.
- **E83** (must; round 136: 361, upstream dependencies): when Werkstatt runs on a host with Python 3.9 or the newest Python, and gh from GitHub's packages or from the distribution where it is recent enough, then its checks pass; when gh is older than the minimum, `init` names the minimum and where to get it.
- **E84** (must; round 136: 361, CI): when a pull request is opened on devvm or Werkstatt, then CI runs the tests in a Debian, an Ubuntu and a Rocky environment and with the oldest and newest Python of the set, and e2e makes one guest of each family.

From Mission B of round 136 (containers as devvm machines, a host GPU; `openspec/changes/containers/`, 2026-12-12). E76 to E89 are left to Mission A. Priorities are the agent's lean.

- **E90** (must; [D 136: 361]): when the user runs `devvm create --backend podman` in a checkout on a host that also has libvirt VMs, then `devvm ls -a` lists the container and the VMs in one table with their backend, and `devvm ssh`, `cp`, `push`, `fetch` and `setup-dev` work on the container as on a VM.
- **E91** (must; [D 136: 365], lean 76): when the machine's user creates a file in the shared workspace of a Podman or Docker machine, then on the host the file belongs to the host user and their group.
- **E92** (must; lean 76): when the user runs `devvm snapshot` on a container machine, then devvm says that snapshots are not offered for containers and how to make a VM instead, and exits with a non-zero status.
- **E93** (should; lean 76): when the user runs `devvm test` on a container machine, then devvm refuses the reset and names `devvm test --no-reset`, which runs the project's tests in the machine.
- **E94** (must): when a libvirt VM `p-x` exists and the user runs `devvm -n p-x create --backend docker`, then devvm refuses, naming libvirt as the place that holds `p-x`, and makes nothing.
- **E95** (must; [D 136: 362]): when the user makes an agent machine with `--backend podman`, then it shares no folder of the host, `devvm ssh -A` into it is refused, and `devvm status` names it an agent machine.
- **E96** (must; [D 136: 361, 362]): when the principal runs `werkstatt create` with `--backend podman`, then the machine is a Podman container, the enrolment completes in it, and `werkstatt-done` runs there as in a VM.
- **E97** (must; [D 136: 361, 363]): when the principal makes a Podman machine and a Docker machine with `--gpu` on the host with the RTX 3090, then `nvidia-smi -L` in each lists the card, and a CUDA computation from a pip wheel runs on it.
- **E98** (should): when the user runs `devvm create --backend docker --gpu` and Docker's daemon has no runtime `nvidia`, then devvm stops before making anything and names the command that configures the runtime.
- **E99** (must): when a host has Podman but no libvirt and the user runs `devvm ls -a`, then devvm lists the Podman machines and does not stop for libvirt's missing prerequisites.
