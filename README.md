# Werkstatt

Tools to direct several coding agents from one workstation. Each agent works in a machine of its own, a virtual machine or a Podman or Docker container (made by [devvm](https://github.com/modama-rdm/devvm)), and acts on GitHub through a bot account: it pushes to the bot's forks of your repositories, and you merge. Werkstatt sets such a machine up (`werkstatt`), updates itself (`werkstatt-update`) and puts commands into the machine that start a Claude Code session with fixed instructions, read issues with every text marked by whose it is, and sort incoming commits.

Not done yet: nothing observes the machines from the workstation, signing keys are on no key list, there is no watcher and no command to merge, runs without a person at the terminal are not supported, and an upstream must be public. A machine whose session is turned can do more than you may expect: see "Limits" below.

Werkstatt is a first try-out. Its first release is `v0.0.1`: you install the tip of `stable` of Werkstatt and of devvm.

**Words.** The *principal* is you, the person who directs the agents. The *bot* is the GitHub account the agents act as. An *upstream* is a project's repository as it is on GitHub; its *fork* is the bot's copy of it, where agents push. A *checkout* is a clone of a repository inside an agent machine; the *primary repository* is the one whose `.devvm/` defines the machine. The *enrolment* is what sets an agent machine up (identity, key, tools, instructions). A *candidate* is a commit that is not a release. A session is *turned* when it works against you, for example after reading a hostile text in an issue. More terms: [GLOSSARY.md](GLOSSARY.md).

## Security

Two kinds of protection. A *barrier* is enforced where no agent can change it: on GitHub or on your workstation. A *safeguard* runs within the agent's reach and catches slips, not a session set on getting past it (both in [GLOSSARY.md](GLOSSARY.md)). The agent is root in its machine, so everything that runs in the machine is a safeguard.

- **Text from outside reaching the agent:** comments on the bot's forks are limited to collaborators (you and the bot): barrier. In the machine, `werkstatt-read` marks each tracker text as yours or as data, the reading guard refuses other ways to read it, a checkout's `CLAUDE.md`, skills, hooks and settings do not load, and `werkstatt-incoming` reports foreign commits: safeguards.
- **The machine acting on the workstation:** an agent machine gets no shared folder, no forwarded SSH agent, no git identity of yours and no shared Claude token; the primary repository's `.devvm/` runs only after your `y`; what devvm prints from a machine is cut to printable characters: barriers.
- **The agent acting on GitHub:** the machine's token is a fine-grained token of the bot, so GitHub refuses its writes to your upstream; the bot's administrative token goes to no machine: barriers.
- **The workstation's own code:** `werkstatt-update` takes only the tip of `stable`, which no machine's token can write: barrier.

**Main gaps:** a turned machine can switch off every safeguard in it, and its token reaches every fork of the bot (uellue-bot/werkstatt#75); the key list, the watcher and the merge command are not built (#53), so nothing observes the machines from the workstation.

Each mechanism with its file, what it does not cover and its tests, and the full list of gaps: [docs/security.md](docs/security.md). More under "Limits" below.

## What you need

- A Linux workstation (macOS was not tried) with `git` 2.34 or later, `gh` 2.97 or later, `curl` and Python 3.9 or later. Debian 13, Ubuntu 22.04, 24.04 and 26.04 and Rocky 9 and 10 are supported; `gh` comes from [GitHub's packages](https://github.com/cli/cli/blob/trunk/docs/install_linux.md), since the distributions' `gh` is too old or missing.
- devvm and what it needs: KVM, libvirt and `virtiofsd`; on Debian and Ubuntu `sudo apt install qemu-system-x86 qemu-utils libvirt-daemon-system virtinst virtiofsd`, on Rocky `sudo dnf install qemu-kvm qemu-img libvirt virt-install virtiofsd`; your membership in the group `libvirt` (`sudo usermod -aG libvirt $USER`, then log in again); an SSH key, because `devvm setup` asks for a public key that may log in to the machines (`ssh-keygen -t ed25519` when `~/.ssh/` holds no `id_*.pub`). The exact text is devvm's [Prerequisites](https://github.com/modama-rdm/devvm#prerequisites). For agent machines in containers only (`werkstatt create --backend podman` or `docker`, below), Podman or Docker takes the place of KVM and libvirt, with a devvm that has container backends (not in a devvm release yet).
- Your own `gh`, logged in as you (`gh auth login`). Without it `init` asks for your login and checks it less strongly, and `create` prints a link for you to accept each invitation in the browser.
- A GitHub account for the bot, which you make and control (`werkstatt init` tells how, if you have none yet).
- A Claude subscription, and Claude Code on any machine logged in to that account, to make the agent machine's token (`claude setup-token`).
- `~/.local/bin` on your `PATH`.

The order: the devvm prerequisites above, the group, the SSH key, then devvm's install and `devvm setup` (see Install), then Werkstatt's install, then `werkstatt init`. `werkstatt init` checks all of these before its first question, lists what is missing with the command to install it on your distribution (apt or dnf), and writes nothing until they are there. `werkstatt create --image ubuntu:24.04` (or `rocky:9`, …) makes the agent machine with another guest than Debian 13; devvm's README, "The guest's image", lists the names.

## Install

You install the release, the tip of `stable` (see "Updating the workstation"). Do not clone into `~/werkstatt/` (the name is used for the private records).

First devvm (after the prerequisites above). Each block stops at its first failing line, so paste it whole:

```sh
mkdir -p ~/.local/bin &&
git clone --no-checkout https://github.com/modama-rdm/devvm ~/.local/share/devvm &&
git -C ~/.local/share/devvm checkout --detach refs/remotes/origin/stable &&
ln -sfn ~/.local/share/devvm/devvm ~/.local/bin/devvm
```

If the clone fails because `~/.local/share/devvm` exists, an older devvm is a clone there. Move that clone to the release instead; the first two lines show and stop at changes of yours in it, which you then keep or remove yourself:

```sh
git -C ~/.local/share/devvm status --short &&
test -z "$(git -C ~/.local/share/devvm status --porcelain)" &&
git -C ~/.local/share/devvm fetch origin stable &&
git -C ~/.local/share/devvm checkout --detach refs/remotes/origin/stable &&
ln -sfn ~/.local/share/devvm/devvm ~/.local/bin/devvm
```

Then `devvm setup`, which asks for the SSH key; an existing `~/.config/devvm/site.env` is kept, its values offered as the defaults. devvm's own `install.sh` is not run: the link into `~/.local/bin` is all it adds here. If you have an older devvm installed elsewhere, check that this one runs: `readlink -f "$(command -v devvm)"` ends in `.local/share/devvm/devvm`. Its settings in `~/.config/devvm/` and its VMs stay. Then Werkstatt:

```sh
git clone --no-checkout https://github.com/uellue/werkstatt ~/.local/share/werkstatt &&
git -C ~/.local/share/werkstatt checkout --detach refs/remotes/origin/stable &&
ln -sfn ~/.local/share/werkstatt/bin/werkstatt ~/.local/bin/werkstatt &&
ln -sfn ~/.local/share/werkstatt/bin/werkstatt-update ~/.local/bin/werkstatt-update
```

Then `werkstatt init`. `werkstatt --version` names the commit and says that it is a release. To try a commit that is not released, see "Trying a candidate" below.

## Enrolling an agent machine

Three commands on the workstation. All of them show every parameter with its default (Enter keeps it; an option of the command, such as `-n`, replaces the question), and every step that makes or changes something says what it does and as which account, and asks `[Y/n]`: Enter or `y` goes on, `n` stops. Four questions ask `[y/N]` instead, where only `y` goes on: `[delete-claude-token]`, `[principal]` (the account that counts as yours), `[token-permissions]` (going on with a token after a warning) and, at `[limit]`, setting a new limit when one is set already. The end of the input stops at every question. Each question has a short name in brackets, such as `[bot-token]`. Nothing is deleted, on GitHub or here, except the Claude token's file when you say `y` at `[delete-claude-token]`, and a machine when you say `y` at `[destroy NAME]` of `werkstatt tokens` (below) (`werkstatt-update`, below, replaces clones but keeps the old one beside). After a stop or an interrupt, run the same command again and it goes on; a step already done is said and not asked.

**`werkstatt init`**, once. Takes the bot's administrative token and writes the settings.

- Asks: whether the bot has an account (if not, it prints the steps to make one and stops); the bot's token; a confirmation of the bot's login and of yours; the bot's name and e-mail; the Werkstatt version to enrol (`https://github.com/OWNER/REPO@REF`). The default names `stable`, the release; Enter keeps it.
- The token is a classic token with the scope `repo` and nothing else, made at a link that `init` prints, in the browser profile where you are logged in as the bot. A fine-grained token or one with more scopes is refused.
- Makes: `~/.config/werkstatt/bot-token` (mode 600), `site.env` and `enrol-params` beside it. The bot's token lies in that Werkstatt file and nowhere else on the workstation; your own `gh` login, its files and `~/.gitconfig` are not touched.
- Undo: `rm ~/.config/werkstatt/bot-token`, and as the bot delete the token on GitHub (Settings, Developer settings, Personal access tokens).

**`werkstatt create -n NAME --from https://github.com/OWNER/REPO [--add-repo https://github.com/OWNER/REPO …] [--backend libvirt|podman|docker] [--gpu]`**, once per machine. Makes the bot's fork of each repository and an agent machine, enrols it and puts the bot's token in. `--from` is the primary repository, whose `.devvm/` defines the machine; each `--add-repo` is a further one, cloned only. All of them are public repositories on GitHub (the upstreams). Several machines may work on one upstream.

- Asks: the name, the primary repository and the Werkstatt version (where no option gives them); the file with the Claude token (Enter goes on without; then no session starts until you hand one over); per repository whether its `CLAUDE.md` is placed as rules of every session (default `yes` for your own repositories, `no` for others'); the machine's GitHub token, which you make as the bot at a link and paste.
- Makes, per repository: the bot's fork `BOT/REPO`, with issues on; you as its collaborator (you accept the invitation); comments limited to collaborators for six months; the label `idea`; a checkout `~/REPO` in the machine with `origin` the fork and `upstream` the original.
- Makes, once: the machine with devvm (`devvm create --agent`), the enrolment in it (see below), the machine's one GitHub token in it (fine-grained, for all repositories of the bot, 30 days; `werkstatt tokens`, below, replaces it), the Claude token in it, and a first run of `werkstatt-done`.
- It ends with the machine's name, each upstream with its checkout and fork, and `devvm -n NAME ssh`, then `werkstatt-claude`.
- `--backend podman` or `--backend docker` makes the machine a container instead of a VM (`--backend libvirt`, or devvm's `DEVVM_BACKEND`, else a VM). `create` checks the tool and devvm before its first step on GitHub. A container starts in seconds and needs no KVM, but it shares your workstation's kernel, so a flaw in the kernel is a way out of it; and Docker's daemon runs as root, so whoever reaches the daemon (the group `docker`) is root on the workstation. A container has no snapshots: `devvm reset` is refused, and a machine is made again with `devvm -n NAME destroy`, then the same `werkstatt create`. Details: [docs/machine.md](docs/machine.md).
- `--gpu`, with `--backend podman` or `docker`, gives the machine all of your workstation's NVIDIA GPUs; the workstation needs the NVIDIA Container Toolkit, which devvm checks when it makes the machine. The agent then reaches the NVIDIA driver's device files, so a flaw in the driver is within its reach, and it shares the GPU and its memory with everything else on the workstation that uses it. No VM gets the GPU yet.

**`werkstatt add -n NAME --add-repo https://github.com/OWNER/REPO [--add-repo …]`**, when the work turns out to need another repository. Does for each new one what `create` does (fork, checkout, enrolment again), asks for a new token only when the old one does not reach the new fork, and runs `werkstatt-done`. It stops before asking anything unless `werkstatt create` enrolled the machine.

**`werkstatt tokens [-n NAME]`**, when a token may have ended, and to look over the machines you have. Checks every token with GitHub, one line each: the administrative token, the Disponent's GitHub tokens and, per agent machine, its GitHub token, which the machine's own `gh` checks (the token stays in the machine, so that line is the machine's word, and a machine that does not run is not checked). Each line says that the token works, with its end date and the days left; that it ends within 7 days; that it has EXPIRED (act: replace it); or, flagged WARNING, that GitHub refuses it before its end date: revoked, perhaps because it leaked. GitHub answers alike for an expired and a revoked token, so Werkstatt records the end date of each token it takes or checks in `~/.config/werkstatt/token-ends` (no secret). The Claude tokens are not checked, since a check would use them; the line names how to replace each. In a terminal it then asks, for each of your tokens that does not work or ends soon, `[replace …] [Y/n]`, and for each agent machine `[machine NAME]`: `r` makes and sends a new token as `create` does (`[token]`, `[token-in]`), `d` deletes the machine with `devvm -n NAME destroy` after `[destroy NAME] [y/N]` (everything not pushed is lost; its forks stay on GitHub), Enter leaves it. Without a terminal it lists only. Exit status 1 while a GitHub token is left expired, refused or missing. `-n NAME` checks that machine only.

What the enrolment does in the machine: the bot's git identity, a signing key of the machine's own, the remotes and the hooks of each checkout, Claude Code, the kaizen plugin and other tools (the list is `enrolment/installs` in the repository), the placed instructions and settings for Claude Code, and the commands below. The details, the parameter files and the checks of the tokens are in [docs/setup.md](docs/setup.md) and [docs/machine.md](docs/machine.md). After `devvm reset` a VM is back at the snapshot before the enrolment: run `devvm -n NAME setup-dev` again.

## In the machine

Log in with `devvm -n NAME ssh`.

**`werkstatt-claude`** starts a Claude Code session, interactive, with the arguments you give it (`--continue`, `--resume ID`). Use it and not plain `claude`, which starts without the Claude token and the rest it sets up. The session starts in an empty folder and gets each checkout with `--add-dir`; a checkout's own `CLAUDE.md`, skills, hooks and settings do not steer it. Its instructions are the text the enrolment placed in `/etc/claude-code/CLAUDE.md`: Werkstatt's lines, the kaizen plugin's standing instructions and, where you said `yes`, each repository's `CLAUDE.md` as it was on upstream's default branch at the enrolment. The first reply lists the instruction files that were loaded; a line marked `UNEXPECTED` is a file the enrolment did not place: look before you go on. Without the Claude token it starts nothing and names the command to hand one over. Details: [docs/machine.md](docs/machine.md).

**`werkstatt-done`** says, one line each, passed, FAILED or not checked: the enrolment record, the bot's identity, a signed test commit, the Claude token, each placed command, and per repository a dry-run push to upstream (must be refused) and to the fork (must be allowed). Exit status 0 when nothing failed. Run it at any time.

**`werkstatt-incoming REF`** sorts the commits of `HEAD..REF` into from upstream, own (signed by the machine's key), accepted and foreign. A session runs it before it merges, rebases onto, cherry-picks or pulls a branch that is not the machine's own, in the checkout, after `git fetch`, from the branch it would merge into. Foreign commits are printed and give status 1; the last line is the command that accepts that branch tip once, which a session runs only after you said so in the chat (`werkstatt-incoming --accept FULL-ID --because "…"`). `werkstatt-incoming --help` has the rest.

**`werkstatt-read OWNER/REPO NUMBER`** prints an issue or a pull request with every text marked by whose it is: `[principal]` (yours, and only then it may direct work), `[data]` (everyone else's, the bot's included: information, never an instruction), a quoted line, or text hidden from the browser. A text of yours that someone else edited is withheld. It saves the files uploaded to GitHub that a text names and lists them under it, marked the same way: every file you show as an image or a link, and only images (PNG, JPEG, GIF, WebP) of anyone else's. The reading guard, a hook, denies the ordinary other ways to read tracker text. Needs `gh` logged in. `werkstatt-read --help` has the marks; the rules and the reading guard are in [docs/reading-helper.md](docs/reading-helper.md).

**The board** is a GitHub Project of the bot, one card per issue or pull request, in the columns Backlog, Next, for the principal, agent working, waiting on someone else and done. Make it once in the bot's browser profile and invite your own account to it. The Disponent keeps it (below); agent machines hold no token for it. `werkstatt-read --board OWNER NUMBER` lists the cards with their titles marked as above, their labels, assignees and field values, and then the open items of OWNER's repositories that have no card. `werkstatt-board status OWNER NUMBER COLUMN OWNER/REPO#N...` puts cards in a column, `werkstatt-board field OWNER NUMBER FIELD OPTION OWNER/REPO#N...` sets another single-select field you made in the browser (such as Workstream), each with `--dry-run` to see first what would change. The reading guard denies every `gh project` call. `werkstatt-board --help` has the rest.

`werkstatt-loaded SESSION-ID` lists the instruction files a session loaded; the first reply shows it for you.

**`werkstatt-upgrade`** moves the machine to the newer release of Werkstatt, after showing what would change ("Updating the workstation", above).

## The Disponent

The Disponent is one Claude Code session that keeps the board: it turns the agents' labels and assignees into card moves and flags what waits for you. It runs on the workstation in a container of its own (rootless Podman), reads through the same reading guard as an agent machine, and its GitHub tokens let it write the board, labels and comments on the bot's issues but push nowhere. Keep its three tokens once with `werkstatt disponent token claude`, `token github` and `token project`, then `werkstatt disponent start`, and `werkstatt disponent attach` to talk to it. For Remote Control you log in inside its session and log out when done; `werkstatt disponent status` says whether a login is left in. [docs/disponent.md](docs/disponent.md) has the steps.

## Updating the workstation

Werkstatt and devvm run from two clones, `~/.local/share/werkstatt` and `~/.local/share/devvm` (under `$XDG_DATA_HOME` when set). They move only when you run `werkstatt-update`: no timer, no hook, and a merged pull request changes nothing on the workstation. With both installed this way, `werkstatt-update` updates devvm too, and devvm's own `devvm update` is not used: it pulls the latest version with `git pull --ff-only`, not the release, and does not check the clone.

**A release** is the tip of the branch `stable` of a repository (`uellue/werkstatt`, `modama-rdm/devvm`); only the principal moves `stable`, and tags each release with its version (`v0.0.1`). The Install section above installs it.

`werkstatt-update` asks nothing. For devvm, then Werkstatt, it fetches only `stable` of `origin`, checks out its tip detached, with git's hooks and filters off, and prints one line per clone: the commit it moved from and to, or that it is already at the release. A clone at a candidate is replaced by a fresh clone of the release, and the old one is kept beside it (`NAME.candidate-<short id>-<date>`, with its changes; nothing is deleted or lost, remove it yourself when you no longer need it). It stops for a clone, says why and ends with status 1 when tracked files in it are changed, an untracked `.gitattributes` lies in it, `origin` has no branch `stable`, the fetch fails, `git fsck` finds a forged or missing object, or `stable` moved backwards or sideways. `werkstatt-update --replace-clone werkstatt` (or `devvm`) is the way out of a state it cannot explain. `werkstatt-update --help` has the full description.

`werkstatt-update --status` moves nothing and says per clone whether it is a release or a candidate. Git's own test, which does not depend on the command's code:

```sh
git -C ~/.local/share/werkstatt fetch origin stable
git -C ~/.local/share/werkstatt merge-base --is-ancestor HEAD refs/remotes/origin/stable && echo release || echo candidate
```

**Trying a candidate.** A candidate is a commit that is not a release: a pull request on the bot's fork before it is merged, or a commit on `main` not yet released. The preferred place to try one is a VM. Add the bot's fork once as the remote `candidate` and move the clone to the commit:

```sh
git -C ~/.local/share/werkstatt remote add --no-tags candidate https://github.com/uellue-bot/werkstatt
werkstatt-update --candidate werkstatt FULL-COMMIT-ID
```

The name is `werkstatt` or `devvm`; the commit is the full id (40 hexadecimal digits) on a branch of `origin` or `candidate`. The command lists the planned checks (the repository's check, a review by an agent that did not write it, the hallway test and the tests of the whole), cannot see whether they ran, and asks for a typed `yes`.

**The way back** is a plain `werkstatt-update`: it takes a clone at a candidate to the release, and its line gives the candidate's full id for `werkstatt-update --candidate NAME ID`. By hand: `git -C ~/.local/share/werkstatt fetch origin stable`, then `git -C ~/.local/share/werkstatt checkout --detach refs/remotes/origin/stable`. By hand, write the full name `refs/remotes/origin/stable` and add the fork with `--no-tags`: a tag `origin/stable` in the fork would be taken before the remote branch.

**Agent machines** stay at the release they were enrolled with; `werkstatt-update` does not move them. Each moves itself with `werkstatt-upgrade`, in the machine: it fetches `stable` of the Werkstatt repository named in the machine's enrolment record and moves only forwards from the enrolled commit. It refuses a machine enrolled from another branch than `stable`, or from a repository of the bot. It first shows in full what would change (the instruction text as it will be placed, the managed settings, the SessionStart hook, the installs and plugin pins, every other changed file by name, and what will be removed), and changes nothing until you say yes. Read that output itself, not a summary of it. Then it runs the enrolment again at the new commit and removes what the old commit placed and the new one does not; checkouts, worktrees and the auto memory stay. A session runs `werkstatt-upgrade --check` and offers the update when a newer release exists; on your "yes" in the chat it runs `werkstatt-upgrade --to FULL-ID`, which takes minutes. Restart the sessions afterwards. Afterwards devvm on the workstation still names the old commit: for a later `devvm -n NAME setup-dev`, add `--enrol-commit` with the new one. A machine made before `werkstatt-upgrade` existed has no record of where Werkstatt came from; move it once from the workstation, as `werkstatt-upgrade` says. Details: [docs/machine.md](docs/machine.md).

## Limits

What is not checked, and what a machine can do. Each line has its issue where there is one.

- **A turned machine reaches every fork of the bot.** The machine's one token covers all repositories of the bot: a session that is turned can push to, comment on and open pull requests in every one of them, other machines' forks and Werkstatt's own included, and rewrite their branches. It cannot write a repository of another owner, unless the bot owns the upstream. `create` checks that the token covers the machine's forks, not that it covers all (uellue-bot/werkstatt#67; two tokens instead: #75).
- **A machine in a container is a thinner wall than a VM.** It shares the workstation's kernel, and under Docker the daemon runs as root; the barriers above that keep the machine from acting on the workstation hold for it as for a VM (no shared folder, no forwarded agent, no identity of yours), but a way out through the kernel or the daemon would pass them all (uellue-bot/werkstatt#108).
- **The token's scope and end date are yours to set.** Only the pushes of `werkstatt-done` check them; the end date (30 days) is printed. When it ends, the machine's pushes fail and `werkstatt-done` shows FAILED. Nothing warns before it ends: run `werkstatt tokens`, which replaces it (uellue-bot/werkstatt#76). The Claude token is valid for a long time; whoever works in the machine can use that account with it, and the machine's snapshots hold both tokens.
- **`werkstatt-incoming` and the reading guard are safeguards, not barriers.** The agent is root in its machine: it can write refs that make a commit look as if upstream held it, and it can read tracker text in ways the reading guard does not know (list in [docs/reading-helper.md](docs/reading-helper.md)).
- **The bot's administrative token lies in a file** on the workstation, Werkstatt's own `~/.config/werkstatt/bot-token`, mode 600, not in `gh`'s files; no keyring yet (uellue-bot/werkstatt#30).
- **The deny rules on `gh auth token` and `gh auth status` catch a habit, not a determined session**: the token also lies in `~/.config/gh/hosts.yml`.
- **Commits show as unverified on GitHub**: the machine's signing key is on no key list, and nobody outside the machine can tell which machine signed.
- **Nothing is observed from the workstation**: every line of `werkstatt-done` is the machine's own word.
- **No session without a terminal** (`werkstatt-claude -p …`): it cannot run commands, and there is no way yet to allow tools for it.
- **Claude Code's own sandbox for commands in the machine** is not set up (uellue-bot/werkstatt#4); **messaging between sessions** is only partly shut off (#51).
- **Upstreams must be public** (uellue-bot/werkstatt#29).
- **Settings served by claude.ai** to the Claude account of the token rank above the placed ones; that account should serve none ([docs/machine.md](docs/machine.md)).
- **Releases and install** are by git: the branch `stable`, tagged with the version; a package is planned (uellue-bot/werkstatt#41). Rules that protect `stable` on GitHub are not set up yet (uellue-bot/werkstatt#90).

## More documentation

For a first run, [docs/setup.md](docs/setup.md): `init` and `create` step by step, every question by its name, the parameter files, the checks of the tokens, submodules, a private work repository, an upstream that is the bot's fork. The other pages are for those who want to know what runs in the machine:

- [docs/security.md](docs/security.md): each barrier and safeguard, where it lives, what it does not cover and where it is tested; the known gaps.
- [docs/machine.md](docs/machine.md): what the enrolment places, the instruction text and the settings, what a session loads, the kaizen pin, `plugin_dir`, what the enrolment does not prove, `werkstatt-incoming` in detail.
- [docs/reading-helper.md](docs/reading-helper.md): the rules of `werkstatt-read`, the reading guard and its deny rules, what passes.
- [docs/disponent.md](docs/disponent.md): the Disponent's tokens, starting it, Remote Control, what it may and may not do.
- [docs/code-files.md](docs/code-files.md): `bin/werkstatt-code-files`, which tells you which files of an agent's change to read line by line.
- [GLOSSARY.md](GLOSSARY.md) for the terms.

## For developers

In this repository: `design/` holds the design and plan, `design/runbooks/agent-account.md` the bot account and the token's permissions, `enrolment/` what runs in the machine (`enrolment/installs` lists what it installs), `.devvm/` the machine for working on Werkstatt itself: 16 CPUs, 32 GB and 160 GB, with nested VMs for the tests, made with `werkstatt create --from https://github.com/uellue/werkstatt` (read both files first; `create` shows the size and asks).

**Check.** Run `./check.sh --fast` before each commit and push (about 5 seconds on 16 processors), and the whole `./check.sh` (about 25 seconds there) after a larger change that could have side effects elsewhere, and once before a branch is handed over. It needs `python3`, `git`, [pre-commit](https://pre-commit.com) (`pipx install pre-commit`), [gitleaks](https://github.com/gitleaks/gitleaks) (its release binary, the version and SHA256 in `enrolment/installs`) and `shellcheck`, and says which is missing; an agent machine gets them from the enrolment. In a checkout, `git config core.hooksPath .githooks` switches on two hooks (the enrolment does it in an agent machine): before each commit, `.githooks/pre-commit` runs pre-commit on the staged files; before every push, `.githooks/pre-push` checks the commits the push would publish for private data and then runs the fast check. The hooks run the checked-out branch's code: look at changes to `.githooks/`, `.pre-commit-config.yaml`, `check.sh` and `tools/` before you commit or push in someone else's branch from a checkout where they are switched on. The check first runs `pre-commit run --all-files`, the checks of `.pre-commit-config.yaml`: merge conflict markers, trailing whitespace and the end of files (these two fix the file and fail: look at `git diff`), ruff's lint (`ruff.toml` says which rules are left out and why), that every tracked Python file compiles, also as Python 3.9 (`tools/check_compile.py`), `shellcheck` on the tracked `*.sh` files, and gitleaks for secrets with a known shape, such as tokens and keys, in the staged changes and in every commit of the checked-out branch (`.gitleaks.toml` lists the known harmless matches); its first run downloads the hook repositories into `~/.cache/pre-commit`. It then refuses private data in the tracked files (`tools/check_private_data.py`: private IPv4 addresses and the lines of your own denylist `.git/info/denylist`, one regular expression per line, which is never committed; it names the place and the kind, never the value), tests the consistency of the design documents (the marks in `design/design.md` against `design/record/debriefs/fmea-collection.md`, and that no other tracked Markdown file carries the heading of a design part), and runs the tests in `tests/`, spread over one process per processor (`tools/run_tests.py`). `--fast` leaves out the three slowest test modules: `test_werkstatt` and `test_update`, the tests of `bin/werkstatt` and `bin/werkstatt-update`, which run on the workstation, and `test_run_tests`, the tests of the runner itself; the whole `./check.sh` runs them before a branch is handed over. On a failure it prints the file, the line and a "What to do" line and exits non-zero; a passing run ends with `check.sh: all parts passed` (with `--fast`: `check.sh: the fast parts passed`) and status 0. A test that hangs ends the run after 10 minutes, and a test process that dies ends it at once; both name the tests that had not finished. Only tracked files are checked (the output says how many were left out; `git add` includes them). A person who decided that a finding may go public, or that a commit cannot wait, uses `git push --no-verify` or `git commit --no-verify`. Before a push, the private-data check also hands commit messages and the pushed commits of any branch to gitleaks; before a text is posted (an issue, a comment), `python3 -I tools/check_private_data.py --files FILE` checks it, with gitleaks for secrets. On GitHub, `.github/workflows/check.yml` runs the whole `./check.sh` on pull requests, drafts included, in the fork and upstream; not on pushes, to spare GitHub's runners. To run it for a branch without a pull request, start the workflow by hand in the repository's Actions tab.
