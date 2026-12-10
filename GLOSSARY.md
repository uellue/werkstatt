# Werkstatt

The vocabulary of Werkstatt: the tools and rules with which one **Principal** directs several coding agents, each in a virtual machine of its own, acting on GitHub through a machine account. Terms of the kaizen plugin keep their meaning from `GLOSSARY.md` of `uellue/skills` (principal, working tracker, walk-through, hallway test, hand-over) and are not defined again here. Where a term below has an agent's proposal as its source and not a decision of the principal, `design/design.md` says so in the mark of the line that uses it. Written by an agent with the domain-modeling skill of Matt Pocock's skills (version 1.3.2) from the table "Words the design uses" in `design/README.md`; not reviewed by a person.

## Language

### The whole

**Werkstatt**:
The whole organisation one principal directs: the principal, their agents and sessions, the **Workstreams**, and the set-up that links them; also the name of the repository that holds that set-up. The name is the principal's ("Ok, werkstatt it is", 2026-11-24), given for a word for the whole, "like swarm, but organized and coordinated": the master's workshop, with several pieces on the benches at once, each at its own pace, and nothing leaves without the master's sign-off; each principal runs their own (`design/record/architecture-workstreams.md`, section 2).
_Avoid_: swarm, orchestra, agent organisation, workshop (reads as a training event)

