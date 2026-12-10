# Proposal: the board's fields, and a richer board read

## For people

**Built:**
- `werkstatt-board field uellue-bot 1 Workstream devvm uellue-bot/devvm#12 …` sets a single-select field of the board, such as Workstream, on one or more cards. A field or option the board does not have is refused, with what it offers listed.
- `werkstatt-board fields uellue-bot 1` lists the fields and their options. It only reads: fields and options are made in the browser, and no command changes them.
- `status` and `add` take several items too, and every write has `--dry-run`, which prints per item the current value and the new one and writes nothing. With several items, all are checked first: if one is wrong, nothing is written.
- `werkstatt-read --board` shows per card its labels, assignees, state (open, closed, merged, draft), last update and field values, and then, apart, the open issues and pull requests of the bot's repositories that have no card.
- Labels on pull requests: `gh issue edit 42 --add-label …` with the pull request's number works where `gh pr edit` fails. The Disponent's instructions now say so.

**For you:** nothing to do. The Disponent picks up its new instructions with the next image build (`werkstatt disponent stop`, then `start`). One real write was made on the board while testing: the card `uellue-bot/devvm#12` got Workstream *devvm*, matching its label `ws:devvm` (`probes.md`).

**Limits:** the list of items without a card comes from GitHub's search, whose index lags behind: an item just opened may be missing. Only single-select fields can be set.

**To decide:** nothing blocking. The leans are in `design.md`, each marked as the agent's.

## For agents

Not reviewed by a person. `Refs uellue-bot/werkstatt#102`. Requirements: `design/requirements.md`, section 6, "The board tools, from the Disponent's use (2026-12-10)"; decision [D 132: 352]; examples E73 to E75.

## Why

- **Need:** the Disponent grouped 90 cards into workstreams with the principal and could not put the groups on the board, see them per card, or label pull requests (uellue-bot/werkstatt#102, the Disponent's issue and comment, data).
- **The cut** is the principal's: into this change the field, the list of fields, richer card lines, labels on pull requests, items without a card, several items per call and a dry run; filters, removing and ordering cards, a move log and quiet agents later [D 132: 352].

## What Changes

- `enrolment/reading-helper/werkstatt-board`: the verbs `field` and `fields`; several items and `--dry-run` for `add`, `status`, `field`; all items checked before a write. The `status` arguments may take the column first.
- `enrolment/reading-helper/werkstatt-read`: board mode prints labels, assignees, draft, last update and field values per card, and the open items without a card.
- `enrolment/disponent/instructions.md`: the new verbs, a dry run first for several items, `gh issue edit` for pull requests.
- README, `docs/reading-helper.md`, `docs/disponent.md`.
- Tests: `tests/test_board.py`, `tests/test_reading_helper.py`, `tests/test_reading_guard.py`, `tests/test_disponent.py`.

The reading guard is unchanged: the new forms pass it already, as its tests now show.

## Examples

- E73, E74, E75 (`design/examples.md`), each with a scenario in this change's specs.

## Premises nobody confirmed

- That GitHub's search with `user:OWNER` covers the issues of the bot's forks: seen for the three forks and four other repositories on 2026-12-10 (probe P3), not documented.
- Whether the `ws:…` labels stay beside the field Workstream: the instructions name only the field (design, decision 9).

## Harmless inputs the real flow must refuse or report

- `werkstatt-board field uellue-bot 1 Workstream kernel uellue-bot/devvm#12 --dry-run`: refused, the options listed, exit 1, nothing written.
- `werkstatt-board status uellue-bot 1 nonsense uellue-bot/devvm#12 --dry-run`: refused with the columns (probe P2).
