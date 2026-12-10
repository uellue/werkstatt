# Werkstatt's design: what is where

Werkstatt is a set of tools and rules with which one person, called the principal, directs several AI coding agents: each agent works in a virtual machine of its own and acts on GitHub through a machine account. The pieces of the first try-out are built and merged into the forks' `build` (`../openspec/build/record.md`). These files were written by AI sessions (Claude Code) directed by the principal; where a file says nothing else at its top, take it as not reviewed by a person.

## For people

Three kinds of files lie here, and only the first says how things are:

| Kind | Files | Standing |
|---|---|---|
| **Authoritative** | `design.md`, `requirements.md`, `examples.md`, `stakeholders.md`, `plan.md`, `runbooks/` | Edited in place. Each says its own part once; the others point to it. |
| **Background** | `research/`, `walkthroughs/` | What was looked up and walked through, with its date. Not edited; a later finding goes into the authoritative files, not here. |
| **Record** | `record/` | How the design came about, from 2026-11-24 to 2026-12-02: earlier versions, the failure-mode analysis, the design sheets, the reviews, the principal's words round by round. Frozen. Nothing in it is the design as it stands. |

Start with `design.md` (about four pages). To build, go on to `plan.md`.

## For agents

Not reviewed by a person. Written on 2026-12-02 by the session that made the layout.

**The authoritative files**

- `design.md`: how the system is meant to be built and why, in eight parts. Every statement carries a mark that says whether the principal decided it, and in which round. Read its head for the marks and for how it changes.
- `requirements.md`: what is needed, along a demand and requirements form: the document of 2026-11-24, the requirements the principal stated since, sorted by the form's sections, the topic of an agent's own account, and the scope and classes of an adversarial walk-through for security.
- `examples.md`: acceptance examples with IDs (E52 to E66 so far). `stakeholders.md`: who it is for.
- The open items are on the trackers (`uellue-bot/werkstatt`, `uellue-bot/devvm`, `uellue-bot/skills`). `open-items.md`, which listed them while the design was drafted, is retired; its note says where each went (`open-items.md`, `record/open-items-check-2026-12-07.md`).
- `plan.md`: the stages of the building, the order of pieces, what the principal does by hand, how a piece is built, what runs unattended.
- `runbooks/agent-account.md`: how a repository is set up for an agent with its own GitHub account, as it was done by hand. `runbooks/build-machine-instructions.md`: the instruction text for sessions on the build machine, which start in a folder of their own (`plan.md`, section 2, step 8).
- `../openspec/` (from the first piece on): the specification of each built piece. A statement about what a built piece does lives there, not in `design.md`.

**Rules that keep it in one piece**

- One statement, one place. Where two files would say the same, one says it and the other points.
- A review, a research or a walk-through writes its report into `research/`, `walkthroughs/` or the record, and proposes edits to the authoritative files. It never writes a second "design as it stands".
- A decision of the principal's is recorded as a round with their words (the collection, `record/debriefs/fmea-collection.md`, holds rounds 1 to 132), and the authoritative line changes in the same commit, with the round in its mark. Only the principal's words decide: a short "yes" to a question with two answers, a "maybe" and a "let's try" are written down as what they are.
- Text for people comes before text for agents. Terms are those of `GLOSSARY.md` in `uellue/skills` ("principal", "working tracker", "barrier", "safeguard", "walk-through", "hallway test") and of Werkstatt's own `GLOSSARY.md` at the root of this repository (piece g, 2026-12-02).

**Background, with what each was for**

| Where | What |
|---|---|
| `research/multi-agent-prior-art.md`, `workstreams-tools.md`, `workstreams-mapping.md` | other tools and how the needs map onto existing ones (2026-11-24) |
| `research/claude-code-features.md`, `remote-control-alternatives.md` | what Claude Code offers for sessions, messaging and remote control (2026-11-24 to 27) |
| `record/debriefs/synthesis/walkthroughs/research-*.md` | Claude Code, GitHub, VMs and containers with git, other tools, the Linux kernel's process (2026-12-01) |
| `record/debriefs/synthesis/terminal-research/` | what a VM's output can do to a terminal, from published sources (2026-12-02) |
| `record/debriefs/synthesis/walkthroughs/02-devvm-trial.md` | a real trial of devvm on nested VMs, with timings |
| `walkthroughs/` | five walk-throughs of the principal's day, a LiberTEM release and maintenance, and a colleague enrolling an agent account (2026-11-20 to 24) |
| `record/debriefs/synthesis/walkthroughs/wt-*.md` | sixteen walk-throughs of real development work under the design (2026-12-01) |

**Words the design uses.** Looked up in the design sheets by an agent on 2026-12-02; a short aid from before Werkstatt had its own list of words, `GLOSSARY.md` at the root of this repository (piece g of the plan), which holds where the two differ; not a definition. Where the sheets and a later round differ, `design.md` holds.