**Workstream**:
One strand of work with its own goal, state, open questions and approvals, running in parallel with others; tracked in one or more issues and worked by one or more sessions or agents. Chosen on 2026-11-24 over "thread" (`design/requirements.md`, head of the document of 2026-11-24).
_Avoid_: thread (GitHub's review threads), line of work, track (too close to "tracker")

**Disponent**:
The one Claude session, in a sandbox of its own and not an **Agent machine**, that keeps the principal's board and an overview of their projects: it turns the agents' labels and assignees into cards and moves, and flags what waits for the principal; it decides nothing and pushes to no repository. The German trade word for who keeps the planning board and tells the master what is waiting; the principal's choice ("Disponent it is!", 2026-12-10, round 124 of the collection).
_Avoid_: steward (claims authority), dispatcher (sends out work, which the principal does), assistant, monitor (the **Watcher** checks origin and security)

### Machines

**Workstation**:
The principal's own machine, which holds their keys and runs devvm, and from which the **Officer** acts.
_Avoid_: L0, host (for this machine alone), laptop

**Agent machine**:
A virtual machine made by devvm in which one agent works as root under its own account, sharing no writable folder with the **Workstation**.
_Avoid_: dev VM, sandbox

**Build machine**:
The **Agent machine** in which Werkstatt itself is built; it plays the **Workstation** in tests of the whole.
_Avoid_: CI machine

**Reader VM**:
A virtual machine that holds no token, key or identity, in which sessions read recordings and material and what they write is advice.
_Avoid_: analysis VM

**Starter command**:
The command that starts `claude` from Claude's home with the checkout added to the session.
_Avoid_: launch script

### Identity and credentials

**Enrolment**:
Making an **Agent machine** ready for work: Claude's home, git identity and signing, its tokens and key, and its line in the **Key list**. Its machine half runs inside the machine and holds nothing; its host half is run by the principal on the **Workstation**.
_Avoid_: provisioning, setup

**Key list**:
The file with one line per **Agent machine** (name, validity dates, public key) that only the **Workstation** writes and the principal signs; the proof of which machine signed.
_Avoid_: allowed signers, key registry

**Key-adding token**:
The token of the bot, held on the **Workstation** only, whose one permission is to add signing keys to the bot's account.
_Avoid_: admin token (that is the **Administrative token**)

**Administrative token**:
The bot's classic token with the scope `repo`, kept on the **Workstation** in `~/.config/werkstatt/bot-token` and given to gh as `GH_TOKEN`, with which `werkstatt init` and `werkstatt create` prepare the bot's forks; it reaches no **Agent machine**.
_Avoid_: admin token, bot token

**Period**:
The life of an **Agent machine**'s token and key, 30 days as a trial.
_Avoid_: lifetime, expiry

**Rotation**:
Re-creating an **Agent machine** at the end of its **Period** with new credentials.
_Avoid_: renewal, refresh

### Guards and watching

**Barrier**:
A limit that sits where no session it restricts can change it (the principal, 2026-11-26; `design/requirements.md`, "Two kinds of limit").
_Avoid_: guardrail

**Safeguard**:
A check within the agent's reach that catches slips (the principal, 2026-11-26; `design/requirements.md`, "Two kinds of limit").
_Avoid_: guardrail, barrier (for a check the agent could get past)

**Own check**:
A check of Werkstatt's own repository, for work on Werkstatt: `check.sh`, its git hooks and CI (the principal, 2026-12-09; `design/requirements.md`, 3.2.11).
_Avoid_: self-check

**Project check**:
A check that Werkstatt brings to any repository an agent works on, whatever that repository's own checks are; for example the private-data check run by an agent hook (the principal, 2026-12-09; `design/requirements.md`, 3.2.11).
_Avoid_: repository check (the name of the spec of the **Own check**)

**Officer**:
The principal's own scripts on the **Workstation** that hold the **Key list**, the **Officer's record** and the verdicts, and do the identity work; not an agent.
_Avoid_: admin agent, supervisor

**Polier**:
The checks of consistency over the whole set-up, a script on the **Workstation** without a model; the principal's name for it.
_Avoid_: linter, auditor

**Watcher**:
The script that checks every new commit and branch movement on the bot's forks against the **Key list**, and the principal's texts for foreign edits; it reports and never blocks.
_Avoid_: monitor, guard

**Watcher's round**:
One run of the **Watcher** on a timer, without a model, whose first group of checks covers GitHub and the bot's forks.
_Avoid_: scan, poll

**Pause**:
Stopping an **Agent machine** without asking it, so that nothing in it changes while a flag is judged.
_Avoid_: freeze, quarantine

**Rescue**:
Bringing an honest **Agent machine**'s unpushed branches to the fork after its token ended.
_Avoid_: backup

**Warner**:
The check that warns before a token or key ends.
_Avoid_: reminder

**Egg**:
A harmless planted line that tests whether a read notices it.
_Avoid_: canary, honeypot

**Drill**:
The standing test that plants an **Egg** in the work and notes whether the reading agent or the principal reports it.
_Avoid_: red team, pen test

### Reading and handing over

**Reading helper**:
A script in each **Agent machine** that prints an issue or pull request with every text marked by its author and editor, foreign text set apart and hidden text shown; a hook denies other ways of reading.
_Avoid_: gh wrapper, viewer

**Comment helper**:
The helper used in place of `gh issue comment` that signs the bot's comments with the **Agent machine**'s key.
_Avoid_: posting helper, writing helper

**Merge command**:
The **Officer**'s command that takes the pull request and the commit the principal read, stops if the branch moved, and fast-forwards `main`.
_Avoid_: merge script, auto-merge

**Update command**:
The one command that moves Werkstatt and devvm on the **Workstation** to a commit the principal names.
_Avoid_: upgrade script

**Code-running files**:
The list that splits a diff into files whose change is code that runs, or decides where code comes from, and the rest.
_Avoid_: risky files

**Recorder**:
`record.sh` of the kaizen plugin: it records a terminal session on the host, output and timing only.
_Avoid_: logger, session log

**Three standings**:
The three levels at which a text counts: the terminal, which sets the scope and can approve; the principal's own text on a tracker, which directs work inside the scope; everything else, which is data.
_Avoid_: trust levels, permissions

### Where things live

**Template**:
The principal's own repository of defaults, between Werkstatt, which anyone can reuse, and the **Site file**.
_Avoid_: dotfiles, base config

**Site file**:
The file of one **Workstation** that the **Enrolment** places in Claude's home.
_Avoid_: local config, user settings

**What-is-what list**:
A short list of the principal's repositories, so that agents find the right one. Not in use since 2026-12-04, when the principal dropped it: "Repo list is redundant with listing the repos owned by the bot account. We just do that when we need that info. We add a map/misc repo if and when we need it."
_Avoid_: portfolio, index

**Private record**:
An **Agent machine**'s own notes, which the **Workstation** pulls and keeps outside the machine.
_Avoid_: notes, memory

**Officer's record**:
The **Key list**, the enrolments and the verdicts, kept in a private repository of the principal.
_Avoid_: ledger (a kaizen word)

**Design record**:
The folder `record/` of this repository: how the design came about, frozen, and nothing in it is the design as it stands.
_Avoid_: history, archive

### Building

**Try-out**:
The principal's own first use of what was built, on their real **Workstation**; the first is an **Agent machine** made the new way, the second is the flow from issue to merge.
_Avoid_: pilot, beta

**Round (of a decision)**:
One exchange in which the principal decides, numbered in the collection of their words; a mark such as [D 76: 170] cites the round and the item.
_Avoid_: iteration, session
