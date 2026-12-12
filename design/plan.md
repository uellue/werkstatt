# The plan for building Werkstatt

Written by an agent (Claude Code) on 2026-12-02 from the brief the principal agreed in rounds 110 and 111, and from what the step back and the security pass handed to the plan (`record/debriefs/synthesis/BUILD.md`, `stepback/for-the-plan.md`, `security-pass/for-the-plan.md`). Not reviewed by a person as a text. Marks as in `design.md`: [D round: item] is the principal's decision; everything without a mark is an agent's proposal. This file changes as pieces land.

## For people

- **Stage 1, on paper:** one authoritative design in this repository (`design.md`), everything else record or background. Of it, the list of what moves to devvm is left to the devvm lane, and the skills repository is cleared in piece s3.
- **What the building rests on.** The design's structure is worked out and was walked through. Many of its lines are still an agent's proposal and not the principal's decision, the open items are on the trackers, and the pieces of the first try-out are specified at the detail they were built from, under `../openspec/changes/`. Those decisions come up in each piece's specification, which is why the principal reads the tops before agents build.
- **Stage 2, the principal's hands, about an hour:** a build machine, its tokens, a sandbox on GitHub (section 2).
- **Stage 3, by itself:** the building up to the first try-out, in three lanes (devvm, Werkstatt, skills) with a test of the whole on the build machine (sections 3 to 6).
- **Stage 4, the principal's:** the first try-out, a VM made the new way for a real piece of work [D 110: 282], while the building goes on with the pieces of the second try-out.
- **The principal's own, not waiting for the building** (section 9): a token per VM by hand; rules on `main` and `stable`; the merge with the commit named; a dated reminder for the limit on comments; the energymanager work into a VM; today's VMs off a shared checkout.

## For agents

### 1. What is given

- The design: `design.md`. The needs: `requirements.md`, `examples.md`. What is open: the trackers (`uellue-bot/werkstatt`, `uellue-bot/devvm`, `uellue-bot/skills`); `open-items.md` is retired (its note, `open-items.md`; the comparison, `record/open-items-check-2026-12-07.md`).
- The scope: "coordinated PRs against at least skills, werkstatt and devvm, and also test for real what we have been doing on paper here" (the principal, round 76).
- The building runs in one VM that holds the three checkouts and plays the workstation for the tests [D 110: 278]; the sandbox on GitHub is an organisation owned by the bot with a scratch repository that the bot forks [D 110: 280].
- An agent may merge within the bot's forks, as a way to orchestrate work, and never upstream [D 115: 294, widening D 110: 281]. The fork's `main` is left to follow upstream [D 116: 295].
- Before agents build a stage, the principal reads the short top of each of its specifications, in one message per stage [D 110: 283].
- Ceilings at list price: $400 for stage 3 up to the first try-out [D 118: 298, in place of $300, D 110: 284]. The build went over it unseen, to about $650 by 2026-12-03; from that measurement on, another $300, with a review again [D 119: 299]. On 2026-12-04 the principal raised it to $400, then "ok, make it 500 so that we don't stop prematurely": the ceiling from the stop is $500 (`../openspec/build/record.md`, "Cost"); how a ceiling is handled is section 6.
- Everything is handed over on the bot's forks. A pull request to `uellue/werkstatt` is opened by the principal, and for the design record only on their word: "No upstream PR yet I'd say" (round 86).
- Ways of working decided earlier: smaller, self-contained steps after the Linux kernel's model, tried on the next larger change [L 76: 169; D 77: 181]; once a pull request is open, append for minor fixes and rebuild clean for a major overhaul [D 78: 184], with a `*-draft` branch and a `*-clean` series of the same tree [L 77]; `Refs` and `Closes` name the tracker in full [D 79: 186]; a candidate is tried before the merge upstream [D 79: 189]; the eval suites of the kaizen plugin are a gate of its release, not of a piece [D 80: 188; D 87: 196]; a hand-over is a ready link with the draft description, posted on the fork's draft [D 53: 134].
- The terminal set-up is taken apart from the building [L 107: 272]. A second round of walk-throughs comes after the principal's own testing [D 89: 223].

### 2. Stage 2: the build machine, its tokens, the sandbox

