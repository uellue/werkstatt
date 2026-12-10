# Tasks of the board's reading and writing

## 1. Tests, written to fail first

- [x] 1.1 (Half done: gh's project commands refuse a token with only `project`, so their output was not probed, and the guard now denies them all; cards from `uellue/*` and `modama-rdm/*` not probed yet. `probes.md`.) Probe, once the principal sent a project token into `werkstatt-dev`: what `gh project item-add` and `item-edit` print with and without `--format json`, and whether a card from `modama-rdm/devvm` and one from `uellue/skills` can be added. Verified by: the outputs in `probes.md`.
- [x] 1.2 `tests/test_reading_guard.py`: `gh project item-list`, `view`, `list`, `field-list`, an unknown subcommand, `item-add --format json` denied; `item-add` and `item-edit` pass; the note line of kind "gh project read". Verified by: they fail on the guard of `main`.
- [x] 1.3 `tests/test_reading_helper.py`: board mode on recorded answers: a card opened by the principal, one by the bot (E69, `[data]`), one renamed by the bot (withheld), a draft card, a Status with an escape sequence, a second page of items, an unreadable card. Verified by: they fail without the mode.
- [x] 1.4 Tests of `werkstatt-board` with a stub gh: add, status, an unknown column, the token only in the environment of gh (E68). Verified by: they fail without the command.
- [x] 1.5 `tests/test_werkstatt.py`: `project-token` with a stub API: scopes exactly `project` accepted and sent on standard input; `repo,project` refused; the token in no argument and no output. Verified by: they fail without the subcommand. (These tests moved to `werkstatt disponent token project`, class `Disponent`, with the change `disponent`.)

## 2. The code

- [x] 2.1 The guard (decision 3). Verified by: 1.2 passes.
- [x] 2.2 Board mode (decisions 4 to 7). Verified by: 1.3 passes.
- [x] 2.3 `werkstatt-board` (decisions 8, 10). Verified by: 1.4 passes.
- [x] 2.4 `werkstatt project-token` and the receiver in the machine (decisions 8, 9). Verified by: 1.5 passes. (Replaced by `werkstatt disponent token project` and the Disponent's starter, change `disponent`, decision 8.)

## 3. Text

- [x] 3.1 README: giving a machine the board; `werkstatt-read --help`. Verified by: a reread as a reader who has not seen this change.

## 4. Review and hand-over

- [x] 4.1 The whole `./check.sh`. Verified by: its last line.
- [x] 4.2 Review by an agent that did not write it, on Fable 5.2, with the diff, `design/requirements.md` section 6 and the brief of `CODING_STANDARDS.md` of `uellue/skills`. Verified by: its report in `review.md`, each finding answered.
- [x] 4.3 The harmless inputs of the proposal, in `werkstatt-dev`. Verified by: the note on `uellue-bot/werkstatt#95`.
- [ ] 4.4 Hallway test (kaizen hallway-test) with the scenarios, before archive. Verified by: `hallway-test.md`.
