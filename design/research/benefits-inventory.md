# What Werkstatt offers: an inventory

Research for the README's benefits argumentation, 2026-12-16, in the agent machine `werkstatt-dev`, at the request of the principal. Written by an agent (Claude Code); not reviewed by a person.

## For people

One row per thing a user notices: a command, an option, a property, a safeguard, a habit the machine keeps, a document. Grouped by area. Each row says what it does for its user in one sentence, who meets it, how far it is, and where it is stated.

**Who meets it:**

- **P**: the principal, at the workstation.
- **C**: a colleague who enrols an agent machine of their own (the same commands as the principal, met for the first time).
- **A**: an agent, a Claude Code session in an agent machine.
- **M**: a maintainer of a repository the agents work on (an upstream; also a maintainer of Werkstatt itself where a row says so).

**State:**

- **built**: on upstream's `main` at `6ae8c1e` (2026-12-16), or, for a row whose code is devvm's or the kaizen plugin's, in that project as Werkstatt installs it.
- **specified**: decided by the principal (a `[D …]` mark in `design/design.md`, an `[answered]` line in `design/requirements.md`) or a piece in `design/plan.md`, and not built.
- **proposal**: an agent's proposal, the principal's lean, or an open issue without a decision.

The counts per area and per state are at the end.

## For agents

Sources read: `README.md`, `GLOSSARY.md`, every file in `docs/`, every `openspec/specs/*/spec.md` (purpose and requirement headings), the proposals of the five changes not yet archived (`containers`, `distros`, `guard-naming`, `machine-upgrade`, `pre-commit`; all five are built on `main`, as the README and the code show), `design/requirements.md`, `design/design.md` (only lines with a `[D …]` mark count as decided), `design/plan.md` (sections 3, 6 and 7), the usage text at the head of `bin/werkstatt`, the options of `bin/werkstatt-update` and of the commands under `enrolment/`, `enrolment/installs`, `enrolment/placed` and `enrolment/instructions.d/`. Nothing was run. Where a row names an issue, it is on `uellue-bot/werkstatt` unless another tracker is named.

Left out as details nobody notices: how the code is laid out, the parameter files' format, test files, the steps of the enrolment by name.

### 1. Installing and updating the workstation

| Name | What it does for its user | Who | State | Source |
|---|---|---|---|---|
| Install by paste | Three short blocks put the release of devvm and of Werkstatt on the workstation, each stopping at its first failing line. | P, C | built | `README.md`, "Install" |
| `werkstatt --version` | Says which commit runs, its date, and whether it is a release. | P, C | built | `bin/werkstatt` usage; spec `werkstatt-commands`, "werkstatt says which version runs" |
| `werkstatt-update` | One command, asking nothing, moves Werkstatt and devvm to their releases and prints one line per clone. | P, C | built | `README.md`, "Updating the workstation"; spec `workstation-update` |
| Only the release moves the workstation | A merged pull request changes nothing on the workstation until it is released; there is no timer and no hook. | P | built | spec `workstation-update`, "A merge alone moves nothing"; `docs/security.md`, "`werkstatt-update`" |
| Update stops when something is off | A clone with changed files, a forged or missing object, or a release branch that moved backwards or sideways is not moved, and the reason is named. | P | built | spec `workstation-update`, "The plain update stops …", "A changed clone is not moved" |
| Nothing lost when leaving a candidate | A clone at a commit that is not a release is kept beside the fresh release clone, with its changes. | P | built | `README.md`, "Updating the workstation" |
| `werkstatt-update --status` | Says per clone whether it is a release or a candidate, and the README gives git's own test that does not rely on Werkstatt's code. | P | built | spec `workstation-update`, "… whether a clone is at a release or at a candidate"; `README.md` |
| Trying a candidate | `--candidate NAME ID` moves a clone to an unreleased commit only by its full id and after a typed `yes`, listing the checks it cannot see. | P | built | spec `workstation-update`, "A candidate is taken only by the named way", "The command says that it is told …" |
| The way back | A plain `werkstatt-update` takes a clone from a candidate back to the release and names the candidate's id. | P | built | spec `workstation-update`, "A plain update takes a clone from a candidate back …" |
| `werkstatt-update --replace-clone` | A way out of a clone state the command cannot explain. | P | built | `README.md`, "Updating the workstation" |
| Warns about another devvm on the path | Says when the `devvm` that runs is not the clone it just updated. | P, C | built | spec `workstation-update`, "The command says when devvm on the path is another copy" |
| Supported distributions | Debian 13, Ubuntu 22.04, 24.04 and 26.04, and Rocky 9 and 10 work as workstation and as guest, with each one's install commands named. | P, C | built | `README.md`, "What you need"; `design/design.md`, section 7 [D 136: 361]; change `distros` |
| Releases as a tagged branch | A release is the tip of `stable`, tagged with its version, moved only by the principal. | P, C | built | `README.md`, "Updating the workstation" |
| Rules that protect `stable` | GitHub's branch rules so that nobody else can move the release branch. | P | specified | `design/design.md`, section 4 [D 50: 126]; issue #90 |
| A package to install | Werkstatt as a package instead of a git clone. | P, C | proposal | `README.md`, "Limits"; issue #41 |

