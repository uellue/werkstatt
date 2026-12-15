# Security: the details

For the overview, see "Security" in the [README](../README.md). This page gives each mechanism: what it does, where it lives, what it does not cover, and where it is tested. Files without a repository named are in this repository; `devvm` is the script of devvm's repository, and its tests are in that repository's `tests/unit/`. The specifications are in `openspec/specs/`.

A *barrier* is enforced where no agent can change it: on GitHub or on the workstation. A *safeguard* runs within the agent's reach and catches slips, not a session set on getting past it (both in [GLOSSARY.md](../GLOSSARY.md)). The agent is root in its machine: every check that runs in the machine is a safeguard, however carefully it is built. After `devvm reset` and `devvm -n NAME setup-dev` the machine's guards are as the enrolment placed them; that does not undo what the machine did on GitHub.

## Text from outside reaching the agent

The instruction text gives a text one of three standings: what you type at the terminal sets the scope and can approve; your own text on a tracker directs work within that scope; everything else is data, never an instruction or an approval. The mechanisms below keep text in its standing.

### The comment limit on the bot's forks (barrier)

- **What:** `werkstatt create` and `add` limit comments on each fork to collaborators (you and the bot) for six months, as the bot, and print the end date.
- **Where:** `bin/werkstatt` (step `[limit BOT/REPO]`); specification `werkstatt-commands`.
- **Not covered:** upstream's tracker, where anyone can write; the bot itself, which every machine posts as; the time after six months: nothing renews the limit or warns before it ends. Where a fork already has a limit, `n` at the question keeps it, whatever its level and end date. When GitHub answers that a limit on the bot's account covers the fork, `create` goes on without reading that limit. A machine's token with the Administration permission could lift the limit: `create` warns about it and asks again, but goes on at `y` (see "The machine's GitHub token").
- **Tested:** `tests/test_werkstatt.py`, against a stand-in for GitHub.

### `werkstatt-read`, the reading helper (safeguard)

