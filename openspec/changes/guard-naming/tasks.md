# Tasks of the change guard-naming

## 1. Tests, written to fail first

- [x] 1.1 `tests/test_reading_guard.py`, class `Naming`: the issue's three cases and their variants pass; the adversarial forms are denied; the old lists keep their verdicts. Verified by: on the guard of `main`, all 13 allowed forms and 11 of the refused forms fail (design, decision 4).

## 2. The code

- [x] 2.1 The reader of simple commands and here-documents, the narrowing, the Python judge (decisions 1 to 3). Verified by: 1.1 passes.
- [x] 2.2 The stricter forms (decision 4). Verified by: 1.1 passes.

## 3. Text

- [x] 3.1 `docs/reading-helper.md`, "What passes the hook"; the guard's docstring. Verified by: a reread as a reader who has not seen this change.

## 4. Review and hand-over

- [ ] 4.1 Review by an agent that did not write it, briefed to find a command that reads tracker text and passes. Verified by: `review.md`, each finding answered with a test.
- [ ] 4.2 The whole `./check.sh`. Verified by: its last line.
- [ ] 4.3 The harmless input of the proposal, in `werkstatt-dev` after the next enrolment. Verified by: a line in the denials log.