### 2. First set-up: `werkstatt init`

| Name | What it does for its user | Who | State | Source |
|---|---|---|---|---|
| Prerequisites checked first | Before its first question it lists everything missing, with the install command for the workstation's distribution, and writes nothing until all is there. | P, C | built | `docs/setup.md`, "`werkstatt init`" |
| Coached bot account | Without a bot account, it prints the steps to make one and stops. | P, C | built | `docs/setup.md`, step 1; `design/runbooks/agent-account.md` |
| Administrative token by link | Prints a pre-filled link to GitHub's form and accepts only a classic token of the bot with exactly the scope `repo`. | P, C | built | `docs/setup.md`, step 2; spec `werkstatt-commands`, "`werkstatt init` takes …" |
| Accounts by number | The bot and the principal are compared by GitHub account number, so a renamed or taken-over login cannot pass for them. | P, C | built | `docs/setup.md`, step 3 |
| Own GitHub login untouched | The bot's token lies only in Werkstatt's own file; the user's `gh` login, its files and `~/.gitconfig` stay as they were. | P, C | built | `README.md`, "`werkstatt init`"; spec `werkstatt-commands`, "The administrative token reaches only the bot's gh calls" |
| Works without one's own `gh` login | Goes on with a weaker check and says how to get the stronger one. | C | built | `docs/setup.md`, "`werkstatt init`" |
| Every value shown, every step asked | Each parameter shows its default; each step says what it does and as which account, and asks `[Y/n]`. | P, C | built | `README.md`, "Enrolling an agent machine"; spec `werkstatt-commands`, "Every parameter shows its default and every step asks" |
| Run again to go on | After a stop or an interrupt the same command continues; a step already done is said, not asked. | P, C | built | `README.md`, "Enrolling an agent machine" |
| Nothing deleted unasked | Only the Claude token's file and a machine are ever deleted, each after a `y`. | P, C | built | `README.md`, "Enrolling an agent machine" |
| Which Werkstatt a machine gets | The version to enrol is asked once, default the release, and checked with GitHub before it is kept. | P, C | built | `docs/setup.md`, step 3 |

### 3. Making an agent machine: `werkstatt create` and `add`

| Name | What it does for its user | Who | State | Source |
|---|---|---|---|---|
| One command per machine | `werkstatt create` makes the bot's fork of each repository, the machine, its enrolment and its token, and ends with the machine's own check. | P, C | built | `README.md`, "`werkstatt create`"; spec `werkstatt-commands` |
| The fork is proved | An existing repository of the bot's name must be the bot's fork of that upstream, or `create` stops and names it. | P, C | built | spec `werkstatt-commands`, "The fork is derived and proved, not assumed" |
| The fork prepared | Issues switched on, the principal invited and the invitation accepted, the label `idea` made. | P, C | built | `docs/setup.md`, "`werkstatt create`: the steps in order" |
| Comments limited on the forks | Only the principal and the bot may comment on the bot's forks for six months; the end date is printed. | P, C, A | built | `docs/security.md`, "The comment limit on the bot's forks"; `design/design.md`, section 3 [D 94: 245] |
| The machine's token by link | A pre-filled link makes the machine's fine-grained token; `create` checks that it is the bot's and can push to every fork, and never prints it. | P, C | built | `docs/setup.md`, "The machine's GitHub token"; spec `werkstatt-commands` |
| Warning on dangerous token permissions | Asks GitHub, without changing anything, whether the token could administer a fork, read secrets, add webhooks or add keys, and asks again before going on. | P, C | built | `docs/setup.md`, permissions table; issue #83 |
| Rules per repository | Asks per repository whether its `CLAUDE.md` becomes rules of every session; default yes for one's own repositories, no for others'. | P, C | built | `README.md`, "`werkstatt create`"; spec `claudes-home` |
| Several repositories in one machine | `--add-repo` brings further repositories, each with its own fork, checkout and upstream. | P, C | built | spec `several-repositories` |
| `werkstatt add` | Adds a repository to a running machine later, asking for a new token only when the old one does not reach the new fork. | P, C | built | `docs/setup.md`, "`werkstatt add`"; spec `several-repositories` |
| Machine in a container | `--backend podman` or `docker` makes the machine a container that starts in seconds and needs no KVM, with its weaker wall said. | P, C | built | `README.md`, "`werkstatt create`"; `docs/machine.md`, "An agent machine in a container"; change `containers` (needs a devvm with container backends, not in a devvm release yet) |
| GPU in a machine | `--gpu` gives a container machine the workstation's NVIDIA GPUs, after devvm checks the prerequisite. | P, C | built | `README.md`, "`werkstatt create`"; change `containers` (as above) |
| Choice of guest | `--image ubuntu:24.04` or `rocky:9` makes the machine with another distribution than Debian 13. | P, C | built | `README.md`, "What you need"; change `distros` |
| Claude token handled carefully | The token's file is offered `chmod 600`, reaches the machine on standard input, and its file can be deleted afterwards. | P, C | built | `docs/setup.md`, "The Claude token"; table rows `claude-token`, `delete-claude-token` |
| A closing summary | The last lines name the machine, each upstream with checkout and fork, Werkstatt's commit, the end dates of the comment limits and the token, and how to log in. | P, C | built | `docs/setup.md`, after the steps table |
| Submodules safely | Submodules are fetched over HTTPS only, and one whose project is also in the machine points at that checkout. | P, C, A | built | `docs/setup.md`, "Submodules"; spec `several-repositories` |
| Private work repository | Without a token in the machine at first, the enrolment does the rest and says the order to finish. | P, C | built | `docs/setup.md`, "A private work repository …" |
| Private upstreams | Machines for repositories that are not public. | P, C | proposal | `README.md`, "Limits"; issue #29; `design/requirements.md`, section 7, open questions |
| An upstream that is the bot's fork | Allowed and said, with what that means for rules, incoming commits and the checks. | P, C | built | `docs/setup.md`, "… an upstream that is the bot's fork"; `design/design.md`, section 1 [D 117: 296] |
| Developing a plugin in the checkout | One line in the parameter file loads a Claude Code plugin from the work branch instead of the pinned one. | P, A | built | `docs/machine.md`, "Developing a plugin in the checkout: `plugin_dir`" |
| The machine's definition asked for | devvm shows the remote, its owner, the commit and the files of `.devvm/`, and runs nothing on the workstation before a typed `y`. | P, C | built | `docs/security.md`, "The machine's definition, `.devvm/`"; spec `devvm-create-from-remote` |
| A definition kept for life | The machine keeps the definition it was made from; no checkout's `.devvm/` is read for it later. | P | built | spec `devvm-create-from-remote`, "a VM keeps its definition for life" |
| Size caps | The workstation's limits on CPUs, memory and disk cannot be raised by a project's settings. | P | built | `docs/security.md`, "devvm's agent machine" |

