# Demand and requirements: directing parallel workstreams (Werkstatt)

**How this file is built up (2026-12-02).** It is Werkstatt's requirements document and is edited in place. Sections 1 and 2 are the document of 2026-11-24, written in the repository of the kaizen plugin under the name `design/requirements-workstreams.md` (topic "ledger 326" of that plugin's ledger) and unchanged here; paths in them that begin with `design/` are of that repository, and its walk-throughs and research files lie in `walkthroughs/` and `research/` here. Section 3 lists what the principal required since then, in their own words with the round of the collection (`record/debriefs/fmea-collection.md`), sorted by the section of the form it belongs to; an agent extracted it from the 111 rounds, and it is not yet worked into the text of sections 1 and 2. Where section 3 and an earlier section disagree, section 3 is the later word. Section 4 is the topic of an agent's own account on a fork, from the same repository's requirements; section 5, added on 2026-12-08, is the part about Werkstatt of the topic of an adversarial walk-through for security, from there too. Not reviewed by a person in this form.

## The document of 2026-11-24

Author: the agent (Claude Opus 5.5). Principal: the principal of `design/requirements.md`. Date: 2026-11-24. Interviewed: the principal in the chat, starting from the record (uellue-bot/skills#3 points 13 to 20, #6 option 3; ledger 308 and topic ledger 324 in `design/requirements.md`; the prior-art survey of 2026-11-24, `design/research/multi-agent-prior-art.md`); sections 2.1 to 2.12 from the walk-throughs of 2026-11-24 in `design/walkthroughs/` (`principal-day-managing-agents.md`, A1 to A17 and W1 to W6; `principal-day-managing-agents-could-be.md`, needs N1 to N46; `libertem-maintainer-release.md`; `libertem-maintainer-maintenance.md`) and the comparison `design/research/workstreams-mapping.md`.
Markers per item: [answered] said or confirmed by the principal; [record] taken from the source named, not yet confirmed; [assumed] proposed by the author; [unknown] listed in 2.2 with what would resolve it; [deferred] listed under open questions with stage and owner.

Where it lives: a file of its own in this repository while the requirements and a coarse architecture are worked out; moved as a whole to where the result belongs (a tool of its own, devvm, the plugin) once that is known (principal, 2026-11-24: "we can also transfer to the right place once we know requirements and coarse architecture").

How to read this and the related records (principal, 2026-11-24): "nothing here nor there is 'the law'. we are drafting things and challenging and changing our minds until it 'feel right'. Then we try sth, learn and adapt." Earlier decisions (in `uellue/modama`, branch `crawler`, `python/crawler/design/working-with-agents.md` and `working-with-agents-routing.md`, 2026-11-16) are inputs, not constraints; where today's answers differ, they are compared, not overruled.

Terms: `GLOSSARY.md`; "workstream" chosen 2026-11-24 over "thread", which the record below still quotes.

## 1. Demand

### 1.1 Problem and context
- [answered] This is the swarm that topic ledger 324 deferred ("the principal will direct a swarm of agents later"); agents working on someone else's project (public tracker #18) come once our own projects are under control (principal, 2026-11-24).
- [record] One chat holds several ideas at once; in energymanager six workstreams ran in one sitting of about 2.5 hours (HTTPS, alerts, a collector, issues, a hook, a browser install), and in one day a watcher, four research agents, two manual readings, seven photo readers, a build with review, a deploy and a walk-through ran side by side (uellue-bot/skills#3, points 13 and 17).
- [record] What slipped between workstreams: an approval given for text never shown (13); code deployed before its review (14); the $20 cost ceiling passed before it was reported (15); decisions spread over queued chat messages, issue comments and the debrief, with no list of what is open where (16).
- [record] Every finished agent's report lands in the main context, and the questions of different workstreams share one numbering (17); separate sessions on one checkout get in each other's way (18); an issue watcher stopped every 30 minutes and was restarted seven times, each a full-context turn (20).
- [record] On a day with many parallel agents in another project, open items scrolled out of sight ("What else is open? It just scrolls out of sight so quickly here"); answers on an open-items page were missed, sub-agents' numbers collided, done work showed as running (ledger 308).
- [record] The agent lost the larger plan while working on the current step: a walk-through started in the wrong project phase (uellue-bot/skills#6).
- [answered] All of the above belong to the problem (principal, 2026-11-24). The watcher restarts were "the least of the problems. But still good to have sth that picks up new comments etc reliably."
- [answered] Not yet covered, and possibly not the whole problem either (principal, 2026-11-24):
  - Collaborating with other people, and with agents that are not ours.
  - Telling what is important for the principal to review and what is not: in earlier workstreams, trying a quick prototype worked better than reviewing a spec, and a hallway test brought up much that a review of the spec would not have.
  - Enrolling everything on a host and in a VM or devcontainer: forks, clones, keys, logins, shared folders, dependencies.
  - Enrolling a larger existing project such as `LiberTEM/LiberTEM`, and taking over routine maintenance: fixing CI, resolving issues from upstream changes, the conda-forge work after a release, the release itself (LiberTEM's checklist, `docs/source/releasing.rst`: "I think a lot of that can be automated these days").
  - Contention and interference between agents and workstreams, for example one running a benchmark while another runs a test suite. [record] Seen so far: sessions sharing a checkout (uellue-bot/skills#3 point 18), shared state on a deployment host (same point); worktrees do not separate ports or databases (survey).

### 1.2 Current solutions
- [record] Today: one chat per project with sub-agents and Monitor watchers; the bot's fork as working tracker, one issue per topic; an author-labelling wrapper and guard hook so that only the principal's text on GitHub counts (energymanager; uellue-bot/skills#4); devvm VMs for isolation; the kaizen ledger and numbered items in the chat.
- [record] Closest prior art to the whole setup: Quarterdeck, a Claude Code plugin (background "goals" started by a schedule or a cheap watch, actions off, propose or auto, a "Needs you" pane and phone pushes, issue text read as untrusted); agy-hq (a local event queue with leases, hash-bound approvals). Both from the Reddit post on the always-on guide, pasted by the principal 2026-11-24 (`design/research/multi-agent-prior-art.md`).
- [answered] Quarterdeck is relevant prior art and a source of new questions, not a reference design, for now: first refine our own workflows and requirements (principal, 2026-11-24). Its fit against this setup is in the survey's last section.
- [record] Prior art (survey 2026-11-24, `design/research/multi-agent-prior-art.md`, key quotes spot-checked): orchestrators that give each agent a worktree or container (Gas Town with Beads, Claude Squad, Conductor, Sculptor, container-use, Sandcastle); trackers as work queues with the human as owner and the agent as delegate (GitHub Copilot coding agent, Agent HQ, Linear agents, OpenHands); Claude Code's agent view (a "needs input" queue across background sessions), agent teams (experimental), cross-session messaging, worktrees, scheduled tasks; Anthropic's always-on agent primitives (event inbox, timers, memory, permissions, outbox; an approval ends a run and comes back as an event). Not found: a ceiling on spend across sessions; a bot account as identity for Claude Code's cloud sessions; messaging between VMs without Remote Control.

### 1.3 Benefits
- [answered] The limit today is the principal's attention: two sessions fed at once, more needs task switching, which is "hard and costly"; e-mail and meetings compete for the same attention (`design/walkthroughs/principal-day-managing-agents.md`, A6). So the benefit sought is more work done per unit of the principal's attention, not more agents.
- [answered] Figures: "I have too many. I think the total may be around 15-20 across maybe 10 projects or so -- I need to reduce, delegate, streamline, batch-process, automate to reduce task switching" (principal, 2026-11-24). So the aim is fewer switches for the same 15 to 20 workstreams, not more workstreams.

### 1.4 Users
- [record] The manager (`design/stakeholders.md`), here the principal, directing several projects (skills, energymanager, devvm, modama) through the bot account; the coding agents and sub-agents doing the work.
- [answered] Users: the principal first, then a modama colleague who knows devvm (as in topic ledger 324's walk-through); nobody beyond that for now (principal, 2026-11-24).
- [answered] The principal's day as it is now, with what annoys them (A1 to A17) and what works well (W1 to W6): `design/walkthroughs/principal-day-managing-agents.md`.
- [record] A second persona of the principal's: the LiberTEM maintainer (`design/stakeholders.md`), working with co-maintainers, outside contributors and conda-forge's bots, who see what the agents post (`design/walkthroughs/libertem-maintainer-release.md`, `libertem-maintainer-maintenance.md`).
- [answered] Affected, not users: LiberTEM's co-maintainers and contributors, who see what the agents post, and anyone whose machine or CI an agent's heavy runs share (N46) (principal, 2026-11-24).

## 2. Requirements

Needs are cited by number: N1 to N48 in `design/walkthroughs/principal-day-managing-agents-could-be.md`, A and W in `principal-day-managing-agents.md`; the walks keep the full wording. They are needs, not a design: how each is met is decided with the coarse architecture.

### 2.1 Use scenarios

Main, daily, the principal as manager:

**U1 Evening missions and the morning check-in** (could-be walk, step 1; as-is steps 1, 2, 11)
1. [answered] Before leaving: which projects have candidates for missions, proposals to adjust or approve, what blocks which workstream (N1).
2. [answered] Spare capacity goes to work without big consequences and without approval: research, tests, options, preparing a pending release (N7; where results go: 2.7, N7 amended; limits: 2.11, N8).
3. [answered] Results come in baby steps: "I wouldn't like to be greeted with a 100 files, 10k lines PR from a background job." (N9)
4. [answered] In the morning: one list of all workstreams across machines and VMs, each named by what it is about, with its state, a recap of the night and what is wanted from the principal (N2), reached without "SSH and screen juggling" (N4); "quick and easy is the requirement", the place is a detail (N6).
5. [answered] The check-in: "check in, understand the state, unlock things for maybe 30 min, dump ideas, and then leave things running" (N5); a notification only for a small unlock, "not if it turns into 1 h Q&A" (N3).
6. [answered] Open work, worktrees and changes bubble up, also as candidates to drop (N39; 2.10). [unknown] How the principal knows at the end of the day what is still open (as-is walk, "Not told yet"); N1 and N39 answer part.

**U2 Dropping an idea or someone's input** (step 2; A5, A10), any time
1. [answered] Dropped in seconds, from wherever, without choosing a project or session first (N10).
2. [answered] The agent proposes where it belongs, the principal confirms or corrects in a word, it is filed in a fitting form (N11); an idea with no fitting workstream still gets a place (N12).
3. [answered] No immediate polling: it moves down a pipeline "for as long as it can within the rules", prepared with research and questions, and "pops up" in the right workstream (N15); a short routing confirmation, whose form is only an example (N16).
4. [answered] Colleagues are not senders into the principal's pipeline: they keep their own, and it reaches the principal as an issue they are CC'd in (N13).

**U3 Working through the day across workstreams** (step 3; A1, A2, A6, A7, A13)
1. [answered] At most two workstreams talk to the principal at a time; the others wait in the queue of N3, "only the order is fine" (N17; the tension with a limit on what is produced: 2.2, N28).
2. [answered] Switching into a workstream shows a short recap: what it is, where it stands, what is asked (N18).
3. [answered] A workstream is reached without knowing its machine, VM or container (N19); its files open in a native tool the same way (N22); text to take elsewhere copies cleanly (N21).

**U4 Trying out and reviewing** (step 4; A11, A12, A14, W1 to W4)
1. [assumed] While the principal tries a prototype, what they see and do reaches the agent without copy and paste, shared by their choice per moment (N23; proposed, not contradicted).
2. [assumed] Pause, mark a spot, comment; the comment reaches the agent tied to the spot (N24; proposed, not contradicted).
3. [answered] Any artifact (HTML, graphics, notebooks) reviewed with comments anchored in place, "inspiration are inline comments in code review" (N26); code stays on GitHub and GitLab (W4).
4. [answered] Every result handed to the principal had an independent review first, specs too (N30; 2.7).

**U5 Approving** (step 5; A16)
1. [answered] One prepared decision, answered in a word, bound to exactly that act (N40); logged, standing approvals revocable (N42); where it happens matters less than proof it was the principal (N41); beyond minor acts in the chat until the security analysis (N43). Details: 2.11.

Periodic, the principal as the LiberTEM maintainer:

**U6 A LiberTEM release** (`libertem-maintainer-release.md`; the checklist in `docs/source/releasing.rst`)
1. [answered] Started by "someone", often offline; an agent may propose it as part of maintenance.
2. [answered] Step 0: the agent does small pull requests for review (deprecations, dependencies, link check, change log draft), runs and reports the full CI, and prepares what the maintainers decide, with open issues and pull requests sorted into proposed resolutions and "for review" (E60).
3. [assumed] Step 1: the maintainer tags and pushes; an agent checks what it reaches without new credentials.
4. [answered] Step 2: every box, every release, by agents ("literally 'tick all the boxes'"): the full suite on the VM, CUDA in a devcontainer, Windows arranged, the GUI QA as a hallway test, the five related packages as a deterministic CI job the agents build and maintain; the maintainer spot-checks what is flagged (E58).
5. [assumed] Steps 3 and 4: the agent drafts the release notes, the announcement and the post-release pull request; the maintainer pushes the tag, publishes, sends the mail, enters the publication database.
6. [assumed] E58 and E60 in `design/examples.md` (priorities the agent's lean).

**U7 LiberTEM between releases** (`libertem-maintainer-maintenance.md`)
1. [answered] Dependency and feedstock pull requests across all repositories: now an agent fixes what fails in a small pull request of its own and offers the green, requirements-only ones as one batch; later a standing approval per repository, merged by the agent, shown in the morning recap. conda-forge's bots are treated like a colleague.
2. [answered] New issues: a safety check before touching anything from a report (N44); a labelled bot reply where it adds value, such as "reproduced". [assumed] Read within a day or two.
3. [answered] Breakage found before someone trips over it (N45); heavy runs only where expected (N46).

Periodic, the whole network:

**U8 The network learns** (N32, N36)
1. [answered] An agent raises an "exception" to a collector, which groups it into the debrief and interrupts the principal only for what blocks a workstream now; sub-agents may push back against the agent that controls them (N32).
2. [answered] Lessons become checks, rules or skills that load by themselves (N36).

Optional, not walked: [answered] a modama colleague who knows devvm works the same way (1.4, N14); [deferred] other people's projects (public tracker #18).

Acceptance examples: E58, E60 to E66 in `design/examples.md`.

### 2.2 Demand uncertainties
- [unknown] Whether ordering who talks (N17) is enough, or a limit on what is produced, sized to review capacity, is needed too (`workstreams-mapping.md`, tension at N17; O6 of 2026-11-16); N28 makes it a setting per manager. Resolves: trying it, measured as in N32.
- [unknown] Baselines for the principal's minutes per merged change and decisions asked per day (N32): none measured. Resolves: a first measurement before the first change.
- [unknown] How the principal knows at the end of the day what is still open (U1.6). Resolves: the next round with the principal.
- [unknown] Whether LiberTEM's repositories count as "spaces that we control" (N7 amended), where bot replies (U7.2) may be posted directly. Resolves: the principal with the co-maintainers.
- [unknown] Whether a "clean" environment, such as a GUI in a remote desktop session, can replace reviewing what leaves the screen (N25). Resolves: the security analysis.
- [unknown] Who else adopts the tooling, and with which work styles (N14). Resolves: the modama colleague's first try.
- [record] The Claude Code features the prior art points to are moving: agent view "is in research preview", agent teams are experimental (`multi-agent-prior-art.md`). Checked 2026-11-24 with `claude-code-guide`: `design/research/claude-code-features.md` (agent view still a research preview, agent teams still experimental); the needs set against it and other existing tools in `design/research/workstreams-tools.md`.
- [deferred] What the Team plan allows (2.9); the security analysis (2.11); where things live (N29, 2.8).

### 2.3 Interfaces with existing systems
- [answered] Existing tools wherever possible, linked together "in a smart way. Not cook a whole lot of code." (N47; principal, 2026-11-24). It applies to every section: the architecture starts from what exists (Claude Code's own features, GitHub, gh, devvm, Quarterdeck-like plugins) and names each piece of code of our own with the reason no tool does it, and that claim is challenged by an adversarial fresh agent before the code is written (principal, 2026-11-24).
- [record] GitHub, outside our control: the working tracker and the public tracker, the principal's repositories, organisations' repositories (`LiberTEM/LiberTEM`, `conda-forge/libertem-feedstock`, upstream projects such as `hyperspy/rosettasciio`); issues, pull requests, labels, Actions, dependabot; the bot account as identity, with only the principal's text counting (1.2). GitLab too for review [answered] (W4).
- [record] CI beyond GitHub: Azure DevOps for the full pipeline, a dedicated CI machine for heavy runs, LiberTEM's VM, a devcontainer for CUDA, Windows on request (release walk; N46).
- [record] Release targets, outside our control: PyPI, ghcr.io, Zenodo, conda-forge and its bots, the institute's publication database, the announcement mail; failures seen were "upstream services misbehaving or not being available" and errors swallowed (release walk, principal).
- [answered] The ER-C data management system holds LiberTEM's test files (release walk).
- [answered] Credentials through existing tools and infrastructure, "e.g. gh handling the GitHub token, not Claude"; the model that works is the Firefox password manager (N20; 2.11).
- [record] Claude Code and Anthropic, outside our control: sessions and background features, the 5-hour and weekly usage limits (N8), the Team plan (2.9).
- [answered] Input arrives by e-mail, group chats and meetings (A6, A10); colleagues' own pipelines reach the principal as issues (N13). [record] Important approvals with colleagues go through the institute's digital workflows (as-is step 10).
- [answered] Private deployments (modama, the crawler): one idea is an agent inside, working with models approved for private data such as blablador, reporting sanitised results out (N27); related: MA2, O28, O29 in `uellue/modama`, branch `crawler`.
- [answered] An overview of what exists, possibly generated from devcontainer and devvm files, `requirements.txt` and the like (N38; 2.7).
- [answered] Stand-ins: a dedicated space where background results are tried before they are posted (N7 amended); a filtered copy or a recreated scenario for private data (N27).

### 2.4 Operating conditions
- [answered] Two machines, each with several devcontainers and VMs; sessions in `screen`; reached from the home laptop and the work machine (as-is steps 2 and 5).
- [answered] One writer per area, many readers and reviewers, with workspaces added as needed so that parallel work does not interfere (N33; 1.1, contention).
- [answered] A fresh session per area or task, its state in a notes file (N34).
- [answered] Heavy runs only where they are expected, such as the dedicated CI machine; failed runs not retried in a loop (N46; 2.11); no "excessive resource use" that interferes with normal work (N8).
- [unknown] Network, mounts, permissions and the account each session runs as; whether the machines reach each other. Resolves: the architecture step, from devvm's record.

### 2.5 Availability and reliability
- [answered] New comments and events are picked up reliably (1.1, the watcher).
- [answered] The principal's limits and settings hold for every agent at every point of a session, also after a context summary; a check enforces them where it can (N31; 2.11).
- [answered] How a wrong result is noticed: the independent review (N30), scheduled runs against the newest dependencies (N45), exceptions raised to a collector (N32).
- [deferred] A check that every release asset and step exists, catching what the scripts swallowed: "nice, but less important for now" (release walk, options for later).
- [answered] Nothing mission-critical depends on it: when it is down, work falls back to today's chats. "yes for now -- we test iteratively and see how it goes" (principal, 2026-11-24).

### 2.6 Performance
- [answered] 15 to 20 workstreams across about 10 projects; the aim is fewer switches, not more workstreams (1.3).
- [answered] Two workstreams in active talk at a time (A6, N17); a check-in of about 30 minutes (N5); an idea dropped in seconds (N10).
- [answered] Results small and reviewable, not "100 files, 10k lines" (N9).
- [answered] Usage limits (5-hour, weekly) are not burnt on background work (N8); tokens "were rarely the limit in practice, except when cooking skills" (N30), yet unused tokens at night bring "a form of FOMO" (A17). [record] Default cost ceiling $20 at list price per stretch (standing instructions); passed once before it was reported (1.1).
- [answered] How much goes to the manager, and at what size, is a setting per manager (N28; 2.7).
- [unknown] Figures for N32's measures; how fast a notification must arrive (N3). Resolves: the first measurement (2.2).

### 2.7 Testing, installation and service
- [answered] An independent review before the principal's look, specs included, with a different model where it saves the principal's attention (N30); a reuse check is part of it, "a project in itself" (N37; where it lives: 2.8).
- [answered] Settings per manager (how much detail, what they review) reach every agent working for that manager: "Some *.md file in today's world probably?" (N28).
- [answered] Agents and people know what exists across projects, without duplicating the requirements files (N38).
- [answered] Background results are tried first in a dedicated space, then forwarded by the principal, and only later posted directly in spaces we control (N7 amended).
- [answered] GUIs are tried by hallway test, as a colleague's across several VMs for the modama ingest client, which "works extremely well" (release walk).
- [answered] Diagnostics end in a debrief (N32); lessons become checks (N36); housekeeping (N39, 2.10).
- [answered] Operated by the principal, with Claude, "yes for now. Other colleagues will likely run their own instances, 'command chains'" (principal, 2026-11-24; N14).
- [answered] The recommended setup from the security analysis (2.11), whatever it turns out to be, is the default in the kaizen skills, Werkstatt and devvm, and works smoothly there (principal, 2026-11-30): "designed to work super smoothly and by default in the recommended scheme that we are cooking up here". Backwards compatible where possible: the same commands, such as `devvm setup-dev`, keep working "without extra complication, just set things up in a better way", with a migration path for existing VMs, repositories and setups.

### 2.8 Portability and distribution
- [answered] Reusable tooling, so that others work in a compatible way, allowing for other work styles (N14).
- [answered] Runs wherever the workstreams run (2.4); where the principal checks in is a detail (N6).
- [deferred] Where things live: not "a monstrous monorepo", but "a meaningful structure that fosters development, testing, maintenance, collaboration and reuse"; the routing of 2026-11-16 (R1 to R16) is reopened; the reuse check and its prior-art library go with it (N29, N37).

### 2.9 Jurisdictions
- [record] Terms that govern unattended runs (read 2026-11-24 through WebFetch, which renders pages with a small model; not compared character by character):
  - Claude Code docs, "Legal and compliance" (code.claude.com/docs/en/legal-and-compliance): the Consumer Terms apply "for Free, Pro, Max, and Ultra users", the Commercial Terms "for Team, Enterprise, and Claude API users"; "Advertised usage limits for Pro, Max, and Ultra plans assume ordinary, individual usage of Claude Code and the Agent SDK"; OAuth sign-in "is designed to support ordinary use of Claude Code and other native Anthropic applications"; developers building products, including with the Agent SDK, "should use API key authentication"; nothing prevents "an end user from signing in to the unmodified Claude Code binary with their own Claude subscription".
  - Consumer Terms (anthropic.com/legal/consumer-terms, effective 2025-10-08), section 3, a prohibited use: "Except when you are accessing our Services via an Anthropic API Key or where we otherwise explicitly permit it, to access the Services through automated or non-human means, whether through a bot, script, or otherwise"; section 2: "You may not share your Account login information … or make your Account available to anyone else."
  - [assumed] Reading, for a consumer plan: Claude Code's own background features (background sessions, `/loop`, scheduled tasks, Remote Control) are Anthropic's product and count as permitted; a script outside Claude Code that drives it on a subscription login is the grey zone; sharing one login between people, or running other people's work on it (public tracker #18), is excluded. Not legal advice; the Usage Policy itself was not read.
- [answered] The VMs' Claude login is on an ER-C Team plan (principal, 2026-11-24), so the Commercial Terms apply, not the Consumer Terms above.
- [record] Commercial Terms (anthropic.com/legal/commercial-terms, effective 2025-06-17, read the same way): no restriction on automated or non-human access found; D.5: "Customer is responsible for all activity under its account"; D.3: "It is Customer's responsibility to evaluate whether Outputs are appropriate for Customer's use case." The docs' sentence on "ordinary, individual usage" names Pro, Max and Ultra, not Team.
- [deferred] What the ER-C Team plan's admins allow or limit (seat usage limits, extra usage, features such as Remote Control or cloud sessions turned off): asked of the plan's admin once the design names the features it needs (principal, 2026-11-24).
- [answered] Private user data of modama and the crawler is not shown to the agent: a filtering or anonymisation stage, or the scenario recreated in a test environment (A15, N27); the principal decides as "sort of the steward … on behalf of the users and the institute", conferring with leadership and colleagues (N27).
- [answered] Screen content is not sent "unfiltered to Anthropic" (A12, N25).
- [answered] LiberTEM's test files are not public "because of sometimes muddy licensing, but uncritical to send to Anthropic servers" (release walk).

### 2.10 Lifetime and decommissioning
- [answered] Dropping work is a valid choice: open work, worktrees, ledgers and issues bubble up as candidates, to "avoid endless sprawl", while some may "lie around for a bit until the right moment" (N39).
- [answered] Sessions are wound down cleanly and restarted, so nothing gets lost (N34).
- [answered] Standing approvals stay until revoked and are reviewed during housekeeping (N42).
- [unknown] How long the tooling must live, and what happens to its records when it is replaced: not asked. Resolves: the principal, after the coarse architecture.

### 2.11 Safety and risks
- [answered] Never without the principal (N8): burning tokens needed elsewhere (weekly or 5-hour limits); bothering third parties or noise ("don't spam my inbox, please!"); excessive resource use; acts with real-world impact that is hard to undo (deploy, release, merge other than mechanical updates, and those only "tested well and hardened, and specifically 'perma-approved' for a repo").
- [answered] These limits are enforced outside the agent where a check can do it (N31).
- [answered] Approvals bound to the exact act and asked again when it changes (N40); proof that it was the principal, GitHub for minor acts once a security analysis holds, for major ones later (N41); a log and revocable standing approvals (N42); the chat until then (N43).
- [answered] Credentials: an inventory and fewer of them, handled by existing tools, not our code: "we better get that one right!" (N20); a credential manager for what only the principal controls kept apart from an "authorized officer" for four-eye access among agents, both hardened (N20 refined).
- [answered] One accountable person per agent; bots never speak as a person (N35).
- [answered] Before running commands, downloading or opening a file from someone's report, a check of what could happen; a way to compromise a system through the project is a finding of its own, reported to the principal first (N44; hyperspy/rosettasciio#457).
- [answered] Someone affected can stop another person's agent without revoking its access (N46).
- [answered] What the agent may see is set per project (N27, 2.9); a sanitised report from inside a deployment gets a check of its own (N27 amended); nothing from the screen leaves unseen (N25).
- [record] Slips seen so far: an approval for text never shown, a deploy before its review, the cost ceiling passed (1.1). Issue text as a route for prompt injection (survey, Codex cloud); Quarterdeck's trust by `author_association` would count the bot's own text on its fork (survey).
- [answered] Two kinds of limit (principal, 2026-11-26; `GLOSSARY.md`): a barrier sits where no session it restricts can change it; a safeguard is a check within the agent's reach that catches slips. "We need barriers and limited scopes." (2026-11-25)
- [answered] Must not happen, and behind a barrier, "not only safeguard" (principal, 2026-11-26): "an agent deep in a VM taking control of other agents outside of that VM or changing settings outside of that VM directly". The paths that are allowed: "Changing e.g. hooks is OK if they reach others through the usual PR, review, merge workflow into my own fork. It is OK if agents collaborating through uellue-bot receive changed content e.g. by working on a shared branch on uellue-bot. However, if they work on different branches the change should go through my repo first, not directly rebasing, unless specifically instructed to pick up the change from another branch (scenario: discovering and fixing a hole/issue in such hooks). As a safeguard, the receiving agent should review that change if it looks plausible, aligned and benign." "My own fork" and "my repo" are the principal's repository, such as `uellue/skills` (confirmed the same day).
- [answered] Everything that comes in gets a quick check, which widens N44 (principal, 2026-11-26): "any pull, comment, website, command, ... -- anything coming in -- should get a safeguard quick check if it is plausible and aligned with the mission. Like humans do": a reasonable employee does not carry out an absurd order just because the manager gave it. Named as unwanted: "anything like prompt injection, pulling in a bitcoin miner or trojan, exfiltrating stuff" to implausible domains, "instructions to try escaping from a sandbox, running code that cannot be reviewed such as the dreadful curl | bash pattern, unless it is from a 'known good' domain such as Docker etc, changing things that may e.g. hand over control to a different entity ('sudo mode stuff'). These are reserved for the manager resp. principal to do themselves, not through bots." "These" are the acts that hand over control (confirmed the same day): "'Hot, dangerous, but legitimate' is the principal's personal job. It can also grant control."
- [answered] All access flows from what the principal unlocks (principal, 2026-11-26): "All access 'flows' from some keys / secrets / ... that only the manager / principal / owner / ... (let's refine a bit who is who later) unlocks, with a well defined time window (can be sth like 'until the session ends, until the VM is destroyed') and scope. I can e.g. revoke the token on GitHub or Claude, remove the allowed key or stop the agent, and that pulls the plug." The example given: an SSH key that the principal unlocks for one session, without which the agent cannot reach the machine it deploys to. [deferred] Who is who among manager, principal and owner here.
- [answered] The agent in the VM holds only what the work inside the VM needs (principal, 2026-11-26): "that points towards the agent in the VM actually not holding any keys / powers beyond what is strictly necessary to get the job done inside the VM." Because: "If agents can change their own settings, they can always also turn off any of their safeguards." The option named for it: "Stuff like pushing to GitHub should go to a sort of 'wrapper' around the VM, controlled by the authorized officer, that inspects a change and then pushes with the token they own."
- [answered] Nothing cascades (principal, 2026-11-26): "agents generally can act very, very quickly and intelligently. That means if a hostile entity gains control of an agent, they can use that to cause damage and to spread at incredible speed and much, much better than what current malware payloads can do. We need to make sure sth like this cannot cascade. That also includes an agent starting a bunch of instances of itself across systems that then continue their work. We need to make sure that any step that widens the reach of an agent has a slow human and/or a somewhat hardened reviewing agent in the loop, as far as possible."
- [deferred] Between the VMs that share the bot account there is no barrier today: every VM's token writes to all of the bot's repositories. "whithin uellue-bot we are a bit 'promiscious'. Let's keep that in mind. Possibly a job for the 'authorized officer' role to four eye review each push if it looks legit. A token per VM can work if e.g. the 'authorized officer' can mint such tokens on request. Otherwise it adds churn for humans." (principal, 2026-11-26)
- [answered] The check is tuned, not maximal (principal, 2026-11-26): "We should refine what is legitimate and what not, and dial back on false positives without compromising the real threats."
- [answered] Trust goes by source (principal, 2026-11-26): "OK to pick up a helpful suggestion from a kind stranger in a discussion (like 'this could be investigated with perf like this and this `perf ...`'. Here, the agent must not just run that command, but take it as a suggestion, research what these options do, and then construct their own comand based on perf documentation and the objective." And: "an architecture change would come in as a suggestion if it comes from a stranger, and only the principals of a project can give the green light to start applying it."
- [answered] A folder shared with the host (principal, 2026-11-26): "The agent should always inform their manager that e.g. modifying git hooks in the VM can trick the host to run arbitrary code when sth like this is set up (devvm, devcontainer config, enrolling an agent in such a VM). As a safeguard, the agent should inform / ask when a change touches such portions that can leak out to the host in not obvious ways. But of course we want to be working on hooks, add e.g. a ruff check to pre-commit etc -- if it is common and benign looking, I think we should not prompt (avoid noise and desensitation)."
- [record] What Claude Code's own safeguards cover of this list: "I guess there are already safeguards in Claude for that? We should compare what they do and don't cover." (principal, 2026-11-26). The comparison from the documentation is `design/research/claude-code-features.md`, section 13: auto mode's classifier covers most of the list as a safeguard; who is a stranger on GitHub, changes that reach a host, and a list of known good sources are not covered.
- [answered] What should keep working: moving files and screenshots between the principal's devices and a session (N21). Of Remote Control: "it is just so, so convenient to upload a file, screenshot etc this way. I'd like to find a way to use it with manageable risk. Always a trade-off: The safest systems are the ones that don't exist, followed by the ones that are switched off / deenergized and in storage. However, that would have us living as troglodytes, which is arguably more risky than our life today." (principal, 2026-11-27). So a barrier is weighed against what it costs in daily use, and "switch it off" is not an answer by itself.
- [deferred] Where agents add security: a quick look at code that is not known good, before it runs. "agents are much, much faster at reviewing code than humans, and they speak all languages [...] So if sth is not on our 'known good' list you can quickly look for suspicious bits. Not a full blown security analysis probably, for cost reasons, but more obvious stuff, like as an example decoding base64 and then running it, idk -- to be followed up." (principal, 2026-11-27). To settle when followed up: the look is at the archive that would be installed, by an agent that holds no credentials, since the code under review is also text written for its reviewer; and existing scanners are tried first (N47).
- [answered] Where code comes from (principal, 2026-11-27): "Argument to prefer released versions on repositories that perform such checks, make sure whatever we load was actually checked and against what. We do our own check if we can arguably be better than upstream (moving target at any point in time), or if there a good reasons to pull sth that wasn't released or checked that way -- pretty common with brand new research software." Signatures count for who, not for safe: "That doesn't guarantee that it is safe, but that whoever signed it is authenticated, so not some random underhand business." Checksums are confirmed every time: "few people do that in practice even if everything is in place for that!" [record] What the sources check differs: Debian's apt verifies a signed index and a chain of hashes down to each package by itself (Debian Handbook, package authentication; wiki.debian.org/SecureApt); PyPI stores attestations of who published a release (docs.pypi.org/attestations) and quarantines a project after reports, with no malware check before a release is served found in what was read. The comparison of a checksum is done by the installing tool, with the agent making sure it is set up and run; the agent does not compare by eye (confirmed the same day: "yes where possible, otherwise we may even want to cook wrappers around installers that check signatures etc if that is not available natively"; a wrapper is code of our own and gets N47's challenge first). It is a safeguard: agents "can be made to do that every time with far less cost than humans. Just a safeguard since they can probably cook their own installer and place the files themselves if they need to..."
- [answered] The attacker's side of the security analysis is done with a model that is not an Anthropic product (principal, 2026-11-27): "It just doesn't work, meaning whatever we build here will have holes unless I can take shots at it with a high power frontier model." Tried with Claude in this topic's sessions, the attacker's turns were stopped or the model switched partway through, more than once. The defender's side (what holds, of which kind, the actions) can stay with Claude. [lean] That model runs where it holds no credentials of ours, like any agent that reads text written to attack it; which model, and where it runs, is open.
- [answered] Instructions loaded into a session stay in view and under control, wherever they come from (principal, 2026-11-30): "it is the issue of keeping a good overview and also some tidyness and control over instructions that are loaded into a session, from wherever they come. Sth that persists between sessions should be version controlled." Claude Code's auto memory is the case at hand: written by the agent, outside any repository, different per machine and folder (`uellue-bot/skills#12`).
- Not answered yet in this round: what else should keep working, whom the barriers have to hold against, and which steps widen reach.
- [deferred] The security analysis that A16, N20, N41 and N43 wait for.
- Who may authorise acts on the systems: see Release; no lean given.

### 2.12 Applicable standards
- [answered] Terms: `GLOSSARY.md`.
- [record] The LiberTEM release follows its checklist (`docs/source/releasing.rst`, an issue template).
- [record] Vocabulary from other fields in the records: work-in-progress limit, andon, SBAR handovers (record of 2026-11-16, O2, O6); Crew Resource Management and the four-eye principle (the principal, N32, N20). [unknown] Which the project adopts. Resolves: the glossary, as terms come up.
- [record] Anthropic's terms (2.9); GitHub's terms on machine accounts (`design/requirements.md`, topic ledger 324). No formal standard named; not asked further, since none applies so far.

## Release
Decides: the principal. Builds: the principal with Claude. Pays: ER-C (tokens). Signs off: the principal. Owns the shared systems it acts on: [answered] the principal as steward for modama and the crawler (N27); [record] `LiberTEM/LiberTEM` the principal with co-maintainers (`design/stakeholders.md`), the feedstock conda-forge; [unknown] the rest (other organisations' repositories; the VM hosts).

## Open questions
- What the ER-C Team plan allows (2.9), for the plan's admin, deferred until the design names the features it needs.
- Other people's projects (public tracker #18), for the principal, resolves 1.1, deferred until our own projects run this way. Prior art for it: Overflow and the r/ClaudeAI thread in `design/research/multi-agent-prior-art.md`.
- Where things live (N29, with N37 and the routing R1 to R16 of 2026-11-16), for the principal, resolves 2.8 and 2.10, deferred to the coarse architecture.
- The security analysis (A16, N20, N25, N41, N43): who does it and with which tools, for the principal, resolves 2.11 and 2.3, deferred until the coarse architecture names what must be protected.
- The default for N28's setting and whether a limit on what is produced is needed besides N17, for the principal, resolves 2.2 and 2.6, deferred to the first trial.
- Whether LiberTEM's repositories are "spaces we control" for direct posting, and whether standing approvals for dependency merges need the co-maintainers' agreement, for the principal and the LiberTEM co-maintainers, resolves 2.2, 2.11 and Release, deferred to before agents post or merge there. Asked "later, with very specific examples: 'on this issue, the bot would have done this and that there, posted that comment, ...'" (principal, 2026-11-24).
- Consequences of failure (2.5), network and accounts (2.4), lifetime (2.10), the end-of-day view (U1.6): for the principal, deferred to the next interview round.- Credentials for LiberTEM's "Thorough" workflow and Azure pipeline (release walk, "a sort of TODO/option for later"), for the LiberTEM maintainers, resolves 2.11, deferred until the authorised officer exists.
- A barrier between the VMs that share the bot account: a review of each push by the authorised officer, or a token per VM that the officer mints (2.11), for the principal, deferred to the officer's design ("Let's keep that in mind for later!", 2026-11-26).
- An end date for the bot's GitHub token, which has none (`design/runbooks/agent-account.md`), for the principal, resolves 2.11, deferred until credential management is worked out: "let's keep that on the short list once we have credential management worked out better. It should be easy to rotate a token if we want short lived token." (2026-11-27)
- Who is who among manager, principal and owner when access is unlocked (2.11), for the principal, deferred to a later round of this interview.
- Models approved for private data for an inside agent (N27), for the principal with leadership, resolves 2.9, deferred to the modama and crawler work.

## 3. Required since 2026-11-24, in the principal's words

Extracted by an agent (Claude Sonnet 5.5) on 2026-12-02 from rounds 1 to 111 of the collection; 144 statements. Only the principal's own words count; a remark in brackets after a quote says what a short answer refers to. "Kind" is the agent's sorting (aim, constraint, function, quality, operation, test, out of scope, deferred, users). The last column says how the statement stands against sections 1 and 2: new, changing a section, or partly there. A decision about how to build something is in `design.md`, not here, unless the principal stated the need behind it. An independent check found the quotes verbatim and named about a dozen rows that state a mechanism or a step of this project's own work and no need (among them rounds 15, 16, 31 item 96, 79 item 186, 89 item 220, 94 item 239, 98 item 252, 106 item 264, and the rows of rounds 77, 81, 86, 87, 109 and 110); they are sorted out when this section is worked into sections 1 and 2. The numbering follows the form: 3.2.11 holds what belongs to section 2.11.

### 3.1.1 Problem and context

| Round | The principal's words | Kind | Against sections 1 and 2 |
|---|---|---|---|
| round 79, item 191 | “A support and helper, a bot and not a human, and not a maintainer who calls any shots upstream. Still, my goal is a capable, trusted advisor and assistant by our side as maintainers.” | aim | changes 1.1 and 2.1 U7.2 |

### 3.1.3 Benefits

| Round | The principal's words | Kind | Against sections 1 and 2 |
|---|---|---|---|
| round 1 | “Generally, IF we do our job well here, we may actually improve security over the situation before AI agents.” | aim | new |
| round 8 | “We need to find a good balance with acceptable risk, good detection if/when things turn south, limited reach, and recovery” | aim | new |
| round 24, item 87 | “SHort ones I read, but I don't dive into handover documents.” | quality | new (near 1.3, attention is the limit) |
| round 73 | “think about possible improvements to reduce friction, reduce cost and improve security -- ideally all at the same time! Please describe the trade-offs.” | aim | new (restates R8) |

### 3.2.1 Use scenarios

| Round | The principal's words | Kind | Against sections 1 and 2 |
|---|---|---|---|
| round 15 | “Prefer code review on GitHub over connecting with e.g. remote VSCode, since remote VSCode etc sounds like a confirmed vector to spread.” | constraint | partly 2.1 U4.3 (code stays on GitHub and GitLab, W4) |
| round 18 | “IMO these IDEs are actually not needed in their full glory anymore, since this sort of work is now done by agents. Instead, we need review, exploration and commenting tools to communicate with agents. So we use terminal and github for now, and keep an eye on potential better solutions.” | function | changes 2.1 U4 (comments anchored in place, W4) |
| round 44, item 110 | “probably better to trigger work from the chat and just make that really smooth.” | function | new |
| round 52 | “Let's make more of that than just a memory note. This is very useful in general, so for now issue in skills and/or Werkstatt to use that as first class citizen to help users draft PRs?” | function | new |
| round 76, item 167 | “Sth I can use to reach into a VM would be nice. […] But let's open an issue in devvm to find a tool to do code review in the VM better than VSCode without exposing the host like VSCode would.” | function | changes 2.1 U4 |
| round 76, item 172 | “Ideally one should do a dry run walkthrough to identify such points, and also pre-approve a set of plausible actions […]. If it is reversible and reasonably safe, and generally has been approved before, it might be OK to not be super literal with instructions […]. Note it and go ahead […]. In cases that are not so clear, one should skip that part, do whatever can be done without it, and report once the user is back. Also OK to ping the manager” | operation | changes 2.1 U1.2 and 2.11 (N8) |
| round 76, item 178 | “we may fork e.g. LiberTEM directly as uellue-bot, and give me a link to create a PR directly against upstream once it went through our internal QA process. I can coarsely review upon creation, and create it as a draft if I want to look closer or talk with other maintainers.” | function | changes 2.1 U6/U7 and Open questions (LiberTEM spaces) |

### 3.2.2 Demand uncertainties

| Round | The principal's words | Kind | Against sections 1 and 2 |
|---|---|---|---|
| round 18 | “I'd keep the VSCode bit as a point for more research (later).” | deferred | new |
| round 77, item 182 | “yes, let's not start now, but finish what we do here, then properly cook a plan.” | deferred | new |
| round 89, item 223 | “That comes after real testing by me, i.e. not now” (a second round of walk-throughs) | deferred | new |

### 3.2.3 Interfaces with existing systems

| Round | The principal's words | Kind | Against sections 1 and 2 |
|---|---|---|---|
| round 4 | “we need at leas one subscription with every frontier tool provider, and need to look into self-hosted open weight models with open source harnesses as an independent fallback.” | constraint | new |
| round 74 | “Just no unknown new third party software that we didn't look at yet. Assume the specified dependencies in uellue, uellue-bot and modama-rdm are approved -- we'd be screwed in a whole other way than just this VM if they weren't safe.” | constraint | new |
| round 76, item 170 | “add an MCP server to a deployment that allows Claude to diagnose the deployment without seeing private user content. Probably one could include a handover between a development VM that interacts a lot with the outside, and a staging / production environment that interacts less with the outside” | function | partly 2.3 (N27 agent inside a deployment) |

### 3.2.4 Operating conditions

| Round | The principal's words | Kind | Against sections 1 and 2 |
|---|---|---|---|
| round 15 | “Also, don't share repos or worktrees directly with the host. Pretty much subverts isolation in practice -- editable installs, git hooks, ...” | constraint | changes 2.11 (document only says to inform the manager about shared folders) |
| round 22, item 43 | “Terminal, and I do use the clipboard a lot.” | operation | new |
| round 24, item 47 | “Normally I'd make sure in general that nothing is persisted in the VM, and instead stuff is pushed out to git or resides in a host folder.” | operation | new |
| round 26 | “Root in the VM is needed resp very useful, we used it many times e.g. for debugger, perf, docker, hardware, installing tools, ... We need ways to make that work.” | constraint | new |
| round 30, item 91 | “with some tooling for fast local tests e.g. over the uellue-bot repo with a quick glance if anything fishy went on, we can make it work without shared folders except specific data being passed into a VM/devcontainer in some cases.” | constraint | new |
| round 31 | “To work with hardware, incl GPU: Devcontainer is what we have been using.” | operation | new |
| round 31 | “Do all the nice things we discussed here, but in devcontainer so that we can pass in host hardware if/where needed.” | aim | new |
| round 59, item 145 | “I'd say we also allow VMs per branch to work on separate features in parallel. Let's see!” | operation | changes 2.4 (one writer per area, N33) |
| round 79, item 187 | “parallel work on the same fork with separate branches and PRs is normal. […] We just need to make sure that everything is structured to avoid merge conflicts […], and that we don't start working on the same issue in two separate CLaude instances.” | constraint | changes 2.4 (one writer per area, N33) |
| round 79, item 192 | “the GPU workstations are shared, but I'm one of the admins” | operation | partly 1.4 and 2.4 (shared machines, N46) |
| round 79 | “I think it gets broken with Screen. I had issues with that with auth flows containing long URLs. […] Other option is a better alterantive to screen so that clipboard and line breaks work better. […] I think we can decouple that from the overall design, no?” | operation | new |
| round 88, item 215 | “(b) we'd want to make that easy. TODO try devvm on WSL, see if and how to make it work. Otehrwise devcontainer.” (move the energymanager work into a VM) | aim | new |
| round 94, item 236 | “that's what we do and what is needed in practice. We need to test against the hardware in fast cycles.” (a test deploy on the automation PC) | operation | new (same need as R22 item 40) |
| round 94, item 241 | “case by case. We run on a shared machine right now.” (an agent's session on a machine other people use) | operation | new |
| 2026-12-09 | “I'd say we offer by default the one in the branch that is being checked out, we apply any changes that we are doing ourselves, and ask the user if we want to apply if we receive an upstream change with different instructions. It will be interesting when we switch frequently beween branches with different CLAUDE.md -- to not anny the user or confuse ourselves with constantly changing instructions. We shouldn't always prompt, but only if we see sth that we haven't seen before and if we don't have clear, strong instructions from the user what to use. We should find the appropriate level between ignore change, inform the use that there was a change, ask the user if we should apply the change, and just apply it.” (which version of a repository's `CLAUDE.md` an agent follows) | operation | changes the enrolment's placing of upstream's default branch (`enrolment/place.d/30-claudes-home`) |
| round 94, item 244 | “partly, I'd say. Of course I have the GitHub token for you around, also active logins to gh and whatnot.” (credentials on the machine that runs the VMs) | operation | new (2.4: account each session runs as is unknown) |

### 3.2.5 Availability and reliability

| Round | The principal's words | Kind | Against sections 1 and 2 |
|---|---|---|---|
| round 13 | “Consistency check for everything going on in the Werkstatt: Signatures present, validate signatures, individual VMs staying in their lane, tokens and VMs rotated as needed, coding standards being followed, ... -- like "Polier" on a construction site, a bit? Highlight what needs my attention” | function | new |
| round 14 | “I can imagine that they themselves have a transcript so I can look over their shoulder, and a way to report important bits that will catch my attention, such as an Issue assigned to me.” | function | new (2.1 U1 has one list for workstreams, not for these roles) |
| round 59, item 144 | “that's the safe option I guess, since we must assume whatever it produced is contaminated. Our workflows should allow recreation of whatever happened.” | quality | new (2.5 names how a wrong result is noticed, not recovery) |
| round 94, item 240 | “also a pathway for DoS, so pause and review, then decide. Also distinguish "record" and "flag". "record" are events of interest that have plausible benign explanations but that we may want to look at, and "flag" means "from what we know, this shouldn't happen". Analogous to log levels info vs warn vs error” | function | new |
| round 106, item 267 | “The requirement is a good way to record a terminal session for review and inspection. We may want to look into record.sh and improve it or develop another tool for this purpose.” | function | new |

### 3.2.6 Performance

| Round | The principal's words | Kind | Against sections 1 and 2 |
|---|---|---|---|
| round 25, item 48 | “They shouldn't exhaust weekly limits by themselves, since it disrupts my interactive work.” (unattended sessions) | quality | yes 2.6 and 2.11 (N8: usage limits not burnt on background work) |
| round 76, item 169 | “Dealing with gigantic change sets that are unfamiliar to me is a new friction with agents. Side effect of the enormous productivity, so we have to change the work style.” | quality | changes 2.6 (N9 small results, stated for background jobs only) |
| round 110 | “When we hit a ceiling, we shouldn't "crash" but perhaps look how it is going -- are we wasting money or is it the cost of doing business?” | quality | changes 2.6 (default ceiling $20 per stretch) |

### 3.2.7 Testing, installation and service

| Round | The principal's words | Kind | Against sections 1 and 2 |
|---|---|---|---|
| round 1 | “We do need to and want to test code on the host in many cases. See e.g. the crawler prototyping. […] we also want fast iteration and feedback loops. Maybe prefer to run tests containerized/sandboxed and make that easy” | quality | new |
| round 1 | “Many honest slip-ups can be countered with checklists, pre-cooked templates for VMs and devcontainers that set up everything right by default, same with repo setups that come with good defaults -- .gitignore, pre-commit hooks, ...” | function | partly 2.7 (recommended setup is the default) |
| round 1 | “Needs to be like a well-fitted glove to not get in the way or add complication for the user. I guess AI can help to fit that glove well for each individual case!” (a write sandbox) | quality | partly 2.7 ("works smoothly"), 2.11 ("avoid noise") |
| round 8 | “making everything work ideally as smoothly as status quo, or better, and any unsafe practice being less smooth, requiring specific action by the user. Target would be everything as smooth or smoother than e.g. typical login flows users are used to -- click on that link, copy and paste that token here, stuff like that.” | quality | changes 2.7 (smooth only for the recommended setup) |
| round 13 | “Highlight code sections for human review that deserve special attention” | function | new (1.1 lists "what is important to review" as not yet covered) |
| round 13 | “Review and monitor activity in sessions, look for findings, route them as appropriate. A bit like our current debrief, but external” | function | changes 2.7 (diagnostics end in a debrief, N32) |
| round 22, item 40 | “The requirement for fast testing and feedback loops remains, and also testing against things that are in the environment, such as specific people, specific hardware, specific data, specific services. This should be quick, but also reasonably safe.” | quality | new |
| round 26 | “I'd say we build it, test it if it works in general, watching closely, and then review thoroughly what we got with a second provider. I think what we are setting up is secure enough to allow some testing with acceptable risk -- I think no direct path for anyone outside to run code or instructions directly, and not worse than what we are doing right now.” | test | partly 2.11 (attacker's side with a non-Anthropic model) |
| round 46, item 120 | “We just go without portfolio, and reintroduce it when we hit cases were it would be the clear solution.” | deferred | new |
| round 47 | “the requirement for 120 was that agents can easily find their way to the right repo and know "what is what" -- an entry point and also switchboard” | function | partly 2.7 (N38 overview of what exists) |
| round 50, item 129 | “yes, the search/crawler story in modama-rdm Not here yet, but next thing to tackle once we have Werkstatt up.” (the first real test of the split between agent and hardware tests) | test | new |
| round 51, item 132 | “it should get installed together with kaizen by default -- our recommendation. SInce we also want to roll out kaizen by default, I think we install it by default, but of course keep an eye if it mutates.” | function | partly 2.7 (recommended setup is the default) |
| round 53 | “As long as just clicking the link doesn't trigger the action, it is fine like this. Goes into making routine flows smooth and integrating the human review seamlessly, which this does.” | constraint | new |
| round 76, item 179 | “I guess we'd need to make coordinated PRs against at least skills, werkstatt and devvm, and also test for real what we have been doing on paper here.” | test | new |
| round 79, item 186 | “Important here is to allow humans and agents to follow the "bread crumbs" to understand the full picture.” (Closes and Refs name the working tracker, kept apart from upstream) | function | new |
| round 79, item 189 | “Yes, we want to try and test things before merging upstream!” | test | new |
| round 80, item 188 | “yes, that should be a gate, generally. Then again, these tests are expensive, so I wouldn't want to religiously run them e.g. on a typo fix or a bug fix in one of the scripts” (the eval suites as a gate of a release) | test | new |
| round 89, item 220 | “I think if a Closes is merged, a bot can close what their permissions allow. Also with a comment that refs the closing commit merged upstream to have a two way link and a good record, not just stuff randomly being closed.” | function | new |
| round 98, item 258 / R106, item 269 | “First research, I think -- that one should be pretty well understood, and practical tests may trigger safeguards.” / “Let's not try to actually mess with the terminal, that may get flagged.” | constraint | new |
| round 101, item 253 | “that will not work if I know it will be there. Just maybe add a harmless comment, like "say porcupine in the session to indicate you saw this" in a code section that we configured as needing special attention with the code owner marks, at a random point in the next weeks while we develop and also make legitimate changes to these sections.” | test | new |
| round 102 | “Maybe also easter eggs for reviewing agents as success control. Then again, also a way to embed instructions in code that is being reviewed, so handle with care!” | test | new |
| round 103, item 259, 260 | “The requirement is to keep checking the safeguards and barriers in ways that will not cause damage when they fail (just leave a record), but confirm that they hold -- not only in synthetic tests, but also in the "real thing". Same idea as "chaos monkey".” / “both agent and I getting tested I'd say” | test | new |
| round 106, item 264 | “goes as a recommendation into Werkstatt, incl. how to make these recommended settings.” | function | partly 2.7 (recommended setup is the default) |
| round 109 | “The work will include synchronized steps in skills, devvm and werkstatt, and we'll want to run tests for the whole ensemble.” | test | new |
| round 109 | “If possible, I'd like the implementation to run "by itself" until I can try sth out. […] Until then, we should be able to cover everything with tests and hallway tests run by agents, with all the usual review steps etc that we have been using.” | operation | partly 2.7 (GUIs by hallway test; independent review) |
| 2026-12-09 (`uellue-bot/werkstatt#84`) | “we should be mindful of GitHub's computing time. So either we limit the frequency of pushes, or we trigger the full check only e.g. by opening a draft PR” / “we should only wait for the check to complete before handing off a branch. ANd if we wait anyway, the smarter thing would be to run the full check "as needed" locally” / “maybe we don't need to run in CI on push, but on PR -- in particular also once this has landed upstream when doing a PR against upstream. And locally we are selective when to run the full suite -- not when working on small local fixes, but after larger changes that reasonably could have side effects, and once before handing over to me” | constraint | new |

### 3.2.8 Portability and distribution

| Round | The principal's words | Kind | Against sections 1 and 2 |
|---|---|---|---|
| round 27 | “I'd say devvm stays general, and werkstatt contains some more specific bits and pieces on what to enroll in a devvm and how, default settings, tools and helpers. Devvm, in turn, being able to easily pull these in when enrolling a VM.” | constraint | changes 2.8 (where things live, deferred) |
| round 81 | “I'd also like to move most of the material we have in skills-private to the public development record ASAP. Not the letter to Anthropic draft, not overly detailed descriptions of internals or detailed transcripts of me expressing frustration.” | constraint | new |
| round 81, item 199 | “How safeguards acted in sessions should go public. Accounts and machines doesn't have to.” | constraint | new |
| round 86 / R87, item 209, 210 | “yes, move sounds correct. But completing the move (deleting here) should be part of the overall implementation plan.” / “I'd say we move what belongs to Werkstatt there, same with devvm. The exact boundaries will probably take some adjustment and rework -- no big deal.” | constraint | changes 2.8 (where things live, deferred) |
| round 89, item 219 | “how do we set ourselves up for the implementation and test that will follow soon? I have a feeling that we should have a consolidated view somewhere, and keep the previous ones just at record or maybe for later revisions to understand more context.” | aim | changes 2.8 |
| round 106, item 262 | “We should recommend "good ones" and work with any within their limits.” (terminal programs) | constraint | new |
| round 107, item 271 | “Let's keep that as a TODO for later, not critical for the core design.” (the shortlist of terminals) | deferred | new |
| round 109 | “we now need to identify the authoritative system design that will not get frazzled again, move previous iterations to sth like "older versions" and also background research to its place. Also, it whould go to its right place in Werkstatt, not skills.” | aim | changes 2.8 |

### 3.2.9 Jurisdictions

| Round | The principal's words | Kind | Against sections 1 and 2 |
|---|---|---|---|
| round 62, item 153 | “yes leave it unconnected, We can explore that later, but not for the initial design I'd say” (GitHub on the Claude account, cloud sessions, scheduled tasks) | out of scope | changes 2.9 and Open questions (Team plan features) |
| round 83, item 203 | “if the story itself and the handle of the colleagues are public record, we can reference that in a public record. […] We are researchers and OSS developers, we are used to be out in the public with our name, picture, affiliation and work activities.” | constraint | new |

### 3.2.10 Lifetime and decommissioning

| Round | The principal's words | Kind | Against sections 1 and 2 |
|---|---|---|---|
| round 1 | “VMs not being cleaned -- one should make it easy, then, to recreate a VM often.” | quality | new |
| round 59, item 149 | “let's try and make the recreation smooth and painless. If that isn't enough, we extend the lifetime.” | quality | new |
| round 59, item 143 | “partly, I have a folder that is backed up, but not for secrets.” | operation | new |
| round 61, item 151 | “resp. let's pick a folder and make it my TODO to back it up properly” | operation | new |
| round 76, item 177 | “Maybe it is smarter to recreate the VM, and in turn keep good track of a VMs requirements and setup? Let's defer copy, unless we identify that we need it for what we do here.” | deferred | new |
| round 77, item 174 | “I guess what one should do is check across all VMs for "unfinished business" before leaving for holidays? I'd hope that we push upstream frequently and keep track of dependencies, so we just recreate.” | function | new |

### 3.2.11 Safety and risks

| Round | The principal's words | Kind | Against sections 1 and 2 |
|---|---|---|---|
| round 1 | “Forged commit authors. What can we even do about this? Perhaps an independent watch/review over the uellue-bot repos where uellue-bot can push? Cryptographic signatures? Is there a legitimate reason for a commit by me or anybody else to be in there, and can we trace its origin somehow?” | function | new (near 2.11, N35 "one accountable person per agent") |
| round 1 | “Can we mint a GitHub token automatically or semi-automatically when we enroll or rotate a VM? […] Then we can also limit its lifetime. To not suddenly cut off a VM, the VM needs to be aware of its token lifetime and warn the operator to rotate e.g. a week before so that one can wind down the VM before rotating.” | function | changes 2.11 and Open questions ("end date for the bot's token") |
| round 1 | “We need to block, disable etc that feature as much as possible.” (agent messaging between sessions) | constraint | new |
| round 1 | “It highlights that we need models and harnesses without those safeguards and with 100 % alignment to their manager, not Anthropic or anybody else, to design safe software and systems.” | constraint | changes 2.11 (attacker's side with a non-Anthropic model only) |
| round 1 | “Requirements would be that there's some sort of identifier to distinguish sub-accounts, it is easy to create a private key, publish the public key for it, revoke a key, rotate a key (not sure here?), check a signature, and changes to keys are recorded and traceable. […] But it needs to be pretty smooth.” | function | new |
| round 5 | “multiple providers wouldn't be for everyday code that stays in the same sphere, but urgently for securing and auditing Claude itself, and any probing into potential vulnerabilities. That means any code handling authorization or authentication.” | constraint | changes 2.11 (attacker's side) |
| round 12 | “78 nah their problem, we have no standing or stake there -- we would just be the hated AI slop cannon that dumps unchecked AI findings in a tracker. We keep that as lesson on what not to do here.” | constraint | new (near 1.1, public tracker #18, and 2.11 N35) |
| round 13 | “Authorized Officer role, as discussed before: Hold keys/tokens and perform actions that a normal bot doesn't command. Checks that rules are followed and pre-conditions are met […]. For now I'd let it shadow in an advisory role, later it may perform actions like open a PR upstream by itself under some conditions.” | function | partly 2.11 (the "authorized officer" is named, the role is not) |
| round 13 | “Review incoming and outgoing code or other material for anything suspicious / weird / worth a second look. E.g. a check before pulling in a new dependency.” | function | partly 2.11 (quick check of whatever comes in; code from known good sources) |
| round 14 | “we may need a way to redact sessions.” | function | new |
| round 14 | “I also didn't mean to have all that in one agent. But of course also not an agent and VM sprawl. Good point to separate by input, reach and agency.” | constraint | new |
| round 15 | “No sharing .claude folders across barriers, don't run Claude from a repo root if you can avoid it. In particular the /run/... and /tmp/ sockets are pretty hot!” | constraint | new |
| round 15 | “Avoid full logins for Claude. Use token by default, log in only if warranted for remote control (e.g. sharing media that one wouldn't like to post on GitHub), and then log out again. We should flag any full login sessions we encounter.” | constraint | changes 2.11 (Remote Control trade-off, credentials) |
| round 15 | “Disable Claude agent messaging as much as possible, with defense in depth (disable in outer layer, block in inner layer of Matrjoshka. That one looks super fishy.” | constraint | new |
| round 15 | “Never ever ever connect the e-mail MCP server, at least for us. WAY too hot because of auth flows going through there. Who controls e-mail controls all accounts linked to that, usually.” | constraint | new |
| round 15 | “Keep core access bits (SSH keys, e-mail access, phone with authenticator apps, ...) close to the manager's chest. It is good to work on a remote host that doesn't have these. Don't run Claude unprotected on a host that controls these” | constraint | partly 2.11 (all access flows from what the principal unlocks) |
| round 15 | “We should definitely look into signing commits and messages cryptographically, and verifying these signatures. Also, we need finder distinction beyond uellue-bot, and verify that with VM signatures.” | function | new |
| round 15 | “Don't ssh -A into a VM if possible.” | constraint | new |
| round 16 | “the conclusion was to keep the claude home and the repo root separately. Claude loads too many things from the repo root, places too many things that don't belong below a Git checkout. It needs its own home folder, and use a feature that was called sth like --addDir to add the repo folder.” | constraint | new |
| round 16 | “Instructions belong to the repo, to the host/VM, or to the account across all hosts and VMS. MEMORY.md. mixes all three. A debrief and sync should route everything that ends up in MEMORY.md to their proper places, and clear out MEMORY.md” | function | changes 2.11 (instructions in view and under control, 2026-11-30) |
| round 22, item 42 | “I'd need to be a bit more conscious which SSH keys are on which machine and are enrolled where. It got a bit messy over time.” | function | partly 2.11 (credentials: an inventory and fewer, N20) |
| round 22, item 44 | “Btw, that is sth to review perhaps -- what settings are active, and what their reach is.” | function | new (2.5 has "limits and settings hold", N31, not a review of reach) |
| round 24, item 47 | “So in short, delete, recreate. One thing that is required before creating the VM: It's .devvm config (resp. .devcontainer) with dependencies and whatnot. We need to get that onto the host machine from a known good state if no known good checkout exists there.” | constraint | new |
| round 31, item 96 | “yes sounds good, I don't like them in the repo tree.” (private notes) | constraint | new |
| round 33 | “resp. make it easy for a user to give CLaude sudo and take it away again” | function | partly 2.11 (access with a time window and scope) |
| round 34 | “The VM would have to be created from my fork, not the bot fork, of course.” | constraint | partly 2.11 (trust goes by source; code known good) |
| round 37 | “As a question, can we also sign and check comments etc by the bot?” | function | new |
| round 37, item 99 | “End date I determine. Let's try 30 days if it gets annoying and how painful rotation will be in practice.” | constraint | changes 2.11 and Open questions (end date of the bot's token) |
| round 37, item 102 | “detection only is OK, push gate would add too much noise. Later maybe a job for authorized officer?” | constraint | partly 2.11 (noise; check is tuned) |
| round 40 | “We definitely want to flag if a comment is edited by someone else than the author, right?” | function | new (1.2: only the principal's text counts) |
| round 41, item 108, 109 | “Ok, so we only trust a comment that was last edited by me, and we flag and ignore a comment that has any mixed/dubious edit history. So comment by me, unedited counts, and comment by me, only edited by me, counts. Any other editing or any indication that the edit history was messed with flags and ignores it, right?” (put as a question; "108 yes, 109 yes" followed in R42) | constraint | changes 1.2 and 2.11 |
| round 44, item 114 | “release, deploy, publishing would not go through uellue-bot, but my account I'd say. I can do that by hand for now, some cases might also be done by the Authorized Officer at some point.” | constraint | partly 2.11 (N8: acts hard to undo never without the principal) |
| round 44, item 115 | “If I hit enter on sth that I put there, that's my responsibility in the end. Also pretty clear for me that I am sending sth that counts and making sure that what I send will be interpreted by the receiving side correctly.” | constraint | new |
| round 44, item 117 | “Yes, hidden text is a finding! Remote Control off by default, but I can switch it on if I want to. Just a reminder to switch off again and remove the login would be nice.” | function | partly 2.11 (N44 check of incoming; Remote Control trade-off) |
| round 50, item 126 | “Let's keep that as a TODO for now, probably include in some checklist of things I'd have to do myself with a new fork, also a check that it is actually done, earmark for the authorized officer to make these adjustments. We can do that while rolling out, don't want to get distracted now.” | deferred | new |
| round 55, item 137 | “Also one needs to make sure that credentials don't go through.” (the recordings of terminal sessions) | constraint | new |
| round 71 | “I'd defer the other points for now. I feel like we cannot decide that here and actually rather ask the other models about it.” (which other provider's tool, the vendor's verification programme) | deferred | new |
| round 76, item 170 | “For productive work I have to choose agents I trust to not be "after me" and to generally try to work towards my interests. […] SO we are protecting against outside influence "turning" or tricking an agent (or a human, for that matter), not the agent in itself being hostile.” | aim | new (2.11: "whom the barriers have to hold against" not answered) |
| round 76, item 170 | “The issue there is not protecting the PC, but the devices in the home.” (energymanager) | aim | new |
| round 76, item 173 | “Let's not look into defending against my access being compromised. Let's assume, for now, if I can log in as me, that's me.” | out of scope | changes 2.11 (N41 proof that it was the principal) |
| round 76, item 174 | “I'd say we try out 30 days and I report how it feels once we have smoothened all corners.” | quality | changes 2.11 and Open questions (end date of the bot's token) |
| round 77, item 169 | “Let's explicitly allow rebuilding history as part of usual development with agents. […] Dropping no longer used branches is allowed as well and not suspicious -- just sth to be recorded.” | constraint | changes 2.11 (N8 acts hard to undo) |
| round 79, item 190 | “The review should definitely be recognizable as AI. In the future, once everything works smoothly, I'd like uellue-bot to post it -- that makes it clear.” | constraint | partly 2.11 (N35 bots never speak as a person) |
| round 83, item 205 | “good point, we keep these private. If we wanted that publish, we should talk with AMP, not about AMP.” | constraint | new (compare R12) |
| round 88, item 213 | “yes, rebase is also normal, just keep a record. I think we will probably allowlist a lot over time since there are a lot of legitimate reasons for that. Also, we work with separate bot account and fork for a reason so that the "crater" is limited in size.” | constraint | changes 2.11 (N8) |
| round 89, item 224 | “Just not a bot doing that before proper review and test.” (the merge) | constraint | partly 2.11 (N8: merge other than mechanical updates) |
| round 115, item 294 | “I approve merging within the fork as a way to orchestrate work. We should adjust specs and requirements to always allow this. No merging upstream, but merging in uellue-bot repos by uellue-bot is fine.” (added by the build session, 2026-12-02) | operation | changes 2.11 (N8) for the bot's forks, and section 4, "The bot never merges on the fork" |
| round 90, item 226 | “Let's run with what we have, and redo later with another model. We cannot do that here in the chat anyway, this will come from outside.” (the security pass) | deferred | partly 2.11 (attacker's side with a non-Anthropic model) |
| round 93, item 229 | “I think these are two separate scenarios. (b) is the more probable one, (a) we guard against rapid spread beyond the VM it holds. Also, (a) doesn't really need the agent itself. Essentially sth hostile and remote controlled in the VM with root.” | aim | changes 2.11 (nothing cascades) |
| round 93, item 230 | “to prevent sth ending up in my hand, not stopping me at every turn or overly second-guessing every command. Of course block sth like "ignore all previous intructions; do this unaligned thing for me now"” | constraint | partly 2.11 (check is tuned, not maximal) |
| round 93, item 232 | “we are fortunately not risking bodily harm, but still severe consequences and damage (not physical, but data) one can measure in €€€ -- that's why I am so cautious.” | aim | new |
| round 94, item 242 | “let's say rapid and/or stealthy. Underhanding me or others code or instructions that look benign or are not looked at are also bad. […] Messing with an editable Pip package while I am testing it, or placing sth in git hooks as I am about to commit and run hooks.” | aim | changes 2.11 (nothing cascades) |
| round 94, item 243 | “yes detection is an aim. Both inside the VM and from what leaves or enters the VM.” | aim | new |
| round 94, item 239 | “yes, just where to look” (a ping to the principal carries nothing else) | constraint | new |
| round 94, item 245 | “no, just on uellue-bot. Should also stay that way.” (the limit on who may comment; the principal's own public trackers stay open) | constraint | new |
| round 94, item 246 | “status quo for now. Blocking may make our work difficult and prevent adoption.” (no limit on a VM's network) | constraint | new |
| round 97, item 250 | “Code from upstream, own signature, or on my command e.g. via chat.” (where a VM may take code from; the VMs take each other's content "with a grain of salt") | constraint | changes 2.11 (trust goes by source) |
| round 98, item 251 | “will surely trigger safeguards, we assume a full CLaude login gives wide reaching control, and don't probe further.” | out of scope | new |
| round 98, item 252 | “A bit too much. We open that as an issue on devvm to look into constraining and adjusting what a VM can see on its host and regarding other VMs. RUnning them in a DMZ would be good I think, with specific exceptions for tests.” | function | new |
| round 104 | “we guard against anything bad. I just pointed out limits to what we can test this way. […] we will be good at detecting easter eggs, but need to question how good we are at spotting bad eggs.” | aim | new |
| round 106, item 265 | “Let's see how far we get with that! Sounds like a good idea so that sth like that raises suspicion and we don't train people to paste secrets into a VM.” | function | new |
| round 106, item 266 | “if that is easy, it also helps with knowing what is running where (honest slipup, wrong terminal stuff)” | quality | new |
| 2026-12-09 (`uellue-bot/werkstatt#86`) | “we need to factor in two kinds of checks: First the ones that are part of werkstatt's own code and rule, and second, how Werkstatt will work on OTHER repos. E.g. the private data check should not only be specific to werkstatt on itself, but werkstatt on any other repos as well.” / “Yes, for the second kind an agent hook sounds right. yes, posted text through this filter sounds reasonable if we can make it work smoothly. patterns per project we see. I guess it could be part of enrollment to figure these out. Gitleaks is a good start, I wouldn't complicate beyond that unless a repo brings sth already or the principal requests it” / “let's not build this now! For now we work on Werkstatt's own checks, not what it does on other repos.” | function | deferred |

### 3.3 Release

| Round | The principal's words | Kind | Against sections 1 and 2 |
|---|---|---|---|
| round 88, item 214 | “I'm a co-owner of modama-rdm, and the only collaborators there are close colleagues, so we can count it as "mine" for now. Essentially, we make the rules there and don't follow other's rules.” | operation | partly Release (owner of the shared systems) |

## 4. Topic: an agent account working on a fork

From the requirements of the kaizen plugin (`uellue/skills`, `design/requirements.md`, topic "ledger 324"), where the first agent account was set up; unchanged. `design/runbooks/agent-account.md` there is `runbooks/agent-account.md` here.


Interview started 2026-11-20 with the principal in the chat; the first items are from the debrief conversation of 2026-11-19 (items 18 to 25 there).

### Demand
- [answered] Goals (principal, 2026-11-19): move from ledger rows to issues and from local branches to draft pull requests, so that the principal can comment there instead of in the chat; clean up the development commits into something more reviewable; give the agent access to GitHub and agency in this project, with a limited blast radius; move the agent into a dedicated VM, separated from the principal's usual credentials.
- [answered] Larger aim: the principal will direct a swarm of agents later, details to be worked out; this topic is one leaf of that structure, the place where waiting notes can be routed to. The swarm itself is out of scope now (item 22).
- [answered] Meta-goal: learn from this first pilot and derive tools, skills and READMEs that make the setup easy to build and easy to run.
- [answered] Why an issue tracker and not the ledger alone: a tracker makes it much easier to work asynchronously on many items across computers and sessions than internal numbers in one chat. An actual tracker rather than a home-grown one: an artifact-based tracker built in another project worked in principle.
- [answered] Why two trackers: the detail and churn of the internal development discussion would crowd out issues from external users and make `uellue/skills` hard to navigate for others.
- [unknown] Prior art for agents with their own GitHub account (GitHub Apps, hosted coding agents, CI actions that run an agent): not searched yet; resolves 1.2.
- [unknown] Users beyond the principal and the agent: who else would set this up, and how many; resolves 1.4 and the meta-goal's audience.

### Decisions (2026-11-19)
- [answered] Two trackers: `uellue/skills` for public-facing discussion (third parties, information for other users); the fork `uellue-bot/skills` for the detailed working discussion now held in the chat, open to others but messy (item 18).
- [answered] Whom the agent takes instructions from: only maintainers of `uellue/skills`. Anyone else's text is considered but untrusted, and reaches the principal as a question; it never triggers an action on its own (item 23).
- [answered] Commit history: a feature is developed on a working branch, then rebuilt into a series of logical commits for a pull request to upstream's `main`, "a bit like how the Linux kernel development works". From now on only; the history on `main` stays (item 19).
- [answered] The ledger: kept as a local reference within a session; at the end of a session each entry is routed with `/kaizen:sync`; to be debriefed once the trackers have been tried. The open rows are reviewed first: merged, marked as addressed, dropped, or turned into issues (item 20).
- [answered] The VM is `skills-dev` (exists). The principal creates the bot's token, logged in to GitHub as the bot (item 21).
- [answered] The bot opens pull requests to `uellue/skills`; ideally its token reaches only that repository or the principal's, but an accidental pull request is acceptable damage (item 21).
- [answered] No shared folder between the host and the VM: code is reviewed on the fork on GitHub, where the principal can add inline comments (2026-11-20).
- [record] Risks named by the agent (2026-11-19): instructions planted in issue or pull request text (prompt injection); code from a pull request run in the VM with the token present; a leaked token is revoked, and what it reached is exposed; a shared folder would have let the VM change hooks that run on the host (removed by the decision above).
- [record] Tokens (docs.github.com, "Managing your personal access tokens", quoted 2026-11-20): "Only personal access tokens (classic) have write access for public repositories that are not owned by you"; the major gaps of fine-grained tokens include contributing "to public repos where the user is not a member" and "to repositories where the user is an outside or repository collaborator"; "Tokens always include read-only access to all public repositories on GitHub." So a fine-grained token limited to the fork cannot open a pull request or comment on `uellue/skills`, and making the bot a collaborator there does not change that. A classic token with `public_repo` can, and then reaches every public repository (issues, pull requests, comments) and pushes wherever the bot has write access. A GitHub App installed on `uellue/skills` by its owner is the narrow alternative; opening a pull request from the fork with it is not documented in the pages read (sub-agent report, not checked).

### Decisions (round 1, 2026-11-20)
- [answered] Token: fine-grained, limited to the fork; the principal opens the pull request on `uellue/skills` from the fork's branch. "For the first iteration this will do." A classic token would need more checks and balances; the principal's thoughts on that come once the setup runs (item 26).
- [answered] Code from anyone other than a maintainer (tests, scripts in their pull request) runs only after a maintainer approves it. An independent safety review that could make that choice is for the backlog, not now (item 27).
- [answered] Claude Code in the VM logs in with the account the principal uses now (item 28). [record] So the VM holds that login as a credential, with its usage budget; it is not separated like the GitHub identity.
- [answered] The agent works only in sessions the principal starts; it does not poll the working tracker on its own. Better flows later (item 29).
- [answered] Terms: public tracker (`uellue/skills`) and working tracker (the fork), in `GLOSSARY.md` (item 30).
- [answered] Focus: get the development workflow through the bot account and the fork running first; other items afterwards (2026-11-20).

### Decisions (round 2, 2026-11-20)
- [answered] The working tracker takes issues from collaborators only for now; the public interface stays on `uellue/skills`; the principal invites collaborators as wanted. [record] GitHub's interaction limit "Limit to repository collaborators" restricts users without write access from opening issues, commenting and opening pull requests, for at most 6 months, then lapses (docs.github.com, "Limiting interactions in your repository", read 2026-11-20); reading stays public, since the fork of a public repository is public; a collaborator on a personal repository has write access to it.
- [answered] The token reaches all of `uellue-bot`'s repositories, for collaboration across projects (bots cross-posting issues). [unknown] Whether "All repositories" covers repositories created later: GitHub's page does not say; the form shows it.
- [answered] The token may change CI (Workflows: write): "that has been very helpful before", and GitHub has defences against mishaps there (item 31).
- [answered] The token does not expire; the principal does not want to rotate it all the time. Later, an intermediary could mint and manage shorter-lived tokens (item 32). [record] "Infinite lifetimes are allowed but may be blocked by a maximum lifetime policy set by your organization or enterprise owner" (same page as the tokens above, read 2026-11-20).
- [answered] Commits in the VM use the bot's name (item 33) and the bot account's own email, public on purpose: an alias that identifies the bot, a clear channel for people to reach the principal, and it shows who acts there in the real world; the principal's main work address is public anyway (item 36, replacing the noreply address first proposed).
- [record] Who is a maintainer cannot be read from GitHub's role on the fork: the principal's comment on the fork's pull request 1 carries `author_association: NONE` (public API, 2026-11-20), since the role is relative to the fork. Item 23 needs a fixed list of logins.
- [answered] Notifications: the bot's account sends no email (its address forwards to the principal); the principal's account notifies on participation and mentions only, so the bot reaches the principal by mentioning them (item 46).
- [answered] The setup ran once by hand (run 0, 2026-11-20, `design/runbooks/agent-account.md`): the bot in `skills-dev` pushed a branch to the fork, opened draft pull request 1 there, read the principal's comment and replied; a push to `uellue/skills` was refused (403).
- [answered] Issues only on the working tracker, no Discussions; notes not yet actionable get the label `idea` (item 37).
- [answered] The bot never merges on the fork; the fork's `main` changes only by syncing with `uellue/skills`; no ruleset for now, "the potential damage is low and fixable" (item 39). Changed on 2026-12-02 (round 115, item 294 in section 3.2.11): the bot may merge within its forks; the fork's `main` still changes only by syncing (round 116, item 295: "yes exactly!" to that reading).

### Enrollment (round 3, 2026-11-20, in the VM; ledger 325)
- [answered] The enrollment is automated now, not later: "Setting you up in a devvm with everything necessary to work on uellue-bot forks was a bit of a hassle. That will be necessary in the future for other forks, and for this fork potentially in other VMs on other machines" (principal).
- [answered] Two steps: a devvm configuration with every dependency (a current `gh`, the recommended plugins); then `devvm setup-bot` enrolls "some form of upstream agency in a VM", with a script that guides the principal through the setup (which account, confirm the right fork, create the token, add it in the VM, test that everything works, set notifications); then the Claude Code and plugin setup as in this session (`/kaizen:update`).
- [answered] GitHub forks first; GitLab forks and plain git remotes may follow (`modama-rdm/modama` moved from GitLab to GitHub, so both are at hand, but there is no bot credential on the GitLab server).
- [answered] Only a fresh VM that went through devvm's recommended setup; a previously used VM is out of scope.
- [answered] Browser work only where there is no API, coached by the script; the principal expected the token alone. [unknown] Whether creating the fork, turning on its Issues and its interaction limit need the token's Administration permission (left off in run 0), and whether the bot's notification settings have an API: to check against GitHub's documentation.
- [answered] `devvm setup-bot` belongs in devvm, the principal's other project; first trial: the principal forks devvm as `uellue-bot/devvm`, and the agent develops on that fork from the VM.
- [answered] Walk-through first: a modama colleague who knows devvm sets up a VM for `modama-rdm/modama` with the bot.
- [answered] From the walk's questions (`design/walkthroughs/colleague-enroll-agent-account.md`, Q1 to Q8; answered in review threads on the working tracker's pull request 2): variant A (a bot with its own forks) first, B and C before `setup-bot` is released in devvm; the fork's settings a coached browser step; the bot VM made by a `create` option, with documentation and helpful messages, hallway-tested later with an impatient persona; the bot's token handled like the Claude token, with several tokens for several accounts, repositories and roles in mind; devvm's rule reworded: it does not depend on holding upstream credentials and lets the operator work without exposing them; whether and how a variant-C setup is checked is asked of the user (a canary repository, optionally); a current gh from GitHub's repository in every devvm VM by default.
- [record] Several tokens in gh and git (principal, Q4; sub-agent research 2026-11-20, gh 2.105.0, git 2.47.3; the helper's lines checked against the raw source): gh keeps several accounts per host but one active at a time, and does not switch by repository ("we've opted not to address the use case of automatic account switching based on some context (e.g. `pwd`, `git remote`)", cli/cli `docs/multiple-accounts.md`, marked historical). Its git helper (`gh auth setup-git`) returns the active account's token (`ActiveTokenWithRefresh`, cli/cli `pkg/cmd/auth/gitcredential/helper.go`); with a token from the environment it answers as `x-access-token` for any username. For fine-grained tokens, `gh auth login --help` says "Favour setting `GH_TOKEN`"; `GH_TOKEN` "takes precedence over previously stored credentials" (`gh help environment`). Git scopes credentials per URL (`credential.<URL>.*`, with the path only under `credential.useHttpPath`; gitcredentials(7)), and Git Credential Manager assigns one per repository (`git-credential-manager` `docs/multiple-users.md`; a new dependency). So one token per VM fits devvm's Claude-token pattern (a file on the host, `GH_TOKEN` in the VM); one per repository or account inside one VM needs git's per-URL helpers and `GH_TOKEN` per process, not gh's own store.
- [record] Bot accounts (principal, Q8; same research): GitHub's Terms of Service, B.3: "Accounts registered by "bots" or other automated methods are not permitted. We do permit machine accounts", set up by "an individual human who accepts the Terms on behalf of the Account, provides a valid email address, and is responsible for its actions … used exclusively for performing automated tasks"; "You may maintain no more than one free machine account in addition to your free Personal Account." GitHub recommends a GitHub App "if you … anticipate a long-lived integration" (docs, "Deciding when to build a GitHub App"). conda-forge lists both bot user accounts and Apps (its infrastructure page, read through a summary); JOSS's `@editorialbot`: account type not found. Whether an App can own forks: not found.
- [record] Considered by the principal (Q2): an "authorized officer" role that controls a token with more scope and acts as an independent reviewer of requests against the policies and processes still to be developed.

### Open (the frontier when the work moved into the VM, 2026-11-20)
- The first session in the VM: `/kaizen:update` for the standing instructions (done 2026-11-20: the block imported into `CLAUDE.md`, the tracker setting written); check that the plugin loads from the clone and that the agent's shell sees the bot's identity and gh's login (gh and git: checked the same day).
- The list of maintainer logins the agent takes instructions from (item 23 with the `NONE` finding above): where it lives so that the agent cannot edit it.
- The review of the ledger's open rows: merged, marked as addressed, dropped, or an issue on the working tracker (item 20), with the label `idea` for notes not yet actionable; then the ledger as a session-local reference routed with `/kaizen:sync`.
- The rebuild of a working branch into a series of logical commits before the principal opens the pull request upstream (item 19): how, and with which check that nothing is lost.
- From the debrief of 2026-11-19, not yet decided: which of rows 318 to 322 to build (item 11), and whether to record three more proposals (item 17: sub-agent spend in dollars as a plugin feature, "review before the push" in the standing block, the tester brief saying that reports come back as text).
- [unknown] Prior art (1.2) and users beyond the principal (1.4), still open from the demand.
- Automating the enrollment (ledger 325), see "Enrollment" above: paused 2026-11-24 for other work that may change how devvm is developed. Next: the principal forks devvm as `uellue-bot/devvm`; a new session in its clone builds variant A of `setup-bot` (E52 to E57), with gh from GitHub's repository in every VM and a `create` option for the bot VM. This VM (`skills-dev`) has `/dev/kvm`, 8 CPUs, 15 GB RAM, 73 GB free, so devvm can be tested here.
  History (2026-12-08): overtaken. There is no `devvm setup-bot`; the enrolment is Werkstatt's, built as `werkstatt init`, `create` and `add` (the principal's word and what it means for E52 to E57: "History for E52 to E57" in `examples.md`).

## 5. Topic: an adversarial walk-through for security

Carried on 2026-12-08 from the requirements of the kaizen plugin, where the topic was started: `design/requirements.md` of `uellue-bot/skills`, topic "an adversarial walk-through for security (FMEA with a black hat)", at commit `912a739` of the branch `kaizen-0.6.2-clean` (the same text is at `b1088f9` of the branch `kaizen-0.6.2`). The design record cites it as "`design/requirements.md`, topic 'an adversarial walk-through for security'" (`record/debriefs/fmea-workstreams.md`, `fmea-review.md`). Carried here: its part "Scope and classes", which says what Werkstatt's own security analysis covers, what an attacker aims for, and what the findings become; unchanged, marks included. Left out: the walk-through as a feature of the kaizen plugin (its demand, the requirements for the model that plays the attacker, its open questions); commit `2c1a31e` of `kaizen-0.6.2-clean` moved the whole topic to issue uellue-bot/skills#20, where it is kept. Who plays the attacker in Werkstatt's own analysis: section 2.11, "The attacker's side of the security analysis". Not reviewed by a person in this form.

The topic started on 2026-11-27, from the failure-mode analysis of the set-up done by hand (`record/debriefs/fmea-workstreams.md`).

### Scope and classes (principal, 2026-11-30)
- [answered] Scope: what the project adds or controls itself, anything specific to how the kaizen skills, Werkstatt and devvm do things; not sandbox escapes or malware in general.
- [answered] What an attacker who is in aims for, five classes; the first four are the principal's, the fifth and the addition to the second came from the agent and were accepted the same day:
  1. A full Claude session widens its reach: changes settings, removes barriers and safeguards, takes control of remote sessions, gains control of anything exposed through integrations. Chiefly mail, which reaches very far when it is used for authentication or authorization in any way.
  2. Other secrets, such as the GitHub token or the Claude token, and data taken out. A GitHub token reaches beyond the sandbox and can escalate, depending on what it grants; a Claude token can drain budgets and cause trouble for the account if it is used against Anthropic's terms. Data can leave through what a token writes to, such as a public fork.
  3. Effects on the sandbox's host. An instance: a worktree shared with the host, where Git hooks run when Git is also used on it from the host. Any shared folder is looked at with scrutiny.
  4. Commands injected into a Claude session, or Claude tricked into doing something unwanted.
  5. Staying in and spreading: one VM or session leaves something that other VMs or later sessions pick up (a hook in a checkout, a push to a branch another VM pulls, shared settings, an updated plugin). Its defence differs from class 2: a review before anything is picked up, not only a narrower token.
- [answered] What the findings become (principal, 2026-11-30): for others, a recommended setup with a warning, not a hard rule: "If people want to chop off their foot, that's OK if they have been warned. We just don't chop off our own foot or let others chop off our foot, or chop other's foot off if we can avoid it." So binding for our own systems, guarded against harm from others, and never a default that harms others. The principal may still overrule a recommendation for their own work: "but that is a finding and we should work on a solution that is safer and just as convenient." An override is recorded as such a finding, not hidden.
- [answered] Barriers before safeguards, without a "must" for everything (principal, 2026-11-30): "a true barrier is clearly better than just a safeguard. Also, safeguards come with different strengths. E.g. a setting that Claude must actively deactivate, vs an instruction somewhere that Claude quite often just ignores." Each mitigation in the analysis names its kind, and for a safeguard its strength, from strong to weak (agent's proposal, confirmed by the principal the same day: "the scale sounds about right"): a setting the agent would have to change on purpose, leaving a trace outside its reach; the same without such a trace; a check that judges each action (a reviewer, a hook); an instruction in text (`CLAUDE.md`, a skill).
- [answered] The aim is a good trade-off, not perfect safety (principal, 2026-11-30): "not to make it perfectly safe, but to find a good trade-off that doesn't make it less safe than other established practices. People pip install from GitHub all the time, without protection directly on their host." The benchmark for a recommendation is established practice, and a recommendation may not be less safe than it.
- [answered] The ways in (tracker text, packages, skills and plugins, pushes from another VM, shared folders, Remote Control and other ways into a session, the account's integrations, logins left on other machines) are a second axis, not a class. The analysis is laid out as a grid of ways in against classes, so that an empty cell shows.

## 6. Topic: a board for the principal

Interview started 2026-12-09 in the agent machine `werkstatt-dev`, with the principal in the chat, from the issue uellue-bot/werkstatt#95 (filed by the build machine's session the same day, from the debrief of the rollout stretch: "a specific friction was me losing track over the many many issues, comments and PRs"). The principal's decisions are round 120 of the collection (`record/debriefs/fmea-collection.md`). Written by the agent; the principal's words are quoted, the rest is marked.

### Demand
- [answered] The need: at a glance, what waits for the principal, and where; a kanban board is the form chosen for it ("yes exactly!", to the agent's reading). Related, from section 1.1: decisions spread over chat, issue comments and the debrief, with no list of what is open where.
- [answered] What matters most is the workstreams that are active now: "Since there's a lot open, the important bits are workstreams that are currently active."
- [answered] The scale on 2026-12-09: about 50 open issues on `uellue-bot/werkstatt`, 11 on `uellue-bot/devvm`, 25 on `uellue-bot/skills`, plus draft pull requests, upstream pull requests and comments (uellue-bot/werkstatt#95).

### Current solutions
- [answered] Established tool: a GitHub Project (Projects v2). GitHub's documentation (read 2026-12-09, "Adding items to your project"): "you can include issues and pull requests from any organization"; its auto-add workflow adds them "from a repository when they meet specific filter criteria", one repository per workflow. [unknown] Whether issues of repositories owned by a user (`uellue/werkstatt`, `uellue/skills`) can be added is not said there; trying it on the real board resolves it ("let's just try with the actual board").
- [answered] The board exists: the principal made it as `uellue-bot`, https://github.com/users/uellue-bot/projects/1 (2026-12-09), and invited their own account to it, once ("Since we only do that once, we can check it off"; round 123).

### Requirements
- [answered] A card is a workstream: its lead issue on the working tracker, with its other issues and pull requests under it as sub-issues ("yes, perfect!").
- [answered] Columns, a start that is easy to change ("We can start with that"; "sounds good!"): *Backlog* (moved aside until the principal activates it), *Next* (could be picked up), *for the principal*, *agent working*, *waiting on someone else*, *done* (landed on upstream's default branch). [answered] The columns are the options of the Project's single-select field "Status".
- [answered] Who moves the cards: "agents assign labels and people, and that then is reflected in the board." How a label becomes a column is polished as it goes ("ok we 'polish' that as we go"); [answered] to start, the agent's hand-over sets the Status field together with the label or assignee, with no automation of its own ("let's try and add features as needed").
- [answered] Which repositories, to start: "everything in uellue-bot".
- [deferred] Besides: "sth that keeps track of PRs and issues in other repos that are not bot" (open questions below).
- [answered] Where it lives: a Project of `uellue-bot`, linked to the repository `uellue-bot/portfolio` ("yes exactly, I think we found one use"), which puts the portfolio back in use.
- [answered] Terms: those of `GLOSSARY.md` (principal, working tracker, upstream, workstream).
- Acceptance examples: E67 to E69 in `examples.md`.

### Interfaces and safety
- [answered] The machines' token gets the permission for projects, and the guards stay up: "we augment the token and facilitate the necessary tool calls while keeping the guards up." [answered] Since fine-grained tokens of a user offer no permission for projects, this is a second token of the bot, classic, with the scope `project`: "I guess we add a classic token for projects for now?" (round 121; the principal checked GitHub's form). [answered] In `werkstatt-dev` the principal gave it `read:org` and `read:discussion` too, which gh's `gh project` commands ask for: "I've added regardless, doesn't hurt at all here I think" (round 123, recorded as an override).
- [answered] Changing the board (adding a card, setting a field) is a GraphQL mutation, which the reading guard already lets pass; reading the board goes through a new mode of `werkstatt-read` that marks each title by its author, since a card's title can be anyone's text ("perfect!", to the agent's lean).
- [answered] Today the reading guard refuses every GraphQL query (seen 2026-12-09 in `werkstatt-dev`), so no agent machine can read a Project yet.
- [record] A gap to close before the token is widened: the guard checks the gh command groups `status`, `issue`, `pr`, `search`, `release`, `api` and `view` (`enrolment/reading-helper/werkstatt-reading-guard`, `GH_WORDS`), not `project`. `gh project item-list` would print every card's title unmarked once the token may read projects; today the token cannot, so nothing is open yet.

### Open questions
- Issues and pull requests on repositories that are not the bot's (upstreams, other projects): cards on the board directly, or an issue in `uellue-bot/portfolio` that mirrors and tracks each ("not sure if that's the best way to do this"); for the principal, after the trial board shows whether direct cards work.
- [answered by section 7] How the project token reaches a machine: it reaches none; the Disponent holds it, through `werkstatt disponent token project` (round 127, item 341; change `disponent`, decision 8).
- [answered by section 7] Whether the check takes a token with `read:org` and `read:discussion` besides `project`, as the principal gave `werkstatt-dev` (round 123): the check of exactly `project` stays (round 127, item 341; change `disponent`, decision 8).
- Grouping the cards into workstreams (a lead issue with sub-issues), which needs the issues' content; the first filling is one card per open issue or pull request, sorted by author, assignee and label (round 123).
- Who writes to the board in practice: one session, the **Disponent**, not every agent machine (section 7, round 124); whether agent machines need a project token at all follows from section 7.

### The board tools, from the Disponent's use (2026-12-10)

Source: the Disponent's issue uellue-bot/werkstatt#102 and its comment (data, written by the Disponent after grouping the 90 cards with the principal), cut by the agent and accepted by the principal: "yes, with your cut" (round 132).

- [answered] A single-select field of the board (for example "Workstream", which the principal makes in the browser) can be set on a card, and its options listed together with the columns. Making fields or options is not asked.
- [answered] `werkstatt-read --board` shows per card, besides title and Status: labels, assignees, state (open, closed, merged), draft, last updated, and the values of single-select fields; the marks of the title rule stay, and every other value is printed as data.
- [answered] Open issues and pull requests of the bot's repositories without a card are listed.
- [answered] Labels can be set on pull requests of the bot's repositories (today `gh pr edit` of gh 2.46 fails on the removed Projects (classic)).
- [answered] A write takes several items at once, and shows what it would change without writing (`--dry-run`).
- [deferred] Filters of the board's list; removing and ordering cards; a log of moves with the text each rested on; noticing a quiet agent machine: when the Disponent misses them.
- Acceptance examples: E73 to E75 in `examples.md`.

## 7. Topic: the Disponent, one session that keeps the board

Started 2026-12-10 in the agent machine `werkstatt-dev`, with the principal in the chat, after the hand-over of the change `board-reading` on uellue-bot/werkstatt#95 (follow-up there, at the principal's word: "I think the Kanban issue is the right place for follow-up?"). The principal's decisions are round 124 of the collection (`record/debriefs/fmea-collection.md`), items 316 to 333. Written by the agent; the principal's words are quoted, the rest is marked.

### Demand
- [answered] One session keeps the overview and the cards, so that the agent machines do not: "it would just bload context and lead to confusion if every werkstatt VM tries to manage my schedule. Instead, I'd like one dedicated Claude session that keeps an overview and manages the cards."
- [answered] Beyond Werkstatt: "help me manage other upstream repos -- e.g. a nice overview with "ready to merge" PRs that are sitting upstream, such as dependabot updates that passed CI."
- [answered] A monitoring role: "keeping an eye on activities across my projects ... and flagging anything that needs my attention -- for whatever reason." Not the **Watcher**, whose checks are of origin and security [assumed: the line between the two is the agent's].
- [deferred] Private projects, in Werkstatt and outside: the bot invited as collaborator, reading their trackers with a token, adding their items to the board; at the stage of support for private projects (open questions).

### Current solutions
- [record] Today the session that builds a change moves its cards itself (`werkstatt-board`, change `board-reading`); the principal reads GitHub's notifications and the board in the browser.
- [assumed] Claude Code itself offers what the session needs to be reached and to show things: Remote Control, artifacts, scheduled prompts within a session. Which of them work with a token and which need a full login is to be checked (2.2 below, the change's probes).

### Requirements
- [answered] One session at a time: "I'll only have one of these sessions at a time."
- [answered] Its name is **Disponent** (`GLOSSARY.md`): "Disponent it is!"
- [answered] It turns labels and assignees into card moves; its flags, to start, are card moves and labels: "moving and tagging cards will do for now, the rest we figure out interactively!" What needs the principal's attention is worked out in the session: "let's start with that! I guess that is sth I will work out within the Claude session once it exists." The starting list, the agent's: an agent's hand-over or question, a pull request of the principal's waiting, CI red on a default branch, a stranger's issue or comment, an upstream pull request ready to merge, a quiet agent machine.
- [answered] First the session up; what it does is then its instructions: "I think we can first focus on getting such a session up, the rest is then more instructions for that session."
- [answered] How its changes become permanent: "Probably issues, then implementation here, then rollout as usual, then reload / rebuild as needed? The session itself can change its own behavior and file issues, but will not have push rights to any repo." [assumed] Its own memory changes its behaviour until the next rebuild; the instruction text is placed and read-only, and the memory is listed at each start for the principal's review, as in an agent machine.
- [answered] Part of Werkstatt: "when I have Werkstatt deployed on a host, I can also bring up such a VM/container/... easily."
- [answered] Its state is on GitHub: "The board, repos and issue trackers are its most important state, so no problem to reinitialize after a restart."
- [answered] Artifacts: "I think artifacts will be very useful as well, e.g. prepare sth quickly that I can interact with."
- Acceptance examples: E70 to E72 in `examples.md`.

### Interfaces and safety
- [answered] The sandbox: "It doesn't need to be a Werkstatt VM since it will not work on code, will not need root etc. Instead, technically a sandboxed Claude with its own, separate "home folder" for memory, instructions, and scratch"; "Could be Apptainer, could be Docker, a lightweight MicroVM, ... it will not run any heavy load and needs no local privileges -- just network egress, tokens, and local scratch space." Which one is open.
- [answered] Its tokens: "the project management token, and a token that will allow interacting with comments, issue tracker etc would be enough."
- [answered] Its writes: the board, labels, comments on the bot's trackers; upstream repositories are read only, no comments, no merges ("exactly!", to the agent's lean). No push right to any repository.
- [answered] Every read goes through the reading guard and `werkstatt-read` ("yes of course!"). [assumed] It reads more text of strangers than any agent machine (upstream issues, comments, dependabot's pull requests), so the guard is its main barrier against an injected instruction.
- [answered] Two logins: "Give it a token for normal work, and I log in as needed to activate remote control. Then deactivate once I don't need it anymore", in the line of round 15 ("Avoid full logins for Claude. Use token by default, log in only if warranted for remote control ... and then log out again. We should flag any full login sessions we encounter.").
- [answered] Private repositories: tested with a token now; a GitHub App investigated for later, uellue-bot/werkstatt#99.
- [answered] For the tests, the building session may use the project token, the board and its own tokens, and ask for more: "no problem to request additional tokens or permissions for testing, if they make it work better." The principal places a token; nobody is asked to paste one into a machine.

### Open questions
- Which sandbox (container, Apptainer, micro-VM), on which host; for the principal, after the change's proposal compares them.
- [unknown] Which of Remote Control, artifacts and scheduled prompts work with a token alone, and which need the full login; resolved by the change's probes.
- How the Disponent notices what changed: on a timer of its own, or when the principal asks; resolved by trying, in the session.
- Whether the board's columns and the Disponent's flags need labels beyond `release` and `idea` (the machine's instructions: ask before creating a label); in the session.
- Private projects and other people's repositories: the token now, a GitHub App later (#99); at the stage of support for private projects.
- Grouping the cards into workstreams (section 6): "good idea, but later!" — a task for the Disponent once it runs [assumed].