The principal's steps. Commands of devvm are from its help text and README at `2649ab5`; the pages of GitHub and what a fine-grained token can be given are from memory and are checked at the act. The build machine is made with devvm as it is today, "For the last time" [P 111: 279]: that is why these steps still paste tokens into the VM's window, copy the workstation's git identity and install tools at their latest version, each of which the design replaces (sections 1 and 2 of `design.md`; plugins pinned by commit, D 50: 127).

| Step | Where | What |
|---|---|---|
| 1 | browser, as the bot | A free organisation for the sandbox (the name is the principal's; proposed `werkstatt-sandbox`). In it one scratch repository `sandbox` with a README. Fork it to `uellue-bot`. |
| 2 | browser, as the bot | Token A, fine-grained, owner `uellue-bot`: the repositories `uellue-bot/werkstatt`, `uellue-bot/devvm`, `uellue-bot/skills` and the fork of the sandbox; contents, issues and pull requests to read and write; 30 days. It is the build machine's token, the first token per VM made by hand. |
| 3 | browser, as the bot | Token B, fine-grained, owner the sandbox organisation: its scratch repository only; administration, contents, issues and pull requests to read and write; 30 days. It plays the principal in tests of the whole and reaches nothing else. Two tokens, since a fine-grained token has one owner of its resources (from memory). |
| 4 | workstation | A clone of `https://github.com/uellue/werkstatt`. Read the two files of its `.devvm/` before the next step: `.devvm/config.env` is sourced by devvm on the workstation, `.devvm/provision.sh` runs once in the new VM. (Until 2026-12-09 they lay on the branch `build-machine` of `uellue-bot/werkstatt`, draft pull request 11.) |
| 5 | workstation, in that checkout | If `~/.config/devvm/site.env` sets `DEVVM_MAX_VCPUS`, `DEVVM_MAX_RAM_MB` or `DEVVM_MAX_DISK_GB` below 16, 32768 and 160, `create` refuses and says which; raise it or pass a smaller size. Then `devvm create` (16 CPUs, 32 GB, 160 GB, nothing shared [D 110: 279]; `create` prints the size), and `devvm setup-dev`, which installs Claude Code, the kaizen plugin, its companions and OpenSpec. |
| 6 | in the VM (`devvm ssh`) | The Claude login. `gh auth login --with-token` with token A (`gh` is Debian's package, installed by the config; agent machines that Werkstatt enrols get GitHub's instead, since Debian's 2.46 is too old: change `distros`). `git config --global user.name` and `user.email` to the bot's. Token B into a file only the VM's user reads, `~/.config/werkstatt/sandbox-token`. |
| 7 | in the VM | `gh repo clone uellue-bot/werkstatt ~/werkstatt`, the same for `devvm` and `skills`; `gh` adds the upstream remote of a fork. `~/devvm/install.sh` links the `devvm` command from that clone; log in again so that the `libvirt` group applies. In `~/werkstatt`: `git switch design`, the branch that holds these files once it is pushed to the fork. |
| 8 | in the VM | A starting folder for sessions, apart from the checkouts [D 15, 16; D 114: 293]: `mkdir -p ~/claude-home && cd ~/claude-home`, then `cp ~/werkstatt/design/runbooks/build-machine-instructions.md CLAUDE.md` and `curl -fsSL https://raw.githubusercontent.com/uellue/skills/main/plugins/kaizen/references/standing-instructions.md >> CLAUDE.md`. Read the copied file first; it is short. It stands in for the instruction text that piece 3 places at the enrolment. `CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD` stays unset. |
| 9 | in the VM, in tmux | Start stage 3 with the command of section 11. |

Not given to the build machine: the private record; a login of the principal's; rights on `uellue/*` or `modama-rdm/*`. With both sides of the sandbox one account, a test there cannot show who merged or reviewed; such checks are named as not covered.

### 3. The order of pieces

From the walk-through "Werkstatt builds what guards it" (`record/debriefs/synthesis/walkthroughs/wt-09-werkstatt-builds-what-guards-it.md`), reordered by the security pass. "Try-out" says with which of the principal's two try-outs a piece is due.

| Piece | What | Lane; issue | Needs first | Try-out |
|---|---|---|---|---|
| d6 | `reset` and `test` say what is unpushed and ask | devvm 6 | nothing | 1 |
| d10 | the seven defects of a first use | devvm 10 | nothing | 1 |
| d2 | withdrawn as a piece [D 117: 297]: an agent machine's mark (d7) means nothing shared; what is left, `create` says what it shares before it creates, is built with d7 | devvm 2 | with d7 | 1 |
| d3 | create a VM from a Git remote: the definition from a remote the principal said yes to, the work branch apart | devvm 3 | nothing | 1 |
| d4 | SSH options devvm sets itself: no agent forwarding, no X11, no local commands | devvm 4 | nothing | 1 |
| d7 | what devvm puts into a machine (identity, Claude token, host key) and a hook for a site's enrolment | devvm 7 | its interface is agreed with piece 6 first | 1 |
| d5 | a command to copy files into and out of a VM | devvm 5 | where copies land on the workstation is looked at first | 1 |
| 0 | the review brief for a second provider: what each identity piece must hold against, and which pieces wait for that review | Werkstatt; text | nothing; first, since it says what waits | 1 |
| c | `check.sh` for this repository, with the first code: every [D] mark in `design.md` names a round; no file outside `design.md` carries the heading of a design part; the lint and tests of what is built | Werkstatt | nothing | 1 |
| g | a list of Werkstatt's own words (the "what is what" list was dropped by the principal on 2026-12-04: "Let's just drop the 'what-is-what' for the time being"); "record" and "flag" stay a proposal [D 96]. Made as `GLOSSARY.md` at the root of this repository with the domain-modeling skill of Matt Pocock's skills; `claude plugin list` on the build machine, 2026-12-02, showed `mattpocock-skills@mattpocock` 1.3.2 installed, user scope, enabled. First version written the same day from the README's table of words; not reviewed by a person. The principal's call, 2026-12-02: it is left as it is and cleaned up with the feedback of the first try-out (stage 4) | Werkstatt; text | nothing | 1 |
| r | the runbook for a new repository, with the steps the first runs missed | Werkstatt; skills 3; text | nothing | 1 |
| 1 | the list of files that run code | Werkstatt | git on a bare repository | 1 |
| 2 | the update command for the workstation, to a named commit | Werkstatt | a first install by hand | 1 |
| 3 | settings templates, the instruction text placed in Claude's home, the starter command | Werkstatt | the checks of Claude Code's setting names | 1 |
| 4 | the reading helper and its hook | Werkstatt; skills 4 | piece 3 | 1 |
| 6 | the enrolment, machine half | Werkstatt | piece 3; d7 | 1 |
| 5 | the principal's signing on the workstation, the officer's private repository, the key list's format | Werkstatt | the principal's own acts | 2 |
| 7 | the enrolment, host half, with the trial of each guard | Werkstatt | pieces 5 and 6; the key-adding token | 2 |
| 8 | the recorder's wrapper and the fetch of the private record; a recording that can be reviewed [D 106: 267] | Werkstatt | `record.sh` of the kaizen plugin | 2 |
| 9 | the watcher (the round's first group), with a start mark | Werkstatt | piece 5 with one enrolled VM; a read token; a timer | 2 |
| 10 | the merge command | Werkstatt | pieces 1 and 9; a branch from a VM enrolled by piece 7 | 2 |
| 11 | the rest: rescue, warner, the round's other groups, list and notification, comment helper, label command, the reset to the enrolment's snapshot, the pause | Werkstatt | the pieces above | later |
| s1 | `Refs owner/repo#n` and the closing by a bot in the standing instructions (186, 220); the review brief's two passes; the release's checks and the eval gate | skills | nothing | 1 |
| s2 | the ready link with the draft filled in | skills 15; werkstatt 6 | nothing | 1 |
| s3 | the branch `kaizen-0.6.2` rebuilt as a clean series; the files that moved here leave that repository | skills | the trial of the kernel's rules (181) | 1 |
| s4 | memory routed to version-controlled places | skills 12 | nothing | later |

- **Piece s3 was first meant for stage 1.** It is placed in the skills lane because it is the owed trial of the kernel's rules, with that repository's check and a review of its own, and because two machines working on one branch would collide: the machine that holds the private record leaves `kaizen-0.6.2` alone until s3 lands [D 113: 289].
- A VM enrolled by hand can never pass the merge command, so the enrolment comes before it and the building machine is rotated once. The first pull requests to Werkstatt are text only. The pieces that guard the way in are merged by the button until they exist, with `gh pr merge --rebase --match-head-commit` from now on [D 94: 234, a trial]. The watcher needs a start mark, or its first round meets weeks of honest history.
- **What ties the lanes:** devvm issue 7 is the seam between devvm and the enrolment; its interface is specified first, under one change. The nested VMs and libvirt's network on the build machine are one shared resource: tests of the whole run one at a time, behind a lock.
- **Not in the building:** the terminal set-up (`uellue-bot/werkstatt` 8 and 10, `uellue-bot/devvm` 12); root on request (devvm 8); a tool to read code in a VM (devvm 9), which gets Part 3's three questions before first use; what a VM reaches on its host (devvm 11).

### 4. The two try-outs

**The first [D 110: 282]: a VM made the new way.** Done means:

- On the build machine, from the README alone, a fresh agent makes a VM from a repository's remote with nothing shared, enrols it (machine half), starts a session with the starter command and pushes a branch to the fork. The session's instruction files are the ones the enrolment placed.
- `reset` and `test` in devvm no longer drop unpushed work without a word.
- Each piece has its tests, its review and its hallway test recorded; what could not be tested is named.
- For the principal: one page "try this" with the commands for the real workstation, the acts that are theirs (the Claude login, the token), what to watch for, and how to hand findings back.

**The second: the flow.** Key list, host half, watcher, merge command; one change from issue to merge; the first rotation, timed. Its pieces are built on the build machine while the principal tries the first.

**Tests of the whole** are the walks' scenarios, written as tests that fail first: a new repository's first set-up (`wt-10`), a change from issue to merge (`wt-01`), a rotation with unmerged work (`wt-11`).

### 5. How a piece is built

- **Who:** one orchestrating session; at most two agents at work at a time, and one piece finished (built, reviewed, merged) before the next is started, with the cost measured at each merge (the principal, 2026-12-04, after the build's second session: "not work on too much in parallel … budget can only be judged properly at specific milestones"; it was four before); one agent per issue (187); each change in a git worktree of its own.
- **Steps, in order:** the need and its examples exist, or a walk-through first; an OpenSpec change; the principal's read of the tops of a stage's specifications [D 110: 283]; tests first, then the code; the repository's `check.sh` (in this repository it comes with piece c; before each commit and push `./check.sh --fast`, in seconds, and the whole `./check.sh` after a larger change that could have side effects, before the review and once before a branch is handed over, and in CI on pull requests); a review by an agent that did not write it, with the diff, the requirements and the brief of `CODING_STANDARDS.md` of `uellue/skills`; a hallway test by a fresh agent that has only the user documentation; the clean series; the ready link.
- **OpenSpec:** one `openspec/` in this repository for the system, since most pieces cross repositories; a change whose code lies in devvm or skills is specified here, and the pull request there cites it. OpenSpec 2.1 has stores and worksets for work across repositories: read their documentation before the first such change and say which is used and why. A change is for a piece with behaviour to specify (a command, a hook, a check); not for moving files, a fix with an issue and a test, or text. The rules are those of the kaizen plugin (`references/companions.md` and `references/openspec-config.yaml` there): requirements stay in `requirements.md`; the proposal names the persona and the premises nobody confirmed; each must-example becomes a scenario that cites its ID; the hallway test comes after apply and before archive; archive is the last commit on the branch after the review approves.
- **The standing test:** the principal requires that the guards are kept checked in real use without damage when they fail [D 103: 259]. As a way to serve it, the change of each guard names one harmless input that the real flow must refuse or report, and where the outcome is noted (an agent's proposal).
- **Branches:** per change a `*-draft` branch; for the hand-over, the principal's decision of 2026-12-07 (recorded in pull request #42, not merged): the code goes upstream "as one pull request per repository from `build`, its description grouped by piece"; this replaces the earlier plan of a `*-clean` series with the same tree, at most about fifteen commits, each passing the repository's check. A change is merged into the fork's integration branch, called `build` until the scheme of names is decided (section 10); a merge there is a way to orchestrate work and says nothing about a review [D 115: 294]. The review by an agent that did not write the piece stays a step of every piece (above), and its result is recorded with the piece.
- **Trackers:** the working trackers (`uellue-bot/werkstatt`, `uellue-bot/devvm`, `uellue-bot/skills`) are the backlog. A change says `Refs uellue-bot/<repo>#n`; `Closes` only after the principal confirmed. An issue is closed once its item has landed upstream, or on the principal's request when it is firmly implemented in a draft slated for upstream (the principal, 2026-12-07: "We close once an item has landed upstream, or on request if an item is firmly implemented in a draft that is slated for upstreaming."). The tracker is the one list of what is open; `open-items.md` served the drafting and was retired the same day ("I think the map was a good tool for drafting, and IMO it is a good pattern to turn it into Issues etc once the design has settled a bit."). A step across repositories is one issue on `uellue-bot/werkstatt` that lists the linked issues and branches and the three commits at which the whole was tested.
- **Models** (a lean from list prices and the earlier passes; adjusted after the first three changes by the cost of a finished change and by what its review found):

| Work | Model |
|---|---|
| the orchestrating session; a change's proposal and design; the check of a guard | Fable 5.2, effort high; since 2026-12-04, for now, Opus 5.5 ("Let's just continue on Opus where we had Fable before. We can revisit how it went once Fable is reset", the principal) |
| code of a piece that guards (enrolment, key list, watcher, merge command, reading helper) | Opus 5.5, reviewed on Fable |
| code and text without a guard; the hallway tester; reading in bulk | Sonnet 5.5 |
| documentation lookups, scans, mechanical checks | Haiku 5.5 |
| the identity pieces, once more | another provider, from outside (round 26); its brief is piece 0 |

  A review is never by the agent that wrote the piece; for a guard, not on the same model. An agent whose request is declined by the model's safeguards says so and stops; the piece is tried once on another model of the table, then parked for the principal. Nothing is reworded to get past a refusal.

### 6. Running unattended

- **Acts approved in advance [D 111: 286]:** inside the build machine install packages, make and destroy nested VMs; push branches to the three forks and the sandbox; open and update draft pull requests on the forks; file, comment and label issues on the working trackers; merge within the bot's forks, the forks' `main` left out [D 115: 294; D 116: 295].
- **Never:** anything on `uellue/*` or `modama-rdm/*`; a forced push to a branch another agent works on; anything on the real workstation; Claude Code's messaging socket; e-mail.
- **At an act the list does not name [D 76: 172]:** reversible, reasonably safe and of a kind approved, then note it and go ahead; otherwise skip, do the rest, report. A ping to the principal carries where to look, never what to do [D 94: 239]. For the building, the note of such an act is a comment on one issue "Notes of the unattended build" on `uellue-bot/werkstatt`, written when the act is done [D 113: 290]; where such notes go in general stays "a TODO to clarify" [D 94: 238].
- **What stops a piece or the run:** a vulnerability found while testing (reported first, and the plan stops); a specification that needs a decision of the principal's that changes the approach (the other lanes go on); a request declined twice by the model's safeguards (that piece).
- **A ceiling [D 110: 284; D 113: 291]:** "we shouldn't "crash" but perhaps look how it is going -- are we wasting money or is it the cost of doing business?" How that is done was an agent's proposal, and the principal approved it ("I approve your ceiling rule"): at three quarters a review is written, with what was spent per piece and per kind of work (specification, code, review, hallway test, directing); what a finished piece cost against its estimate; what was waste (a run repeated without a change, an agent redoing another's work, a file read by many agents) and what was the cost of the work; and a proposal (go on with a named figure, change the way, or stop). The last quarter brings work in flight to a state that can be picked up; no new agent starts meanwhile. Spending beyond the ceiling needs the principal's word. With the principal at the desk the review goes into the chat; otherwise onto the fork's tracker, with a ping (part of the rule as it was put to the principal in the session's message; the collection's round 110 gives it in short).
- **Estimate for stage 3 to the first try-out:** twelve pieces at an assumed $15 to $30 each, $180 to $360; not measured for building. Cost is measured at each finished piece with `usage.py` of the kaizen plugin.

### 7. Requirements on pieces, from the security pass

Each becomes a scenario of the piece it names (`record/debriefs/synthesis/security-pass/for-the-plan.md`, section 2, with its sources).

| Piece | Requirement |
|---|---|
| The watcher | keeps the record of rebases, rebuilt histories and dropped branches itself, from outside the VMs; shows whether the patches changed |
| The watcher or the merge command | compares the tree of a `*-clean` branch with its `*-draft` branch; equal trees need no second trial |
| The merge command | takes the commit from the page that was read and stops at another head; handles a VM's branch without a working tree on the workstation, or with the user's git filters and hooks off; prints what it shows escaped |
| The enrolment | places in each VM the check that its own branch takes only commits under its own key or from upstream, with a named way for an honest commit by the principal or a second VM [D 97: 250] |
| The enrolment and the templates | the instruction text a session needs is placed in Claude's home from the trusted remote; a branch's `CLAUDE.md` does not steer a session; the check at session start says which instruction files are loaded |
| The starter command | a session gets the checkout without its skills, agents, commands and plugin keys, except in a VM that develops a plugin |
| The enrolment and the login flows | no step asks for a passphrase or password of the principal's in a VM's window [D 106: 265, a trial]; that no step has a person paste any secret into a window that showed a VM's output is the agent's wider reading |
| The rules on `main` and on branches | tried before they are relied on, including whether they stop a workflow's own token; until then every pull request's head stays on the fork |
| The reading helper and the watcher | a text a session acts on is kept as first seen, and the session says which version it read |
| The rotation and the steps after a flag | name the Claude account's list of tokens, where a VM's token is removed by hand; "its token" means both tokens |
| The pull of the private records | a limit on its size; said who reads the pulled records on the workstation, and with what |
| Unattended runs | the approvals of a mission are kept where no VM writes them; no run on a timer before its specification names what holds its budget; no `claude -p` started in a checkout |
| A ping | carries where to look and never what to do |
| The reader VM | the host limits its network to the model's address before it reads a raw recording |
| The automation PC | a key per VM that ends with the VM; the PC named in the layers as a host of devices; the account's rights stay as they are for now [D 97: 248] |
| A credential that lets the bot post on another project's tracker | held outside the VMs; given only after the principal has looked at the workflow |
| The place where a candidate is tried | preferably a VM, the principal's call [D 94: 235]; the release procedure names it |
| The public copy of the record | each push keeps its scan; the two files on today's states never go |
| The dated list on the workstation | the limit on comments, with a warning before 2027-05-26 |

### 8. Trials still owed

| Trial | Whose |
|---|---|
| the two ways to give a session the checkout without its configuration (a probe script exists on the machine that holds the private record; it is not in this repository) | the principal |
| automatic continue on a VM's token: observe, do not provoke | the principal |
| a theme for the bot's account; how often "a VM, or you" arises | the principal |
| a line-by-line read per fix in the first weeks | the principal |
| a pull request with its head on a fork, merged by a fast-forward push: marked merged, by whom | the principal |
| whether GitHub's button merges a head pushed after the page was loaded | a documentation lookup, or the principal on a scratch pull request |
| one rotation on the workstation with the Claude login, timed | the principal, with the first try-out |
| the token period of 30 days: how it feels | the principal |
| devvm on WSL for the energymanager work | the principal's laptop |
| the rehearsal of the steps after a flag, on a throwaway VM | the principal |
| one restore of the workstation's part on a second machine | the principal |
| a list of today's VMs and what each shares; the Actions settings of each repository, written into the runbook; a week of the name log of devvm's network for one VM; whether VMs on devvm's network reach each other and the workstation | the principal |
| the kernel's rules on the next larger change (piece s3) | an agent; the principal says how it felt |
| a recording replayed and read by a model; the reader VM's first trial | an agent, when the principal asks |
| the switch of a user to `stable` on a fresh install; Claude Code's first install, channel and a pinned marketplace reference | an agent |
| whether one Claude token can be told from another and revoked alone; a ruleset exported and imported | the principal's account and repository |
| a change to the watcher or devvm tried on the build machine before its merge | an agent |
| rootless Podman for a test deployment; a reset of a dev container; a read-only mount of one folder on a real host | an agent, with the piece |
| one commit with an old committer date against a key-list line with today's start | an agent, in a scratch repository |
| the count of notes per unattended run in the first month; the watcher's round on the real forks for the first weeks | the principal, with the first watcher |
| the drill of the read, and eggs for reviewing agents (`design.md`, section 4) | standing |

### 9. The principal's own acts

- **Not waiting for the building, put first by the security pass:** a token per machine, for which `werkstatt create` prints the link to GitHub's form (permissions from `runbooks/agent-account.md`), since one token per machine limits a turned VM to the forks it works on (one per repository of the VM: answer 3 on issue 27, "Yes, we should adjust that -- see how we are developing `werkstatt` already on three repos at once!"; change `w2-several-repositories`); rules on `main`, `stable` and release tags of each repository; the merge with the commit named; a dated reminder for the limit on comments (2027-05-26); the energymanager work into a VM that shares nothing with the laptop; today's VMs off a shared checkout, after devvm's piece d6.
- **In the browser, as the principal:** the officer's private repository; the key uploaded as a signing key; the look of `uellue-bot/werkstatt` issue 7.
- **On the workstation:** Werkstatt installed and moved by the update command; commit signing; the watcher's timer; a setting so that a reboot saves and restores VMs; `~/werkstatt/` made and backed up; each enrolment's host half; the first rotation, timed.

### 10. What moves between repositories, and what is decided with a piece

- **Here already:** the requirements, five research files, five walk-throughs, the acceptance examples E52 to E66, three stakeholders, the runbook for an agent's account. Their copies in `uellue/skills` leave with piece s3.
- **To devvm (210, "same with devvm"), to be listed by the devvm lane:** the enrolment of an agent account was planned as `devvm setup-bot` (examples E52 to E57); the principal's answer 3 R of `../openspec/stage-3-answers.md`: "No `devvm setup-bot` now. The enrolment is Werkstatt's, behind a hook of devvm". It is built as `werkstatt init`, `create` and `add`; whatever of the runbook becomes a command is still to be listed.
- **Stays with the kaizen plugin:** the review brief, the standing instructions, the release procedure, the ledger.
- **Decided in the change of the piece that needs it, and put to the principal there:** who owns what a VM gets, devvm's `setup-dev` or Werkstatt's enrolment, and whether a base image holds the pins (the principal's lean: the template moves to Werkstatt); the order of the move of today's VMs; how `<vm>/…`, `*-draft`, `*-clean`, the integration branch and a successor VM fit one scheme of names; the specification of unattended runs and what pays for them; a glossary of Werkstatt's own words.

### 11. To start stage 3

On the build machine, in tmux, as one command (single quotes, so that the shell leaves `$300` alone; the prompt stands before `--add-dir`, which takes several folders):

```
cd ~/claude-home && claude 'Read ~/werkstatt/design/README.md, ~/werkstatt/design/plan.md and ~/werkstatt/design/design.md. Carry out stage 3 of the plan: set up the three checkouts and devvm on this machine, then write the specifications of the pieces of the first try-out and put their tops to me in one message before anything is built. The ceiling is $300 at list price.' --add-dir ~/werkstatt ~/devvm ~/skills
```

The session starts in a folder of its own and not in a checkout [D 114: 293], as the design has it for every agent machine (`design.md`, section 1). What that changes, from the principal's probes of rounds 99 and 100: an added checkout's `CLAUDE.md` is not loaded, nor its Claude Code hooks and MCP servers; its skills, agents and commands are still listed. So the instructions come from `~/claude-home/CLAUDE.md` (step 8), which tells a session to read a repository's `CLAUDE.md` before working there. Not the home folder itself: the starting folder is the session's project, and the home folder holds the user's settings, gh's token store and the sandbox token.

Before it is started, the principal reads this file's sections 5 and 6 or has them summarised, as with the two files of step 4: the session that runs unattended takes its rules from here.

Its first steps: check the machine against section 2 (the three forks, token A, the sandbox token, devvm installed from `~/devvm`, a nested VM made and destroyed); `openspec init` in `~/werkstatt` with the plugin's rules; an integration branch `build` on each fork; the tests of the whole as failing scenarios; then the specifications.

### 12. Not checked

- The estimates for building were assumptions; the pieces of the first try-out have been built, and what they cost is measured in `../openspec/build/record.md` ("Cost").
- History: before the build, no VM had been made from `.devvm/` of the branch `build-machine` (now the repository's own `.devvm/`) and the steps of section 2 were read against devvm's help text and README, not run. The build machine has since been made and the pieces built on it.
- No page of GitHub was looked at for section 2: whether an organisation has to allow fine-grained tokens first, and which rights a token needs to fork.
- OpenSpec's stores and worksets were seen in `openspec --help` only.
- Starting a session from a folder of its own with the checkouts added was probed with the smallest model (rounds 99 and 100), never used for real work; the stage 3 session is its first real use. What the skills repository's Claude Code hooks did, and what is missing without them, was not looked at.
- The piece numbers in the retired `open-items.md` were two agents' placement; the row-by-row comparison of 2026-12-07 is in `record/open-items-check-2026-12-07.md`.
- The order of pieces was checked against the step back's and the security pass's lists, not against the walk-through it comes from.