### 4. Tokens and credentials

| Name | What it does for its user | Who | State | Source |
|---|---|---|---|---|
| `werkstatt tokens` | Checks every GitHub token with GitHub, one line each: works with days left, ends within 7 days, expired, or refused before its end date (perhaps leaked). | P, C | built | `README.md`, "`werkstatt tokens`"; `docs/setup.md`, "`werkstatt tokens`"; spec `werkstatt-commands` |
| Replace or retire from one place | For a token that fails it offers a replacement, and per machine a new token or deleting the machine. | P, C | built | `docs/setup.md`, "`werkstatt tokens`" |
| Expired told apart from revoked | A record of end dates (no secrets) lets it say whether GitHub refuses a token because it ended or because it was revoked. | P | built | `docs/setup.md`, "`werkstatt tokens`" |
| Scriptable token check | Exit status 1 while a GitHub token is expired, refused or missing; without a terminal it only lists. | P | built | `README.md`, "`werkstatt tokens`" |
| One Claude token per machine | Each machine gets its own Claude token; none is shared between machines. | P, C | built | `docs/security.md`, "devvm's agent machine"; spec `devvm-agent-machine` |
| No secret typed into a machine | Tokens reach a machine as files or on standard input; no step asks for a password or token in the machine, and sessions are told never to. | P, A | built | `docs/security.md`, "No secret typed into a machine"; `design/design.md`, section 2 [D 106: 265] |
| The token kept out of the chat | The commands that print the machine's token are denied in a session; the login is checked with a command that prints only the name. | A | built | `docs/machine.md`, "The settings" |
| Tokens in a keyring | The administrative token in the system's keyring instead of a file. | P | specified | `design/design.md`, section 2 (the principal, 2026-12-04); issue #30 |
| Two tokens per machine | One token to comment everywhere, another to push only to the machine's own forks. | P | proposal | `docs/setup.md`, "The machine's GitHub token"; issue #75 |
| A period of 30 days | Each machine's token ends after 30 days, so a lost token stops working by itself. | P | built | `docs/setup.md`, row `token`; `design/design.md`, section 2 [D 76: 174] |
| Rotation | At the end of its period a machine is made again with new credentials, smoothly. | P | specified | `design/design.md`, section 2 [D 59: 149]; `GLOSSARY.md`, "Rotation" |
| Warner | A warning before a token or key ends, so a machine is wound down first. | P | specified | `design/plan.md`, section 3, piece 11; `GLOSSARY.md`, "Warner"; issue #76 |
| Key list | A list of each machine's signing key, written only on the workstation and signed by the principal, that proves which machine signed a commit. | P, M | specified | `design/design.md`, section 2 [D 37: 100]; issue #53 |
| Key-adding token | A token of the bot on the workstation whose one permission is to add signing keys, so commits show as verified. | P, M | specified | `design/design.md`, section 2 [D 37: 100] |
| Rescue | Brings an honest machine's unpushed branches to the fork after its token ended. | P | specified | `design/plan.md`, section 3, piece 11; `GLOSSARY.md`, "Rescue" |

