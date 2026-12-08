# Werkstatt

Tools to direct several coding agents from one workstation. Each agent works in a virtual machine of its own (made by [devvm](https://github.com/modama-rdm/devvm)) and acts on GitHub through a bot account: it pushes to the bot's forks of your repositories, and you merge. Werkstatt sets such a machine up (`werkstatt`), updates itself (`werkstatt-update`) and puts commands into the machine that start a Claude Code session with fixed instructions, read issues with every text marked by whose it is, and sort incoming commits.

Not done yet: nothing observes the machines from the workstation, signing keys are on no key list, there is no watcher and no command to merge, runs without a person at the terminal are not supported, and an upstream must be public. A machine whose session is turned can do more than you may expect: see "Limits" below.

Werkstatt is a first try-out. It is not released: there is no `stable` yet, and you install a candidate, a commit that is not a release.

**Words.** The *principal* is you, the person who directs the agents. The *bot* is the GitHub account the agents act as. An *upstream* is a project's repository as it is on GitHub; its *fork* is the bot's copy of it, where agents push. A *checkout* is a clone of a repository inside an agent machine; the *primary repository* is the one whose `.devvm/` defines the machine. The *enrolment* is what sets an agent machine up (identity, key, tools, instructions). A *candidate* is a commit that is not a release. A session is *turned* when it works against you, for example after reading a hostile text in an issue. More terms: [GLOSSARY.md](GLOSSARY.md).

## Security

Two kinds of protection. A *barrier* is enforced where no agent can change it: on GitHub or on your workstation. A *safeguard* runs within the agent's reach and catches slips, not a session set on getting past it (both in [GLOSSARY.md](GLOSSARY.md)). The agent is root in its machine, so everything that runs in the machine is a safeguard.

**Text from outside reaching the agent**
- Comments on the bot's forks are limited to collaborators (you and the bot) for six months, set by `create`: barrier, with the gaps below. Upstream's tracker is not limited.
- `werkstatt-read`, the command a session reads issues and pull requests with, marks each tracker text as yours (known by account number) or as data, never an instruction; a text of yours that someone else edited is withheld: safeguard.
- The reading guard, a hook with deny rules, refuses the ordinary other ways to read tracker text: safeguard.
- A session's instructions are the file the enrolment placed in `/etc/claude-code/`; a checkout's `CLAUDE.md`, skills, hooks and settings do not load; a repository's `CLAUDE.md` is placed only where you said `yes`, as on upstream's default branch: safeguard.
- The first reply lists the loaded instruction files and marks any other as `UNEXPECTED`: safeguard.
- `werkstatt-incoming`, which a session runs before it merges another branch, reports commits that are neither upstream's nor the machine's own: safeguard.
- The placed settings drop messages from other sessions and deny `gh auth token` and `gh auth status`: safeguard.

**The machine acting on the workstation**
- An agent machine gets no shared folder, no forwarded SSH agent, no X11 or local commands on devvm's connections, no git identity of yours and no shared Claude token; `devvm ssh -A` into it is refused, and your devvm settings cap its size: barrier.
- The primary repository's `.devvm/` runs on the workstation: `create` shows it and runs it only after your `y`, and the machine keeps that copy for life; `werkstatt` runs devvm from `/`, so a checkout you start it in is not read: barrier, as far as you read it.
- `devvm cp`, which copies files between the workstation and a machine, takes out of a machine only files, folders and links, and stops at a link in the way: barrier.
- What devvm and `werkstatt` print from a machine (the enrolment, `werkstatt-done`, `devvm reset`, `devvm cp`) is cut to printable characters: barrier. A `devvm ssh` session and `devvm test --no-reset` are not filtered.
- `bin/werkstatt-code-files` lists which files of an agent's change run code, without running anything of it: an aid to your read, it clears nothing.

**The agent acting on GitHub**
- The machine's token is a fine-grained token of the bot: GitHub refuses its writes to repositories of other owners, so it cannot push or merge into your upstream: barrier. `werkstatt-done` checks it with a dry-run push: safeguard.
- The bot's administrative token stays on the workstation and goes to no machine: barrier.
- In your upstreams, merging, a release and publishing need your own action: the token cannot do them (the barrier above). In the bot's repositories, where the token can write, a session merges into `main`, makes a release, publishes or closes an issue only after your word in the session: safeguard.

**The workstation's own code and one machine against another**
- `werkstatt-update` takes only the tip of `stable` of `uellue/werkstatt` and `modama-rdm/devvm`, which no machine's token can write; it runs `git fsck`, runs no hook or filter of the clone, and refuses a move backwards or sideways: barrier. A candidate passes no barrier.
- Each machine has its own signing key and Claude token, and shares no folder.

**Known gaps**
- A turned machine can switch off every safeguard in it; Claude Code says its deny rules are not a security boundary.
- Its token reaches every fork of the bot, other machines' forks included (uellue-bot/werkstatt#75).
- `gh search issues` and `gh issue list` pass the reading guard (#77); nothing alerts you to an outsider's text that reads as an instruction (#78).
- The comment limit: `create` keeps an existing one when you answer `n`, takes one of the bot's account unread, and does not check that the machine's token cannot lift it.
- Not built: the key list (commits show as unverified), the watcher and the merge command (#53); nothing observes the machines from the workstation.
- Whether machines on devvm's network reach each other is not checked; a machine's snapshots hold both its tokens.

More under "Limits" below; each mechanism with its file, what it does not cover and its tests: [docs/security.md](docs/security.md).

## What you need

- A Linux workstation (macOS was not tried) with `git`, `gh`, `curl` and Python 3.
- devvm and what it needs: KVM, libvirt and `virtiofsd`; on Debian `sudo apt install qemu-system-x86 qemu-utils libvirt-daemon-system virtinst virtiofsd`; your membership in the group `libvirt` (`sudo usermod -aG libvirt $USER`, then log in again); an SSH key, because `devvm setup` asks for a public key that may log in to the machines (`ssh-keygen -t ed25519` when `~/.ssh/` holds no `id_*.pub`). The exact text is devvm's [Prerequisites](https://github.com/modama-rdm/devvm#prerequisites).
- Your own `gh`, logged in as you (`gh auth login`). Without it `init` asks for your login and checks it less strongly, and `create` prints a link for you to accept each invitation in the browser.
- A GitHub account for the bot, which you make and control (`werkstatt init` tells how, if you have none yet).
- A Claude subscription, and Claude Code on any machine logged in to that account, to make the agent machine's token (`claude setup-token`).
- `~/.local/bin` on your `PATH`.

The order: the devvm prerequisites above, the group, the SSH key, then devvm's install and `devvm setup` (see Install), then Werkstatt's install, then `werkstatt init`. `werkstatt init` checks all of these before its first question, lists what is missing with the command to install it on Debian, and writes nothing until they are there.

## Install

While there is no release, install the candidate: the full commit ids of Werkstatt and devvm (40 hexadecimal digits) are on the page that hands the candidate out; for the first try-out that is [design/runbooks/try-this.md](https://github.com/uellue-bot/werkstatt/blob/try-this-draft/design/runbooks/try-this.md) on the branch `try-this-draft`. `uellue-bot` in the commands is this project's bot, the owner of the candidates; replace it only if you use other forks. Do not clone into `~/werkstatt/` (the name is used for the private records). Where devvm is already a clone under `~/.local/share/devvm`, do the devvm lines only if you want that commit.

First devvm (after the prerequisites above), then `devvm setup`, which asks for the SSH key:

```sh
mkdir -p ~/.local/bin
git clone --no-checkout https://github.com/modama-rdm/devvm ~/.local/share/devvm
git -C ~/.local/share/devvm remote add --no-tags candidate https://github.com/uellue-bot/devvm
git -C ~/.local/share/devvm fetch candidate
git -C ~/.local/share/devvm checkout --detach DEVVM-COMMIT
ln -sfn ~/.local/share/devvm/devvm ~/.local/bin/devvm
devvm setup
```

devvm's own `install.sh` is not run: the link into `~/.local/bin` is all it adds here, and the last `ln` makes it. Then Werkstatt:

```sh
git clone --no-checkout https://github.com/uellue/werkstatt ~/.local/share/werkstatt
git -C ~/.local/share/werkstatt remote add --no-tags candidate https://github.com/uellue-bot/werkstatt
git -C ~/.local/share/werkstatt fetch candidate
git -C ~/.local/share/werkstatt checkout --detach WERKSTATT-COMMIT
ln -sfn ~/.local/share/werkstatt/bin/werkstatt ~/.local/bin/werkstatt
ln -sfn ~/.local/share/werkstatt/bin/werkstatt-update ~/.local/bin/werkstatt-update
```

Then `werkstatt init`. `werkstatt --version` names the commit and says that it is a candidate. The planned checks of a candidate are in "Trying a candidate" below; by hand, you take them on trust.

## Enrolling an agent machine

Three commands on the workstation. All of them show every parameter with its default (Enter keeps it; an option of the command, such as `-n`, replaces the question), and every step that makes or changes something says what it does and as which account, and asks `[y/N]`: only `y` goes on. Each question has a short name in brackets, such as `[bot-token]`. Nothing is deleted, on GitHub or here, except the Claude token's file when you say `y` at `[delete-claude-token]` (`werkstatt-update`, below, replaces clones but keeps the old one beside). After a stop or an interrupt, run the same command again and it goes on; a step already done is said and not asked.

**`werkstatt init`**, once. Takes the bot's administrative token and writes the settings.

- Asks: whether the bot has an account (if not, it prints the steps to make one and stops); the bot's token; a confirmation of the bot's login and of yours; the bot's name and e-mail; the Werkstatt version to enrol (`https://github.com/OWNER/REPO@REF`). The default names `stable`; until the first release `init` refuses it and asks again, so type `https://github.com/uellue-bot/werkstatt@WERKSTATT-COMMIT` with the full id of the candidate.
- The token is a classic token with the scope `repo` and nothing else, made at a link that `init` prints, in the browser profile where you are logged in as the bot. A fine-grained token or one with more scopes is refused.
- Makes: `~/.config/werkstatt/bot-token` (mode 600), `site.env` and `enrol-params` beside it. The bot's token lies in that Werkstatt file and nowhere else on the workstation; your own `gh` login, its files and `~/.gitconfig` are not touched.
- Undo: `rm ~/.config/werkstatt/bot-token`, and as the bot delete the token on GitHub (Settings, Developer settings, Personal access tokens).

**`werkstatt create -n NAME --from https://github.com/OWNER/REPO [--add-repo https://github.com/OWNER/REPO …]`**, once per machine. Makes the bot's fork of each repository and an agent machine, enrols it and puts the bot's token in. `--from` is the primary repository, whose `.devvm/` defines the machine; each `--add-repo` is a further one, cloned only. All of them are public repositories on GitHub (the upstreams). Several machines may work on one upstream.

- Asks: the name, the primary repository and the Werkstatt version (where no option gives them); the file with the Claude token (Enter goes on without; then no session starts until you hand one over); per repository whether its `CLAUDE.md` is placed as rules of every session (default `yes` for your own repositories, `no` for others'); the machine's GitHub token, which you make as the bot at a link and paste.
- Makes, per repository: the bot's fork `BOT/REPO`, with issues on; you as its collaborator (you accept the invitation); comments limited to collaborators for six months; the label `idea`; a checkout `~/REPO` in the machine with `origin` the fork and `upstream` the original.
- Makes, once: the machine with devvm (`devvm create --agent`), the enrolment in it (see below), the machine's one GitHub token in it (fine-grained, for all repositories of the bot, 30 days; no command renews it yet, see "Limits"), the Claude token in it, and a first run of `werkstatt-done`.
- It ends with the machine's name, each upstream with its checkout and fork, and `devvm -n NAME ssh`, then `werkstatt-claude`.

**`werkstatt add -n NAME --add-repo https://github.com/OWNER/REPO [--add-repo …]`**, when the work turns out to need another repository. Does for each new one what `create` does (fork, checkout, enrolment again), asks for a new token only when the old one does not reach the new fork, and runs `werkstatt-done`. It stops before asking anything unless `werkstatt create` enrolled the machine.

What the enrolment does in the machine: the bot's git identity, a signing key of the machine's own, the remotes, Claude Code, the kaizen plugin and other tools (the list is `enrolment/installs` in the repository), the placed instructions and settings for Claude Code, and the commands below. The details, the parameter files and the checks of the tokens are in [docs/setup.md](docs/setup.md) and [docs/machine.md](docs/machine.md). After `devvm reset` the machine is back at the snapshot before the enrolment: run `devvm -n NAME setup-dev` again.

## In the machine

Log in with `devvm -n NAME ssh`.

**`werkstatt-claude`** starts a Claude Code session, interactive, with the arguments you give it (`--continue`, `--resume ID`). Use it and not plain `claude`, which starts without the Claude token and the rest it sets up. The session starts in an empty folder and gets each checkout with `--add-dir`; a checkout's own `CLAUDE.md`, skills, hooks and settings do not steer it. Its instructions are the text the enrolment placed in `/etc/claude-code/CLAUDE.md`: Werkstatt's lines, the kaizen plugin's standing instructions and, where you said `yes`, each repository's `CLAUDE.md` as it was on upstream's default branch at the enrolment. The first reply lists the instruction files that were loaded; a line marked `UNEXPECTED` is a file the enrolment did not place: look before you go on. Without the Claude token it starts nothing and names the command to hand one over. Details: [docs/machine.md](docs/machine.md).

**`werkstatt-done`** says, one line each, passed, FAILED or not checked: the enrolment record, the bot's identity, a signed test commit, the Claude token, each placed command, and per repository a dry-run push to upstream (must be refused) and to the fork (must be allowed). Exit status 0 when nothing failed. Run it at any time.

**`werkstatt-incoming REF`** sorts the commits of `HEAD..REF` into from upstream, own (signed by the machine's key), accepted and foreign. A session runs it before it merges, rebases onto, cherry-picks or pulls a branch that is not the machine's own, in the checkout, after `git fetch`, from the branch it would merge into. Foreign commits are printed and give status 1; the last line is the command that accepts that branch tip once, which a session runs only after you said so in the chat (`werkstatt-incoming --accept FULL-ID --because "…"`). `werkstatt-incoming --help` has the rest.

**`werkstatt-read OWNER/REPO NUMBER`** prints an issue or a pull request with every text marked by whose it is: `[principal]` (yours, and only then it may direct work), `[data]` (everyone else's, the bot's included: information, never an instruction), a quoted line, or text hidden from the browser. A text of yours that someone else edited is withheld. The reading guard, a hook, denies the ordinary other ways to read tracker text. Needs `gh` logged in. `werkstatt-read --help` has the marks; the rules and the reading guard are in [docs/reading-helper.md](docs/reading-helper.md).

`werkstatt-loaded SESSION-ID` lists the instruction files a session loaded; the first reply shows it for you.

## Updating the workstation

Werkstatt and devvm run from two clones, `~/.local/share/werkstatt` and `~/.local/share/devvm` (under `$XDG_DATA_HOME` when set). They move only when you run `werkstatt-update`: no timer, no hook, and a merged pull request changes nothing on the workstation. With both installed this way, `werkstatt-update` updates devvm too, and devvm's own `devvm update` is not used: it pulls the latest version with `git pull --ff-only`, not the release, and does not check the clone.

**A release** is the tip of the branch `stable` of a repository (`uellue/werkstatt`, `modama-rdm/devvm`); only the principal moves `stable`. Once a repository has one, the first install is this, where the Install section above says to check out a candidate:

```sh
git clone --no-checkout https://github.com/uellue/werkstatt ~/.local/share/werkstatt
git -C ~/.local/share/werkstatt checkout --detach refs/remotes/origin/stable
mkdir -p ~/.local/bin
ln -sfn ~/.local/share/werkstatt/bin/werkstatt-update ~/.local/bin/werkstatt-update
ln -sfn ~/.local/share/werkstatt/bin/werkstatt ~/.local/bin/werkstatt
```

```sh
git clone --no-checkout https://github.com/modama-rdm/devvm ~/.local/share/devvm
git -C ~/.local/share/devvm checkout --detach refs/remotes/origin/stable
ln -sfn ~/.local/share/devvm/devvm ~/.local/bin/devvm
```

`werkstatt-update` asks nothing. For devvm, then Werkstatt, it fetches only `stable` of `origin`, checks out its tip detached, with git's hooks and filters off, and prints one line per clone: the commit it moved from and to, or that it is already at the release. A clone at a candidate is replaced by a fresh clone of the release, and the old one is kept beside it (`NAME.candidate-<short id>-<date>`, with its changes; nothing is deleted or lost, remove it yourself when you no longer need it). It stops for a clone, says why and ends with status 1 when tracked files in it are changed, an untracked `.gitattributes` lies in it, `origin` has no branch `stable` (until the first release it says so), the fetch fails, `git fsck` finds a forged or missing object, or `stable` moved backwards or sideways. `werkstatt-update --replace-clone werkstatt` (or `devvm`) is the way out of a state it cannot explain. `werkstatt-update --help` has the full description.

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

## Limits

What is not checked, and what a machine can do. Each line has its issue where there is one.

- **A turned machine reaches every fork of the bot.** The machine's one token covers all repositories of the bot: a session that is turned can push to, comment on and open pull requests in every one of them, other machines' forks and Werkstatt's own included, and rewrite their branches. It cannot write a repository of another owner, unless the bot owns the upstream. `create` checks that the token covers the machine's forks, not that it covers all (uellue-bot/werkstatt#67; two tokens instead: #75).
- **The token's scope and end date are yours to set.** Only the pushes of `werkstatt-done` check them; the end date (30 days) is printed. When it ends, the machine's pushes fail and `werkstatt-done` shows FAILED. No command renews the token: `werkstatt add` sends a new one only when the old one does not reach a new fork. There is no issue for it yet. By hand, untested: make a new token as the bot as `create` did (its step `[token]`) and give it to `gh auth login --with-token` in the machine, as step `[token-in]` does. The Claude token is valid for a long time; whoever works in the machine can use that account with it, and the machine's snapshots hold both tokens.
- **`werkstatt-incoming` and the reading guard are safeguards, not barriers.** The agent is root in its machine: it can write refs that make a commit look as if upstream held it, and it can read tracker text in ways the reading guard does not know (list in [docs/reading-helper.md](docs/reading-helper.md)).
- **The bot's administrative token lies in a file** on the workstation, Werkstatt's own `~/.config/werkstatt/bot-token`, mode 600, not in `gh`'s files; no keyring yet (uellue-bot/werkstatt#30).
- **The deny rules on `gh auth token` and `gh auth status` catch a habit, not a determined session**: the token also lies in `~/.config/gh/hosts.yml`.
- **Commits show as unverified on GitHub**: the machine's signing key is on no key list, and nobody outside the machine can tell which machine signed.
- **Nothing is observed from the workstation**: every line of `werkstatt-done` is the machine's own word.
- **No session without a terminal** (`werkstatt-claude -p …`): it cannot run commands, and there is no way yet to allow tools for it.
- **Claude Code's own sandbox for commands in the machine** is not set up (uellue-bot/werkstatt#4); **messaging between sessions** is only partly shut off (#51).
- **Upstreams must be public** (uellue-bot/werkstatt#29).
- **Settings served by claude.ai** to the Claude account of the token rank above the placed ones; that account should serve none ([docs/machine.md](docs/machine.md)).
- **Releases and install** are as today, by git; version numbers and a package are planned (uellue-bot/werkstatt#41).

## More documentation

For a first run, [docs/setup.md](docs/setup.md): `init` and `create` step by step, every question by its name, the parameter files, the checks of the tokens, submodules, a private work repository, an upstream that is the bot's fork. The other pages are for those who want to know what runs in the machine:

- [docs/security.md](docs/security.md): each barrier and safeguard, where it lives, what it does not cover and where it is tested; the known gaps.
- [docs/machine.md](docs/machine.md): what the enrolment places, the instruction text and the settings, what a session loads, the kaizen pin, `plugin_dir`, what the enrolment does not prove, `werkstatt-incoming` in detail.
- [docs/reading-helper.md](docs/reading-helper.md): the rules of `werkstatt-read`, the reading guard and its deny rules, what passes.
- [docs/code-files.md](docs/code-files.md): `bin/werkstatt-code-files`, which tells you which files of an agent's change to read line by line.
- [GLOSSARY.md](GLOSSARY.md) for the terms.

## For developers

In this repository: `design/` holds the design and plan, `design/runbooks/agent-account.md` the bot account and the token's permissions, `enrolment/` what runs in the machine (`enrolment/installs` lists what it installs).

**Check.** Run `./check.sh` before calling any change ready. It checks the consistency of the design documents (the marks in `design/design.md` against `design/record/debriefs/fmea-collection.md`, and that no other tracked Markdown file carries the heading of a design part), and it runs the tests in `tests/` and `shellcheck` on the tracked shell scripts. On a failure it prints the file, the line and a "What to do" line and exits non-zero; a passing run ends with `check.sh: all parts passed` and status 0. Only tracked files are checked (the output says how many were left out; `git add` includes them). It needs `python3` and `shellcheck`; no hook or CI runs it for you.
