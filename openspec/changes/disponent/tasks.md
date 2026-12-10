# Tasks of the Disponent

## 1. Probes and tests, written to fail first

- [ ] 1.1 Probes P1, P2, P5 in `werkstatt-dev` (`design.md`). Verified by: their outputs in `probes.md`.
- [ ] 1.2 Probes P3 and P4, with the principal. Verified by: their outcome in `probes.md`.
- [ ] 1.3 `tests/test_werkstatt.py`: `werkstatt disponent start|stop|login|logout|status` with a stub container tool. The tokens appear in no argument and no output. `status` reports a full login. Verified by: they fail without the subcommand.
- [ ] 1.4 A test that the image's managed settings hold the guard's hook and `allowManagedHooksOnly`. Verified by: it fails without them.

## 2. The code

- [ ] 2.1 `enrolment/disponent/`: the container definition, the managed settings, the starter (decisions 2, 3, 6).
- [ ] 2.2 `enrolment/disponent/instructions.md`: the Disponent's instruction text (requirements section 7; decision 7).
- [ ] 2.3 `bin/werkstatt disponent` (decisions 4, 5).
- [ ] 2.4 `werkstatt project-token` targets the Disponent (decision 8).

## 3. Text

- [ ] 3.1 README and `docs/disponent.md`.

## 4. Review and hand-over

- [ ] 4.1 The whole `./check.sh`.
- [ ] 4.2 Review by an agent that did not write it.
- [ ] 4.3 The harmless inputs of the proposal, on the trial container.
- [ ] 4.4 Hallway test, then the pull request draft for the principal.