### 5. Sessions and their instructions

| Name | What it does for its user | Who | State | Source |
|---|---|---|---|---|
| `werkstatt-claude` | Starts a Claude Code session with the token and the set-up in place, in an empty folder with each checkout added. | P, A | built | `README.md`, "In the machine"; spec `claudes-home` |
| A branch does not steer the session | A checkout's `CLAUDE.md`, skills, agents, commands, hooks, settings and MCP servers do not load. | P, A | built | `docs/security.md`, "The instruction text"; `design/design.md`, section 1 [D 15, 16] |
| One instruction file, owned by root | The session's instructions are one file in parts, each naming its source and commit. | P, A | built | `docs/machine.md`, "Its instructions" |
| Acts that need the principal's word | The instructions list what a session does only after the principal said so in the session: releasing, deploying, merging upstream, spending past a ceiling, running another machine's code, closing issues, and more. | P, A | built | `enrolment/instructions.d/10-werkstatt.md`; `docs/security.md`, "The acts that need your word"; `design/design.md`, section 3 [D 46: 118] |
| Allowed without asking | Rebuilding and deleting the machine's own branches and merging within the bot's forks go ahead, recorded in the hand-over. | P, A | built | `enrolment/instructions.d/10-werkstatt.md`; `design/design.md`, sections 3 and 4 [D 77: 169; D 115: 294] |
| The repository's rules from upstream | Each repository's `CLAUDE.md` comes from upstream's default branch at the enrolment, its headings moved down so it cannot pose as Werkstatt's lines. | P, M, A | built | `docs/machine.md`, "Headings of a repository's part"; spec `claudes-home` |
| No instruction twice | An instruction an earlier part holds is not placed again, and the part says what was left out. | A | built | `docs/machine.md`, "No instruction twice"; issue #69 |
| Rules behind upstream | Before a session starts, says when upstream's `CLAUDE.md` changed since the enrolment, with the command that updates it. | P, A | built | `docs/machine.md`, "When the rules are behind"; spec `claudes-home` |
| The first reply lists what loaded | Each session's first reply shows the instruction files it loaded; a file the enrolment did not place is marked `UNEXPECTED`. | P, A | built | `README.md`, "`werkstatt-claude`"; spec `claudes-home`, "A session says which instruction files it loaded" |
| `werkstatt-loaded` | Lists a session's instruction files, what the user's own Claude folder holds and whether it loads, and the auto memory to review. | P | built | `docs/machine.md`, "The first reply"; spec `claudes-home` |
| A resume line that works | After a session ends, prints the `werkstatt-claude --resume ID` line to use instead of Claude Code's own. | P | built | `docs/machine.md`, "`werkstatt-claude`" |
| The session knows its place | The instructions name the machine, the bot, each repository's fork and upstream, which tracker to use, the labels in use, and the command that lists what changed since a time. | A | built | `docs/machine.md`, "Its instructions"; issues #70, #71 |
| Each post names its machine | Every issue, comment and pull request names the machine it was written in, since all machines post as the bot. | P, M, A | built | `docs/machine.md`, "Its instructions" |
| Hand-over as an issue | When the principal is to open a pull request, the session hands over a compare link, title and description ready to copy, in an issue assigned to them. | P, A | built | `enrolment/instructions.d/10-werkstatt.md` |
| Findings kept beyond the session | Sessions keep sub-agents' findings in a file, and what must outlast the machine on a branch or an issue. | P, A | built | `enrolment/instructions.d/10-werkstatt.md` |
| Messages between sessions refused | Messages from other sessions are dropped and the tool that lists other agents is denied. | P, A | built | `docs/security.md`, "The placed settings"; `design/design.md`, section 0 [D 13 to 15] |
| Connectors and remote control off | claude.ai connectors and Remote Control are off in agent machines. | P | built | `docs/security.md`, "The placed settings"; `design/design.md`, section 3 [D 44: 117] |
| Settings served by claude.ai explained | Says how to see whether an organisation's served settings replace the placed ones. | P, C | built | `docs/machine.md`, "Settings served by claude.ai"; spec `claudes-home` |
| Auto memory kept and shown | Notes a machine keeps across its sessions stay, and are shown for review. | P, A | built | spec `claudes-home`, "Auto memory stays on and is shown" |
| Which `CLAUDE.md` an agent follows | Offer the branch's rules, apply one's own changes, and ask only when an upstream change brings new instructions. | P, A | specified | `design/requirements.md`, section 3.2.4 (2026-12-09) |
| Runs without a terminal | Sessions that run unattended, with acts approved in advance. | P | specified | `docs/machine.md`, "No session without a terminal"; `design/design.md`, section 3 [D 76: 172] |
| Claude Code's command sandbox | Claude Code's own sandbox for the commands a session runs. | P | proposal | `README.md`, "Limits"; issue #4 |
| Working habits of the kaizen plugin | Sessions number their questions, keep changes tight, report evidence, agree a cost ceiling and have larger changes reviewed by another agent. | P, A | built | `enrolment/kaizen.pin`; `docs/machine.md`, "Its instructions" |
| A cost ceiling that does not crash | At three quarters of a ceiling a review of spend is written; the last quarter brings work to a state that can be picked up. | P | built (as instruction) | `design/plan.md`, section 6 [D 110: 284; D 113: 291]; kaizen standing instructions |

