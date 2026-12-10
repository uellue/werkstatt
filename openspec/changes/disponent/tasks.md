# Tasks of the Disponent

## 1. Probes and tests, written to fail first

- [x] 1.1 Probes P1 and P2 in `werkstatt-dev` (`design.md`). Verified by: their outputs in `probes.md`.
- [x] 1.2 Probes P3, P4 and P5, with the principal. Verified by: their outcome in `probes.md`.
- [x] 1.3 `tests/test_werkstatt.py`: `werkstatt disponent start|stop|attach|status` with a stub container tool. The tokens appear in no argument and no output. `status` reports a full login. Verified by: they fail without the subcommand.
- [x] 1.4 A test that the image's managed settings hold the guard's hook and `allowManagedHooksOnly`. Verified by: it fails without them.

## 2. The code

- [x] 2.1 `enrolment/disponent/`: the container definition, the managed settings, the starter (decisions 2, 3, 6).
- [x] 2.2 `enrolment/disponent/instructions.md`: the Disponent's instruction text (requirements section 7; decision 7).
- [x] 2.3 `bin/werkstatt disponent` (decisions 4, 5).
- [x] 2.4 `werkstatt project-token` removed; `werkstatt disponent token project` keeps the board's token for the Disponent (decision 8).

## 3. Text

- [x] 3.1 README and `docs/disponent.md`.

## 4. Review and hand-over

- [x] 4.1 The whole `./check.sh`.
- [ ] 4.2 Review by an agent that did not write it.
- [x] 4.3 The harmless inputs of the proposal: the guard's denial (P2), the push refused on the principal's host with the real token, the full login reported (P4 and the hallway test); `probes.md`.
- [x] 4.4 Hallway test (`hallway-test.md`); the pull request draft for the principal follows.