| Word | What the sheets mean by it | Sheet |
|---|---|---|
| the workstation | the principal's machine that holds their keys and runs devvm; the sheets also call it L0 | `part-1.md` |
| the officer | the principal's own scripts on the workstation that hold the key list, the record of enrolments and the verdicts, and do the identity work; not an agent | `part-2.md`, section 8 |
| the Polier | the checks of consistency over the whole set-up, as a script on the workstation without a model; the principal's name for it | `part-5.md` |
| the watcher, its round | the script that checks every new commit and branch movement on the bot's forks against the key list, and the principal's texts for foreign edits; it reports and never blocks. The round is its run on a timer; the round's first group is the checks of GitHub and the bot's forks | `part-2.md`, section 4; `part-5.md`, section 2 |
| a flag, a record | two levels of the watcher's output: a flag is something that should not happen, a record an event with a plausible benign explanation; a flag only raises attention | `design.md`, section 5 |
| the reader VM | a VM that holds no token, key or identity; sessions on it read recordings and material, and what they write is advice | `part-5.md`, section 5 |
| the enrolment | making a VM ready: Claude's home, git identity and signing, its tokens and key, its line in the key list. The machine half runs inside the VM and holds nothing; the host half is run by the principal on the workstation | `part-2.md`, sections 2, 3 and 8 |
| the key list | a file with one line per VM (name, validity dates, public key) that only the workstation writes, signed by the principal; the proof of which VM signed | `part-2.md`, section 3 |
| the key-adding token | a token of the bot, held on the workstation only, whose one permission is to add signing keys to the bot's account | `part-2.md`, section 3 |
| the starter command | the command that starts `claude` from Claude's home with the checkout added | `part-1.md`, section 4 |
| the reading helper | a script in each VM that prints an issue or pull request with every text marked by its author and editor, foreign text set apart and hidden text shown; with a hook that denies other ways of reading | `part-3.md`, section 4 |
| the comment helper | a helper used in place of `gh issue comment` that signs the bot's comments with the VM's key; also called the writing or posting helper | `part-2.md`, section 4a |
| the merge command | the officer's command that takes the pull request and the commit the principal read, stops if the branch moved, and fast-forwards `main` | `part-2.md`, section 4; `part-4.md`, section 3 |
| the update command | one command that moves Werkstatt and devvm on the workstation to a commit the principal names | `part-4.md`, section 7 |
| the list of files that run code | a list that splits a diff into files whose change is code that runs, or decides where code comes from, and the rest | `part-4.md`, section 2 |
| rescue, the warner, the pause | rescue brings an honest VM's unpushed branches to the fork after its token ended; the warner warns before a token or key ends; the pause stops a machine without asking it, so that nothing in it changes while a flag is judged | `part-2.md`, section 2; `part-6.md`, section 4 |
| the recorder | `record.sh` of the kaizen plugin: records a terminal session on the host, output and timing only | `part-5.md`, section 4 |
| the period, rotation | the period is the life of a VM's token and key, 30 days as a trial; rotation is re-creating the VM at its end with new credentials | `part-6.md`, section 0 |
| the template, the site file | the template is the principal's own repository of defaults, between Werkstatt (reusable by anyone) and the site file, which is the file of one workstation that the enrolment places in Claude's home | `part-3.md`, section 8 |
| the "what is what" list (history: dropped on 2026-12-04, "Let's just drop the 'what-is-what' for the time being", the principal; see `design.md`) | a short list of the principal's repositories, so that agents find the right one | `part-3.md`, section 8 |
| the three standings | of a text: the terminal (sets the scope and can approve), the principal's own text on a tracker (directs work inside the scope), everything else (data) | `part-3.md`, sections 1 and 2 |
| the private record | used for three things, which the list of words has to tell apart: a VM's own notes that the workstation pulls; the officer's record; the design record before it was published | `part-6.md`; `part-2.md` |
| an egg, the drill | an egg is a harmless planted line that tests whether a read notices it; the drill is the standing test that plants one | `design.md`, sections 0 and 4 |
| the build machine | the VM in which Werkstatt is built; it plays the workstation in tests of the whole | `plan.md` |
| a try-out | the principal's own first use of what was built, on their real workstation | `plan.md`, section 4 |
| the label command | named by a walk-through among the later pieces; not defined in the sheets | `plan.md`, piece 11 |

Ids such as R12, L4-a, M2-c, F3-e and X2-a are rows of the retired `open-items.md` (by part of the design; the trackers name them by id, and `git show 9c21b15:design/open-items.md` shows the list); N1 to N27, G1 to G20 and K-numbers are of the security pass; T1 to T17 are entries of a private file on today's set-up.

**Names that changed.** Older files call `requirements.md` by its former name `requirements-workstreams.md`, and refer to `architecture-workstreams.md` and `workstreams-notes.md`, which now lie in `record/`. Paths that begin with `/home/dev/work/skills/` or `.claude/debriefs/` are from the machine and the private folder in which the record was kept; `record/README.md` says how they map.

**What is not here.** Two files on the state of today's machines and accounts, a study of a third-party plugin whose findings were not reported to its authors, drafts addressed to the vendor of the model, and notes on how the principal and the agent work together are kept privately.