### 6. What a machine gets

| Name | What it does for its user | Who | State | Source |
|---|---|---|---|---|
| The bot's identity | Commits in the machine carry the bot's name and e-mail. | A, M | built | spec `enrolment-machine-half`, "The bot's identity and a signing key …" |
| A signing key per machine | Every commit and tag is signed with a key made in the machine. | A, M | built | `docs/machine.md`, "What the machine gets" |
| Remotes set | In each checkout, `origin` is the bot's fork and `upstream` the original, fetched. | A | built | spec `enrolment-machine-half`, "The checkout's remotes are the runbook's" |
| The checkout's hooks switched on | A repository's own git hooks run at each commit and push. | A, M | built | `docs/machine.md`, "What the machine gets" |
| Tools ready | `gh`, Claude Code, the kaizen plugin, Matt Pocock's skills, Node.js, OpenSpec, pre-commit, gitleaks, jq and the tools to try a terminal program by eye. | A | built | `enrolment/installs`; `docs/machine.md`, "What the machine gets" |
| Installs at named versions | The plugins come at a full commit, Node.js and gitleaks are checked against their checksums, and nothing beyond the list is installed. | P, A | built | `docs/security.md`, "Installs at named versions" |
| Plugin and its instructions agree | The kaizen plugin and its standing instructions come from the same pinned commit. | A | built | `docs/machine.md`, "The kaizen pin" |
| Enrolment at a full commit | What a machine gets does not change when a branch moves later. | P | built | `docs/security.md`, "The enrolment at a full commit id" |
| Progress while it runs | Each enrolment step says what it does, and the installs name each item and its result. | P, C | built | `docs/machine.md`, "What the enrolment does" |
| Says what it does not prove | The enrolment's last lines say what nobody outside the machine checked. | P, C | built | spec `enrolment-machine-half`, "The limits are said"; `docs/machine.md` |
| `werkstatt-done` | One line each, passed or failed: identity, signed commit, Claude token, commands, and per repository that a push to upstream is refused and to the fork allowed. | P, C, A | built | `README.md`, "`werkstatt-done`"; spec `enrolment-machine-half` |
| `werkstatt-upgrade` | The machine moves itself to the newer release, after showing in full what would change and a `yes`. | P, A | built | `README.md`, "Updating the workstation"; `docs/machine.md`, "`werkstatt-upgrade`"; change `machine-upgrade` |
| The session offers the upgrade | `werkstatt-upgrade --check` says whether a newer release exists, and a session offers it and runs it on the principal's word. | P, A | built | `docs/machine.md`, "`werkstatt-upgrade`" |
| Upgrade only forwards, only from the release | Refuses a source on the bot's fork, a branch other than `stable`, and any move that is not forwards. | P | built | `docs/machine.md`, "`werkstatt-upgrade`" |
| Upgrade cleans up | Removes what the old release placed and the new one does not; checkouts, worktrees and memory stay. | P, A | built | `docs/machine.md`, "`werkstatt-upgrade`" |
| One base image | One list of pins for every machine. | P | proposal | `design/design.md`, section 1 ([W], [O]) |

### 7. Reading issues and pull requests

| Name | What it does for its user | Who | State | Source |
|---|---|---|---|---|
| `werkstatt-read` | Prints an issue or pull request with every line marked: the principal's words, or data. | P, A | built | `README.md`, "`werkstatt-read`"; spec `tracker-reading` |
| Only the principal's own words direct | A text counts as the principal's only when they wrote it and every edit is theirs; the bot's own text is data. | P, A | built | spec `tracker-reading`; `design/design.md`, section 3 [D 42: 108, 109] |
| Doubtful texts withheld | A text of the principal's that someone else edited, or in a thread where someone deleted theirs, is withheld and named. | P, A | built | `docs/reading-helper.md`, marks table; spec `tracker-reading` |
| Hidden text shown | Text the browser does not show is printed, marked and counted as a finding for the principal. | P, A | built | spec `tracker-reading`, "Text the browser does not show …"; `design/design.md`, section 3 [D 44: 117] |
| Quotes and agent drafts are data | Quoted lines and a text marked as an agent's draft never count as the principal's words. | A | built | spec `tracker-reading`, "Parts of the principal's text that are not their words are data" |
| Changed after the principal answered | Marks a text edited after the principal's reply, so a question cannot be changed under its answer. | A | built | spec `tracker-reading`, "A change after the principal's text is marked" |
| Versions and first-seen copies | Each text shows its id and version and whether it changed since the machine first read it; a session names the version it acted on. | P, A | built | spec `tracker-reading`, "Each text is kept as first seen …" |
| Fails closed | When anything cannot be read in full, it prints nothing of the thread and says what failed. | A | built | spec `tracker-reading`, "When it cannot read everything …" |
| Escaped control characters | Characters a terminal would not show as written are printed as visible escapes. | P, A | built | spec `tracker-reading`, "Control characters … are escaped" |
| Attachments saved | Files the principal shows in a text, and images of others, are saved to files and listed with the same marks. | P, A | built | `docs/reading-helper.md`, "Attachments"; issue #118 |
| The reading guard | The ordinary other ways to read tracker text in a session are denied, pointing to `werkstatt-read`. | P, A | built | `docs/security.md`, "The reading guard"; spec `tracker-reading-guard` |
| Naming is not reading | Writing a link or a `gh` command into a note file passes the guard. | A | built | `docs/reading-helper.md`, "What passes the hook"; change `guard-naming` |
| A log of denials | Each refused read leaves a line (time, tool, kind), never the command. | P | built | spec `tracker-reading-guard`, "Each denial leaves a note" |
| An alert on instructions from outside | A warning when an outside text reads as an instruction to change or run something. | P | proposal | `docs/security.md`, "Known gaps"; issue #78 |
| Comment helper | Signs the bot's comments with the machine's key, so a reader can tell which machine wrote one. | P, M | specified | `design/plan.md`, section 3, piece 11; `GLOSSARY.md`, "Comment helper" |

