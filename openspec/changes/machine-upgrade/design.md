# Design: `werkstatt-upgrade`, an agent machine moves itself to the newer release

Not reviewed by a person. The principal's decisions are quoted as theirs (`uellue-bot/werkstatt#94`, last comment, items 226 to 228 of 2026-12-16); the rest is an agent's proposal.

## The principal's decisions

- **226 Inside the machine:** "I'd run an update of a VM from within the VM, since there it knows the context and can merge/reconcile incoming stuff with whatever is present within the VM." The session offers it when a newer release exists and runs it on the principal's yes in the chat: "yes sounds perfect, like kaizen:update".
- **227 The overview from the host** (`werkstatt status`) is a later piece; this change does not build it.
- **228 No salvage command:** "I'd rather invest in making rebuilds cheap".
- From the issue: only the tip of `stable` of the upstream the machine was enrolled from, as a fast-forward of the enrolled commit, refused otherwise as `werkstatt-update` refuses; the remote and the branch from the enrolment's record, never from an argument.

## Decisions (agent's, reversible)

- **1 The name `werkstatt-upgrade`.** In the form of the machine's other commands (`werkstatt-read`, `werkstatt-done`). Not `werkstatt-update`, which is the workstation's command and does something else; `GLOSSARY.md` lists "renewal" and "refresh" to avoid, for **Rotation**.
- **2 Where Werkstatt came from is in the record.** `werkstatt create` writes `werkstatt_remote=https://github.com/OWNER/REPO` and `werkstatt_ref=REF` (from `--werkstatt` or `WERKSTATT_ENROL_SOURCE`, default `https://github.com/uellue/werkstatt@stable`) into the machine's parameter file; `werkstatt add` keeps them; `place.d/10-machine` copies them into `/etc/werkstatt/enrolment` when both are well-formed, and says so when not. devvm copies the parameter file unread, so devvm does not change. The command follows only a ref `stable` and refuses a remote that the bot owns, where the machine's token could move `stable` itself and the barrier would be gone.
- **3 Shown, then approved, then run.** Without an option it shows and, on a terminal, asks for a typed `yes`; without a terminal it ends with the line `werkstatt-upgrade --to FULL-ID`. `--to` takes only the id that is still the tip of `stable` after a fresh fetch: if `stable` moved between the showing and the yes, it refuses and shows anew. The principal's "yes" in the chat is the approval; the instruction line says so.
- **4 The fetch** goes into a fresh temporary bare repository, the whole history of `stable` (no `--depth`, so that the fast-forward can be checked), only over https, with git's system and global configuration off. Nothing of it stays.
- **5 The tree** is unpacked as root where devvm unpacks it, `/var/lib/devvm/enrolment/<commit>`, owned by root, not writable by the machine's user; the machine half runs from there as devvm runs it (row I3 of the enrolment interface), with the record's machine name, checkouts and upstreams and devvm's parameter file `/var/lib/devvm/enrolment/params`. No Claude token is sent: the stored one is kept.
- **6 Reconciling.** `enrolment/placed` lists the files the enrolment places (a test checks it against the steps). After the machine half ended well, each file the old commit's list names and the new one's does not is removed with `sudo rm`, only under `/etc/claude-code/`, `/etc/werkstatt/`, `/opt/werkstatt/bin/` and `/usr/local/bin/werkstatt-*`. A plugin of the old `enrolment/installs` that the new one does not list is uninstalled, and its marketplace removed when no listed plugin uses it. Packages, Node.js, OpenSpec, pre-commit and gitleaks stay: other software may use them. What a session made (worktrees, branches, memory, scratch files, the accepted tips) is not touched: none of it is in the list. The settings drop-ins and the instruction text are already replaced whole by `30-claudes-home` and `40-reading-helper` (`tests/test_claudes_home.py`, "placed again").
- **7 What is shown:** the commits between the two; the diff of `enrolment/instructions.d/` (Werkstatt's lines), of the two settings templates, of `enrolment/installs` and of `enrolment/kaizen.pin` (plugin pins; with a moved kaizen pin, the standing instructions follow); the names of the changed commands and steps; the files and plugins that will be removed; and that each repository's rules are taken anew from upstream's default branch. Everything is printed as printable ASCII.
- **8 The auto memory** is listed at the end by `werkstatt-loaded --memory`, the same lines as at the start of each session, for the principal's review.
- **9 Root parts with sudo,** as the enrolment's machine half does (`sudo -n`); the command itself runs as the machine's user.

## The review of the build

An agent that did not write the branch (Sonnet 5.5; the plan asks for a guard's review on another model than the builder's) reviewed it on 2026-12-16, 8 findings, no vulnerability. Fixed: a failed move could not be resumed, since `10-machine` writes the new commit into the record first (`/var/lib/devvm/enrolment/upgrade-pending` now holds the old commit until all is done; finding 1); plugin and marketplace names from `enrolment/installs` checked as names and printed escaped (2); a fetch that times out, and `fetch.fsckObjects` (3); the machine's name checked (4); a skipped step said (5); `..` in `enrolment/placed`; the docs (8). Two runs at once were not locked out (6): fixed afterwards, each run but `--check` holds a `flock` on `/var/lib/devvm/enrolment` until it ends, and a second is refused. Left: no test runs the real placing steps through the upgrade (7: the steps' second run is tested in `test_claudes_home.py` and `test_enrol.py`, and `enrolment/placed` against the steps' lists; the trial in a machine is task 2.8).

## Open questions

- **1 The workstation's record stays at the old commit.** devvm keeps the commit of the last `setup-dev` (`DEF_DIR/enrolment`); a later `devvm -n VM setup-dev` or `werkstatt add` runs the old commit again and moves the machine back. The command says so in its last lines, with `--enrol-commit NEW`. Whether `werkstatt add` and `werkstatt status` (item 227) should read the machine's record is for the principal.
- **2 Machines enrolled before this change** have no `werkstatt_remote` in their record: the command refuses and names `devvm -n VM setup-dev --enrol-commit ID` on the workstation, after the two lines are added to `~/.config/werkstatt/machines/VM.params`. Their old commit has no `enrolment/placed`, so their first upgrade removes no file (it says so).
- **3 When the session looks.** The proposed instruction line has the session run `werkstatt-upgrade --check` at the start of work; a SessionStart hook would do it without the session, at the cost of a fetch at every start. Not built.

## Model

Built by Opus 5.5 (code of a piece that guards: the enrolment); reviewed by an agent that did not write it (plan, section 5).
