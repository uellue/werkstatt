# Tasks of the board's fields

## 1. Probes and tests, written to fail first

- [x] 1.1 Probe labels on a pull request: `gh pr edit` and `gh issue edit` with the pull request's number, on a throwaway label removed right after. Verified by: P1 in `probes.md`.
- [x] 1.2 `tests/test_board.py`: `field` (E73), `fields`, several items, `--dry-run`, an unknown field or option, a field that is not single-select, one item not found, a write refused partway, a value already set, names escaped and quoted, only the two mutations. Verified by: 21 of 29 failed before the code.
- [x] 1.3 `tests/test_reading_helper.py`: labels, assignees, draft, last update and field values per card (E74), names escaped and quoted, more than a page counted, items without a card (E74), the search short of its count, refused, and paged. Verified by: they failed before the code.
- [x] 1.4 `tests/test_reading_guard.py`: the new `werkstatt-board` forms and `gh issue edit` on a pull request pass (E75). Verified by: they pass on the unchanged guard, as they should.
- [x] 1.5 `tests/test_disponent.py`: the instructions name `gh issue edit` for pull requests, `werkstatt-board field`, `fields` and `--dry-run`. Verified by: it failed before the text.

## 2. The code

- [x] 2.1 `werkstatt-board` (decisions 1 to 5). Verified by: 1.2 passes; P2.
- [x] 2.2 Board mode of `werkstatt-read` (decisions 6, 7). Verified by: 1.3 passes; P3.

## 3. Text

- [x] 3.1 `enrolment/disponent/instructions.md` (decisions 8, 9). Verified by: 1.5 passes.
- [x] 3.2 README, `docs/reading-helper.md`, `docs/disponent.md`, the `--help` of both commands. Verified by: a reread as a reader who has not seen this change.

## 4. Review and hand-over

- [x] 4.1 The whole `./check.sh`. Verified by: its last line.
- [x] 4.2 Review by an agent that did not write it (the change holds a write to the board). Verified by: `review.md`, each finding answered.
- [ ] 4.3 The Disponent tries the new verbs after the next image build; follow-up on uellue-bot/werkstatt#102.