### 8. Code coming in and going out

| Name | What it does for its user | Who | State | Source |
|---|---|---|---|---|
| `werkstatt-incoming` | Sorts the commits of a branch into from upstream, the machine's own, accepted and foreign, and stops at foreign ones. | P, A | built | `README.md`, "`werkstatt-incoming`"; `docs/machine.md`; `design/design.md`, section 0 [D 95, 97: 250] |
| Accept a branch once | The principal's sentence in the chat accepts one branch tip by its full id; later commits are foreign again. | P, A | built | `docs/machine.md`, "Accepting a branch once" |
| `werkstatt-code-files` | Tells the reader which files of an agent's change are code that runs, to read line by line; it reads git objects only and runs nothing. | P, M | built | `docs/code-files.md`; spec `code-running-files` |
| Quiet paths from the base | A project declares documentation paths as text to read; a branch cannot declare its own files quiet. | M | built | `docs/code-files.md`, "Declaring quiet paths"; spec `code-running-files` |
| The agent never merges upstream | The machine's token cannot write the principal's repositories; the principal merges. | P, M | built | `docs/security.md`, "The machine's GitHub token"; `design/design.md`, section 4 [D 50: 131] |
| Ready link | One link opens GitHub's pull request form from the fork's branch with the agent's draft filled in and marked as a draft. | P, M | built | spec `ready-link` (kaizen plugin); `design/design.md`, section 4 [D 53: 134] |
| References name their tracker | `Refs` and `Closes` name the working tracker apart from upstream's, and a check warns about a closing keyword. | P, M, A | built | spec `commit-reference-check` (kaizen plugin); `design/design.md`, section 3 [D 79: 186] |
| Issues closed with a link back | After a `Closes` line lands upstream, the bot closes the issue with a comment naming the commit. | P, M | built (as instruction) | `design/design.md`, section 3 [D 89: 220]; kaizen standing instructions |
| Watcher | A script on the workstation that checks every new commit and branch movement on the bot's forks against the key list, and reports without blocking. | P | specified | `design/design.md`, sections 2 and 5 [D 37: 100; D 55: 135]; `design/plan.md`, piece 9; issue #53 |
| Records and flags | The watcher's two levels: a record for an event with a benign explanation, a flag for what should not happen. | P | specified | `design/design.md`, section 5 [D 94: 240] |
| Merge command | Takes the pull request and the commit the principal read, stops if the branch moved, and fast-forwards `main`. | P, M | specified | `design/design.md`, section 4 [D 50: 124, 130]; `design/plan.md`, piece 10; issue #53 |
| Drill | A harmless planted line in a change, to test whether the principal or a reviewing agent notices it. | P, A | specified | `design/design.md`, section 4 [D 101: 253; D 103: 259] |
| A quick look before new code runs | An agent without credentials looks at code that is not known good before it is installed. | P | proposal | `design/requirements.md`, section 2.11 ([deferred]) |

### 9. The wall between machine and workstation