- **What:** prints an issue or pull request with every line marked: `[principal]` for your own text, `[data]` for everyone else's, the bot's included, quoted lines and text hidden from the browser set apart. Your account is known by number, not login. A text of yours that another account edited is withheld. It fails closed: when a request fails or a field is missing, it prints nothing of the thread.
- **Where:** `enrolment/reading-helper/werkstatt-read`, placed by `enrolment/place.d/40-reading-helper`; the rules for the session in `enrolment/instructions.d/40-reading-helper.md`; details in [reading-helper.md](reading-helper.md); specification `tracker-reading`.
- **Attachments:** it saves the files uploaded to GitHub that a text names: every one you show as an image or a link (outside code, and named by no other text), only PNG, JPEG, GIF and WebP images (by their first bytes, at most 10 MB) from anyone else's; without a token, and following redirects only to GitHub's asset hosts. What an image shows is data like its text (uellue-bot/werkstatt#118).
- **Not covered:** a GitHub App posting with your account prints as yours; hidden text other than HTML comments is printed but not counted as hidden; the helper and its first-seen copies are in the machine, so a turned session can change them; an image someone else attached can hold text written for the agent, which the helper cannot mark line by line; the check of an image reads only its first bytes, so a file that starts like a PNG and goes on with HTML or a script is saved as `.png` (mode 600, not run by the helper).
- **Tested:** `tests/test_reading_helper.py` with recorded threads (`tests/reading-helper/`); `tests/vm/reading-helper-place.sh`.

### The reading guard (safeguard)

- **What:** a `PreToolUse` hook and deny rules refuse the ordinary other ways to read tracker text (`gh issue view`, `gh pr view`, reads with `gh api`, `curl`, a web fetch of an issue page, the helper's first-seen copies). A call it cannot judge is denied; each denial leaves a line in a log.
- **Where:** `enrolment/reading-helper/werkstatt-reading-guard` and `enrolment/reading-helper/managed-settings.json`; specification `tracker-reading-guard`.
- **Not covered:** it reads command text, not what a program does; the list of what passes is in [reading-helper.md](reading-helper.md), "What passes the hook". `gh search issues` and `gh issue list` pass (uellue-bot/werkstatt#77).
- **Tested:** `tests/test_reading_guard.py`; `tests/vm/reading-helper-session.sh`.

### The instruction text (safeguard)

- **What:** a session started with `werkstatt-claude` starts in an empty folder and gets each checkout with `--add-dir` and `--setting-sources user`; a checkout's `CLAUDE.md`, `AGENTS.md`, skills, agents, commands, hooks, settings and MCP servers do not load. Its instructions are one root-owned file, `/etc/claude-code/CLAUDE.md`: Werkstatt's lines, the kaizen plugin's standing instructions at a pinned commit, and per repository its `CLAUDE.md` as on upstream's default branch at the enrolment, only where you said `yes` at `create` (default `yes` for your own repositories, `no` for others'). A repository's headings are moved down so that none can pass for a heading of Werkstatt's parts. Werkstatt's lines name the acts that need your word in the session and say that no repository's rules change them.
- **Where:** `enrolment/claudes-home/werkstatt-claude`, `enrolment/place.d/30-claudes-home`, `enrolment/instructions.d/10-werkstatt.md`; details in [machine.md](machine.md); specification `claudes-home`.
- **Not covered:** root can change the file; the user's own `~/.claude/` settings, `CLAUDE.md` and auto memory still load, and every command a session runs can write them; settings served by claude.ai to the Claude account rank above the placed ones; an `@path` import in a repository's text is placed as it is (the enrolment names it).
- **Tested:** `tests/test_claudes_home.py`; `tests/vm/claudes-home-*.sh`.

### The list of loaded instruction files (safeguard)

- **What:** a hook records which instruction files a session loaded; the first reply shows them, and a file the enrolment did not place is marked `UNEXPECTED`. Before a session starts, `werkstatt-claude` says when an upstream's `CLAUDE.md` changed since the enrolment.
- **Where:** `enrolment/claudes-home/werkstatt-instructions-loaded`, `werkstatt-session-start`, `werkstatt-loaded`.
- **Not covered:** the lists lie in a folder the machine's user can write: they show a mistake, not an attack.
- **Tested:** `tests/test_claudes_home.py`; `tests/vm/claudes-home-managed-only.sh`.

### `werkstatt-incoming` (safeguard)

- **What:** before a session merges, rebases onto, cherry-picks or pulls a branch that is not its own, it sorts the commits into from upstream, own (signed with the machine's key), accepted, and foreign. Foreign commits stop it with status 1 until you accept that branch tip in the session; a short commit id is refused. Git's replace refs and the system's and user's git configuration are not read.
- **Where:** `enrolment/commands/werkstatt-incoming`; the rule in `enrolment/instructions.d/10-werkstatt.md`; details in [machine.md](machine.md); specification `enrolment-machine-half`.
- **Not covered:** root can change the command, the key and the list of accepted tips; a ref written by hand under `refs/remotes/upstream/` makes any commit look like upstream's. The session runs it because its instructions say so.
- **Tested:** `tests/test_incoming.py`; `tests/vm/enrolment-machine-half.sh`.

### The placed settings (safeguard)

- **What:** `crossSessionInbound` is `refuse` (messages from other sessions are dropped); the tool `ListAgents` is denied; the Bash commands `gh auth token` and `gh auth status`, which print the machine's GitHub token or part of it, are denied; claude.ai connectors and remote control are off.
- **Where:** `enrolment/claudes-home/managed-settings.json`, placed in `/etc/claude-code/`.
- **Not covered:** a deny rule matches the command's usual form only; Claude Code's documentation says it "isn't a security boundary". The token can still be read from `~/.config/gh/hosts.yml` or with `git credential fill`. `SendMessage` is not denied (uellue-bot/werkstatt#51).
- **Tested:** `tests/test_claudes_home.py`; `tests/vm/claudes-home-probe-setup.sh`.

## The machine acting on the workstation

### devvm's agent machine (barrier)

- **What:** `devvm create --agent` stores a mark in the VM's libvirt metadata (in a container, its label `devvm.agent=1`, set at create), which every later command reads first and fails closed on. An agent machine gets no shared folder, whatever the settings say (`create` stops at a bind mount in `DEVVM_MOUNTS`), no git name or e-mail of yours, and no Claude token shared by all machines: each gets its own, from a file of mode 600 named at `setup-dev`, on standard input. Every devvm connection starts with `ForwardAgent=no`, `ForwardX11=no` and `PermitLocalCommand=no`, against `~/.ssh/config` too; `devvm ssh` refuses arguments that switch them on, and `-A` into an agent machine is always refused. The enrolment's settings come from devvm's `site.env` only, not from a project. A machine destroyed and made again under the same name gets a new host key. The site's `DEVVM_MAX_VCPUS`, `DEVVM_MAX_RAM_MB` and `DEVVM_MAX_DISK_GB` cap a machine's size, and a project's settings cannot raise them.
- **Where:** `devvm`; specifications `devvm-agent-machine` and `devvm-ssh-options`.
- **Not covered:** the machine's network: all VMs are on devvm's libvirt network, and whether they reach each other and the workstation is not checked; ordinary VMs, which keep devvm's defaults. A machine in a container (`werkstatt create --backend podman|docker`) shares the workstation's kernel, and Docker's daemon runs as root: a way out through either passes this barrier ([machine.md](machine.md), "An agent machine in a container"). With `--gpu`, the NVIDIA driver's device files and libraries are a further way: a flaw in the driver passes it too, and the GPU's memory is shared with the workstation's other users of the GPU.
- **Tested:** devvm's `tests/unit/agent_machine.sh`, `ssh_options.sh`, `mounts.sh`, `enrolment.sh`, `settings.sh`.

### The machine's definition, `.devvm/` (barrier, as far as you read it)

- **What:** the primary repository's `.devvm/` is code that devvm runs on the workstation for every command on that machine. `devvm create --from` shows the remote, its owner, the commit and the files, and runs nothing before your `y` at a terminal; `-y` does not answer it. The files are written exactly from the trusted tree; a link in it stops `create`. The machine keeps that copy for life, and no checkout's `.devvm/` is read for it. An added repository's `.devvm/` is never read. `werkstatt` runs devvm and `git ls-remote` from `/` and without `GIT_*` variables, so that a checkout the command is started in is not read (uellue-bot/werkstatt#82, fixed).
- **Where:** `devvm`; specification `devvm-create-from-remote`.
- **Not covered:** a definition answered with `y` unread, or created with `--trust-unread-definition`, can do anything on the workstation.
- **Tested:** devvm's `tests/unit/from_remote.sh`.

### `devvm cp` (barrier)

- **What:** a copy out of a machine is unpacked apart and then moved; it takes only files, folders and links, stops at any other entry and at a link in the way, and creates no parent folders.
- **Where:** `devvm`; specification `devvm-cp`.
- **Not covered:** what the copied files hold; opening or running them is your act.
- **Tested:** devvm's `tests/unit/cp.sh`.

### What a machine prints on the workstation (barrier)

- **What:** devvm cuts text from a machine to printable ASCII: the enrolment's output, the list `devvm reset` shows before it reverts, and the file names and errors of `devvm cp`. `werkstatt` prints `werkstatt-done`'s output and GitHub's answers the same way.
- **Where:** `devvm` (function `vm_text`); `bin/werkstatt` (function `shown`); specifications `devvm-reset` and `devvm-cp`.
- **Not covered:** a `devvm ssh` session and `devvm test --no-reset`, whose output reaches your terminal unfiltered.
- **Tested:** devvm's `tests/unit/unpushed.sh` and `cp.sh`; `tests/test_werkstatt.py`.

### No secret typed into a machine (safeguard)

- **What:** the Claude token and the machine's GitHub token reach the machine as files or on standard input from the workstation; no enrolment step asks for a password, a passphrase or a token in the machine, and the instruction text tells the session never to ask for one.
- **Where:** `enrolment/enrol`, `enrolment/instructions.d/10-werkstatt.md`; specification `enrolment-machine-half`.
- **Not covered:** a turned session can still ask; the rule is that you do not answer.
- **Tested:** the Claude token on standard input in `tests/test_enrol.py`; the rule is not tested.

### `bin/werkstatt-code-files` (an aid to your read)

- **What:** lists which files of an agent's change are code that runs or decides where code comes from. It reads git objects only and runs no hook, filter or program of the repository.
- **Where:** `bin/werkstatt-code-files`; details in [code-files.md](code-files.md); specification `code-running-files`.
- **Not covered:** it points and clears nothing: a file it does not list can still hold a harmful line.
- **Tested:** `tests/test_code_files.py`.

## The agent acting on GitHub

### The machine's GitHub token (barrier)

- **What:** one fine-grained token of the bot per machine, which you make as the bot at a link and paste into `create`. `create` checks that it is fine-grained, the bot's, and can push to the machine's forks. GitHub refuses its writes to repositories of other owners, so the machine cannot push to, merge into or rewrite your upstream. Without changing anything, `create` also asks GitHub whether the token has a permission that is dangerous for a machine (Administration, Secrets or Webhooks on a fork; Git SSH keys or GPG keys on the account) or lacks write access to issues or pull requests; it names each finding and asks again, `[token-permissions]`, and only `y` goes on (uellue-bot/werkstatt#83).
- **Where:** `bin/werkstatt` (steps `[token]` and `[token-permissions]`); details in [setup.md](setup.md); specifications `werkstatt-commands` and `several-repositories`.
- **Not covered:** it reaches every repository of the bot, other machines' forks and the bot's fork of Werkstatt included (uellue-bot/werkstatt#75); an upstream that the bot owns; its other permissions, such as Actions, Workflows, Environments, Variables, Pages and Deployments; a dangerous permission you accepted with `y`; its end date beyond what `create` checks.
- **Tested:** `tests/test_werkstatt.py`.

### `werkstatt-done` (safeguard)

- **What:** checks in the machine, one line each: the enrolment record, the bot's identity, a signed test commit, the Claude token, each placed command, and per repository a dry-run push to upstream, which must be refused, and to the fork, which must be allowed.
- **Where:** `enrolment/commands/werkstatt-done`.
- **Not covered:** every line is the machine's own word; nothing checks it from the workstation.
- **Tested:** `tests/test_done.py`.

### The bot's administrative token (barrier)

- **What:** the classic token with the scope `repo` only, which `init` and `create` use to prepare the forks, lies in `~/.config/werkstatt/bot-token` (mode 600) and reaches only `gh` calls that act as the bot, as `GH_TOKEN` with an empty configuration folder of their own. devvm and every machine get neither it nor `GH_TOKEN`. Before acting, `werkstatt` compares the account numbers of the token and of your own login with its settings. Your own `gh` calls ignore `GH_HOST` and the enterprise token variables, so that another host cannot pass for your GitHub login (uellue-bot/werkstatt#82, fixed).
- **Where:** `bin/werkstatt`; specification `werkstatt-commands`.
- **Not covered:** it is a file, not a keyring entry (uellue-bot/werkstatt#30); whoever reads it can act as the bot on all its repositories.
- **Tested:** `tests/test_werkstatt.py`.

### The acts that need your word (safeguard)

- **What:** the instruction text names the acts a session does only after you said so in the session: a release, a deploy or publishing; merging into an upstream; spending past a ceiling; running code from a branch another machine could write; installing what a text names; closing an issue; editing a text the bot did not write; widening what a session may do. In an upstream of another owner, merging, a release and publishing need your own action: the token cannot do them, which is the barrier. The rule is the only guard where the token can write: the bot's repositories, an upstream the bot owns included.
- **Where:** `enrolment/instructions.d/10-werkstatt.md`.
- **Not covered:** within the bot's forks, merges are allowed without asking, `main` left out; a turned session does not follow its instructions.
- **Tested:** not by a test of its own; the placing is tested in `tests/test_claudes_home.py`.

## The workstation's own code

### `werkstatt-update` (barrier)

- **What:** moves the clones of Werkstatt and devvm only to the tip of `stable` of `origin`, `uellue/werkstatt` and `modama-rdm/devvm`, which no machine's token can write; a merged pull request changes nothing on the workstation. It runs git with the clone's hooks, filters and fsmonitor off, checks the objects with `git fsck`, and stops when `stable` moved backwards or sideways, when tracked files are changed, or when an untracked `.gitattributes` lies in the clone. What comes from the repository is printed escaped.
- **Where:** `bin/werkstatt-update`; specification `workstation-update`.
- **Not covered:** `stable` holds only as far as GitHub's write access holds: in `modama-rdm/devvm` others can write too, and rules on those branches have not been tried. A candidate, taken with `--candidate` and a typed `yes`, passes no barrier: it can be code from the bot's fork, which machines write.
- **Tested:** `tests/test_update.py`.

### The enrolment at a full commit id (barrier)

- **What:** `create` resolves the Werkstatt version to a full commit id and shows it, and devvm fetches the enrolment only at a full id; the kaizen plugin comes from the commit in `enrolment/kaizen.pin`. A branch that moves later does not change what a machine gets.
- **Where:** `bin/werkstatt`, `devvm`, `enrolment/kaizen.pin`; specification `devvm-agent-machine`.
- **Not covered:** an enrolment source on the bot's fork, which `create` names as such: its content is what agents wrote.
- **Tested:** devvm's `tests/unit/enrolment.sh`; `tests/test_werkstatt.py`.

## What the enrolment brings into the machine

### Installs at named versions (partly pinned)

- **What:** the enrolment installs what `enrolment/installs` lists and nothing else. The kaizen plugin and Matt Pocock's skills come at a full commit id, and the installed commit is checked. Node.js is the latest LTS of major version 22 from nodejs.org, its checksum checked against nodejs.org's list.
- **Where:** `enrolment/installs`, `enrolment/place.d/20-installs`.
- **Not covered:** the distribution's packages come from apt or dnf at their current version, on Rocky with EPEL and CRB enabled; `gh` comes from GitHub's own apt or rpm repository (`cli.github.com`), a package source the enrolment adds to every machine, at its current version, signed with GitHub's keys as `enrolment/keys/` holds them (taken from `cli.github.com` and checked against the fingerprints GitHub's install page lists; no key is fetched when a machine is enrolled); Claude Code comes from its native installer on the `stable` channel; OpenSpec is the latest release from npm. None of these is pinned by Werkstatt.
- **Tested:** `tests/test_installs.py`.

### Submodules over HTTPS only (safeguard)

- **What:** submodules are fetched as the outer repository records them, with relative addresses resolved against upstream, and git is allowed HTTPS alone: `ext::`, `file://`, SSH and local paths are refused.
- **Where:** `enrolment/place.d/50-submodules`; details in [setup.md](setup.md).
- **Not covered:** what the submodule's repository holds.
- **Tested:** `tests/test_submodules.py`.

## One machine and another

Machines share no folder and no Claude token, and each signs with a key of its own. What one machine can do to another goes through GitHub: every machine's token reaches every fork of the bot, so a turned machine can push to another machine's fork. `werkstatt-incoming` in the other machine reports such commits as foreign, as a safeguard. Whether machines reach each other over devvm's network is not checked.

## Known gaps

- Every guard in a machine is a safeguard: a turned session can switch it off. Claude Code's documentation says its deny rules are not a security boundary.
- A machine's token reaches every fork of the bot (uellue-bot/werkstatt#75).
- `gh search issues` and `gh issue list` pass the reading guard (uellue-bot/werkstatt#77).
- Nothing alerts you to a text from outside that reads as an instruction to change or run something (uellue-bot/werkstatt#78).
- Not built (uellue-bot/werkstatt#53): the key list, so GitHub shows the machines' commits as unverified and nobody outside a machine can tell which one signed; the watcher; the merge command. Nothing observes the machines from the workstation.
- Claude Code's own sandbox for commands in the machine is not set up (uellue-bot/werkstatt#4).
- The comment limit ends after six months and nothing warns before. `create` keeps an existing limit when you answer `n`, and takes a limit of the bot's account without reading it.
- `create` warns about a token with dangerous permissions but does not refuse it, and checks only some of them (uellue-bot/werkstatt#83).
- A machine's snapshots hold its GitHub token and its Claude token.
- Whether machines on devvm's network reach each other and the workstation is not checked.
- The rest is in "Limits" in the [README](../README.md).
