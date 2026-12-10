# Proposal: the board, read and written from an agent machine

## For people

**Built:**
- The reading guard denies `gh project` reads. Once a machine holds a token for projects, `gh project item-list` would otherwise print every card's title with no mark of whose it is.
- `werkstatt-read --board OWNER NUMBER` lists the board's cards: repository and number, kind, state, the Status column, and the title marked by the helper's title rule. It prints no bodies or comments; to read a card, read its issue with the helper as before.
- `werkstatt-board` writes the two things a hand-over needs: add a card, and set its Status.
- On the workstation, `werkstatt disponent token project` prints the link to GitHub's form for a classic token with only the scope `project`, reads the token without echo, checks its scope, and keeps it for the Disponent, which holds it apart from gh's token. Agent machines get none (change `disponent`, decision 8; this change first sent it into a machine with `werkstatt project-token -n NAME`, now removed).

**For you:** you make one classic token per machine in the bot's browser profile. Agents add a card and move it when they hand a workstream over. You read the board in the browser as before.

**Limits:** a safeguard, not a barrier: the agent is root in its machine and can read the token's file. A classic token cannot be limited to one board; it reaches every project of `uellue-bot` (today one).

**To decide:** nothing blocking. Four leans are in `design.md` (decisions 3, 5, 6 and 8), each reversible.

## For agents

Not reviewed by a person. `Refs uellue-bot/werkstatt#95`. Requirements: `design/requirements.md`, section 6; decisions [D 120: 300–307], [D 121: 308]. Not a piece of `design/plan.md`, section 3: a new piece, built by its section 5.

## Why

- **Need:** at a glance, what waits for the principal, and where; a card is a workstream; agents set labels and assignees and the board follows (section 6).
- **The guards stay up** [D 120: 300]: writes pass as mutations, reads go through the helper [D 120: 305].
- **The token:** GitHub offers the permission for projects of a user only to classic tokens [D 121: 308].
- **Persona:** the manager (`design/stakeholders.md`), who loses track over many issues, comments and pull requests.
- **What the request named:** "a Kanban board". I read it as one solution to the need above, which the principal confirmed ("yes exactly!"). Tracking items outside `uellue-bot` is deferred (section 6, open questions).

## What Changes

- `enrolment/reading-helper/werkstatt-reading-guard`: every `gh project` call and `projectsV2` reads through `gh api` are denied (stricter than first proposed, after the review).
- `enrolment/reading-helper/werkstatt-read`: a board mode.
- `enrolment/reading-helper/werkstatt-board`: new, two writes, through GraphQL mutations; placed by `enrolment/place.d/40-reading-helper`, checked by `werkstatt-done`.
- `bin/werkstatt`: the check of the project token, used by `werkstatt disponent token project` (change `disponent`); the subcommand `project-token`, which sent it into a machine, is removed.
- README and `docs/reading-helper.md`: the board.

Behaviour towards the user that changes: a session's `gh project` reads are refused with the hint to the helper; the principal has one more token per machine to make and renew.

## Examples

- E67, E68, E69 (`design/examples.md`), each with a scenario.

## Premises nobody confirmed

- That a classic token with only `project` can read the issues and pull requests on a board when their repositories are public (agent's reading of GitHub's documentation; the first card shows it).
- That `gh project item-add` and `item-edit` print no title. Probed in task 1.1, before the guard lets them pass.
- That cards from repositories of the user `uellue` can be added (section 6, `[unknown]`; the first upstream card shows it).
- The leans of `design.md` marked as the agent's.

## Harmless inputs the real flow must refuse or report

- In a session of an agent machine: `gh project item-list 1 --owner uellue-bot`. The hook must deny it, and the hook's note file gets one line of kind "gh project read".
- On the board: a card whose issue the bot opened. `werkstatt-read --board` must print its title as `[data]`.

Where noted: the hand-over of this change on `uellue-bot/werkstatt#95`.