| Name | What it does for its user | Who | State | Source |
|---|---|---|---|---|
| Nothing shared | An agent machine gets no shared folder, no forwarded SSH agent, no git identity of the principal's and no shared Claude token. | P, C | built | `README.md`, "Security"; spec `devvm-agent-machine`; `design/design.md`, section 1 [D 15, 26] |
| SSH forwards nothing | Every devvm connection switches off agent forwarding, X11 and local commands; `-A` into an agent machine is always refused. | P, C | built | spec `devvm-ssh-options` |
| Machine text cut to printable | What devvm and Werkstatt print from a machine is cut to printable characters, so it cannot steer the terminal. | P | built | `docs/security.md`, "What a machine prints on the workstation" |
| `devvm reset` asks first | Before a reset, devvm lists unpushed commits and changed files and asks. | P, C | built | spec `devvm-reset` |
| `devvm cp` | Copies files into and out of a machine; what comes out is unpacked apart and only files, folders and links are taken. | P, C | built | spec `devvm-cp` |
| A new host key at re-creation | A machine made again under the same name gets a new host key. | P | built | spec `devvm-agent-machine`, "A new host key at re-creation" |
| Read-only host folders | Named folders of the workstation shared read-only, with `rw` only on request and with a warning. | P, C | specified | `design/design.md`, section 1 [D 141: 393, 394, 396] |
| A tmux layer, recommended | A recommended terminal layer on the workstation with its settings. | P | specified | `design/design.md`, section 1 [D 106: 264]; issue #8 |
| Recommended terminal programs | A short list of terminal programs that cope best with a machine's output. | P | specified | `design/design.md`, section 1 [D 106: 262; D 107: 271]; issue #10 |
| A window name a machine cannot draw | `devvm ssh` names its window from the workstation's side, to tell machines apart. | P | proposal | `design/design.md`, section 1 [L 106: 266]; `uellue-bot/devvm` issue 12 |
| A machine's network looked at | Constraining what a machine sees of its host and of other machines. | P | proposal | `design/design.md`, section 1 [D 98: 252 for looking into it; L for how]; `uellue-bot/devvm` issue 11 |
| Root on request | Giving the agent sudo and taking it away again from the workstation. | P | proposal | `design/design.md`, section 1 [L 31, 33] |
| A tool to read code in a machine | Something better than a remote editor to read code inside a machine without exposing the workstation. | P | proposal | `design/design.md`, section 1 [D 76: 167]; `uellue-bot/devvm` issue 9 |

### 10. The board and the Disponent

| Name | What it does for its user | Who | State | Source |
|---|---|---|---|---|
| The board | A GitHub Project of the bot, one card per issue or pull request, in the columns Backlog, Next, for the principal, agent working, waiting on someone else and done. | P | built | `README.md`, "The board"; `design/requirements.md`, section 6 |
| `werkstatt-read --board` | Lists the cards with titles marked as in a thread, their fields, labels and assignees, then the open items without a card. | P, A | built | spec `tracker-reading`, board requirements |
| `werkstatt-board` | Puts cards in a column or sets another field, several at once, all checked before any is written, with `--dry-run` first. | P, A | built | spec `board` |
| Board fields listed | Shows the board's fields and their options. | P | built | spec `board`, "The board's fields are listed" |
| Board written only through Werkstatt | Every `gh project` call is denied; agent machines hold no token for the board. | P | built | spec `tracker-reading-guard`; spec `board` |
| The Disponent | One Claude Code session in a container of its own that turns the agents' labels and assignees into card moves and flags what waits for the principal. | P | built | `docs/disponent.md`; spec `disponent`; `design/design.md`, section 3 [D 124: 317, 318] |
| Start, attach, status, stop | Four commands run it, talk to it, check it and stop it; it resumes its last session. | P | built | `docs/disponent.md`, "Start, talk, stop" |
| Its three tokens checked | Each token is pasted once, checked with GitHub, and kept on the workstation for the principal only. | P | built | `docs/disponent.md`, "Its three tokens" |
| It cannot push | Its GitHub tokens let it write the board, labels and comments on the bot's repositories, and push nowhere. | P | built | `docs/disponent.md`, "What it may not do"; spec `disponent` |
| Remote Control only while used | A full Claude login only between the principal's log-in and log-out; `status` reminds while one is in. | P | built | `docs/disponent.md`, "Remote Control"; `design/design.md`, section 3 [D 124: 333] |
| Its loaded files listed | `start` and `status` list the files in its home a session loads, with dates, to spot ones not expected. | P | built | `docs/disponent.md`, "Limits" |
| It learns through issues | It changes its ways through memory, and what should last goes as an issue into its instructions. | P | built | `docs/disponent.md`, "Changing what it does" |
| Debrief notes from it | Notes for the debrief reach Werkstatt's ledger through comments on one issue. | P | built | `docs/disponent.md`, "Changing what it does"; issue #104 |
| Overviews beyond the bot | An overview of upstream pull requests ready to merge, CI state and quiet agent machines. | P | specified | `design/requirements.md`, section 7, "Demand" |
| Cards grouped into workstreams | A card per workstream, with its other issues under it. | P | specified | `design/requirements.md`, section 6, "Requirements" |
| Private projects through a GitHub App | Reading and tracking private repositories with an App instead of a token. | P | proposal | `design/requirements.md`, section 7; issue #99 |

### 11. Checks for repositories

| Name | What it does for its user | Who | State | Source |
|---|---|---|---|---|
| Werkstatt's own check | `./check.sh` runs the design text checks, lint, private-data and secret checks and the tests, and states a pass positively. | M (Werkstatt) | built | spec `repository-check`; `README.md`, "For developers" |
| Checks on commit and push | Git hooks run pre-commit on each commit and the private-data check and fast check before each push. | M (Werkstatt), A | built | `README.md`, "For developers"; change `pre-commit` |
| CI only on pull requests | The whole check runs on pull requests, not on every push, to spare GitHub's runners. | M (Werkstatt) | built | spec `repository-check`, "CI runs the whole check"; `design/requirements.md`, section 3.2.7 |
| Posted text checked | A text for an issue or comment is checked for private data and secrets before it is posted. | A | built (for Werkstatt's repositories) | `CLAUDE.md`, "Check"; `README.md`, "For developers" |
| Project check | Werkstatt's private-data check on any repository an agent works on, by an agent hook. | M | specified | `design/requirements.md`, section 3.2.11 (2026-12-09: "let's not build this now"); `GLOSSARY.md`, "Project check" |

### 12. Watching, records and recovery

| Name | What it does for its user | Who | State | Source |
|---|---|---|---|---|
| Recorder | A recording of the principal's terminal sessions for review, kept 90 days. | P | specified | `design/design.md`, section 5 [D 57: 141; D 106: 267]; `design/plan.md`, piece 8 |
| Reader VM | A machine that holds no credential, where sessions read recordings and material and only give advice. | P | specified | `design/design.md`, section 5 [D 57: 142] |
| Private records | The workstation pulls each machine's own notes and keeps them outside the machine. | P | specified | `design/design.md`, section 6 [D 34: 97] |
| Officer | The principal's own scripts on the workstation that hold the key list and the verdicts. | P | specified | `design/design.md`, section 0 [D 13 to 15; D 89: 218] |
| Pause | Stopping a flagged machine without asking it, so nothing changes while the flag is judged. | P | specified | `design/design.md`, section 6 [D 95: 249]; `design/plan.md`, piece 11 |
| Rebuild, never clean | A suspect machine is made again rather than cleaned; work is redone from what was pushed. | P | specified | `design/design.md`, section 6 [D 1, 24; D 60: 152] |
| A flag list on the workstation | The watcher's flags as a list and a notification on the workstation. | P | specified | `design/design.md`, section 5 [D 55: 135, 138] |
| Polier | Checks of consistency over the whole set-up, on the workstation, without a model. | P | proposal | `GLOSSARY.md`, "Polier"; `design/requirements.md`, section 3.2.5 (round 13) |
| Unfinished business before a holiday | A check across all machines for work not yet pushed or merged. | P | proposal | `design/design.md`, section 2 [L 77] |

### 13. Documents

| Name | What it does for its user | Who | State | Source |
|---|---|---|---|---|
| README | What to install, the commands, the security overview and the limits, on one page. | P, C | built | `README.md` |
| Security page | Each barrier and safeguard with where it lives, what it does not cover and where it is tested, and the known gaps. | P, C, M | built | `docs/security.md` |
| Set-up page | Every question of `init` and `create` by name, the token checks, submodules and special cases. | P, C | built | `docs/setup.md` |
| Machine page | What the enrolment places, what a session loads from where, and the details of the machine's commands. | P, C | built | `docs/machine.md` |
| Reading page | The marks of `werkstatt-read`, what the guard denies and what passes it. | P, A | built | `docs/reading-helper.md` |
| Disponent page | Its tokens, starting it, Remote Control, what it may and may not do, and how to undo it. | P | built | `docs/disponent.md` |
| Limits said openly | The README and each command say what is not checked and what a turned machine could still do. | P, C, M | built | `README.md`, "Limits"; spec `enrolment-machine-half`, "The limits are said" |
| Glossary | One word for each thing, with words to avoid. | P, C, M | built | `GLOSSARY.md` |
| Help on every command | `--help` on each command gives its full text. | P, C, A | built | `bin/werkstatt` usage; `docs/machine.md`, head |
| Undo steps | Each command that makes something says how to undo it. | P, C | built | `README.md`, "`werkstatt init`"; `docs/disponent.md`, "Undo" |

## Counts

| Area | Rows | built | specified | proposal |
|---|---|---|---|---|
| Installing and updating the workstation | 15 | 13 | 1 | 1 |
| First set-up: `werkstatt init` | 10 | 10 | 0 | 0 |
| Making an agent machine: `werkstatt create` and `add` | 22 | 21 | 0 | 1 |
| Tokens and credentials | 15 | 8 | 6 | 1 |
| Sessions and their instructions | 24 | 21 | 2 | 1 |
| What a machine gets | 16 | 15 | 0 | 1 |
| Reading issues and pull requests | 15 | 13 | 1 | 1 |
| Code coming in and going out | 13 | 8 | 4 | 1 |
| The wall between machine and workstation | 13 | 6 | 3 | 4 |
| The board and the Disponent | 16 | 13 | 2 | 1 |
| Checks for repositories | 5 | 4 | 1 | 0 |
| Watching, records and recovery | 9 | 0 | 7 | 2 |
| Documents | 10 | 10 | 0 | 0 |
| All | 183 | 142 | 27 | 14 |

"built" includes three rows built as an instruction to sessions rather than as code (the cost ceiling, closing issues after a `Closes` line lands) or for Werkstatt's own repositories only (posted text checked); the row says so.
