# Tasks

## 1. Tests first

- [x] 1.1 `tests/test_upgrade.py`: enrolled at one commit, then at a later one; the refusals (not a fast-forward, a remote or branch as argument, no record, no source in the record, another ref, the bot's remote, `--to` of a commit that is not the tip); what is shown; `--check`; a session's files stay
- [x] 1.2 `tests/test_enrol.py`: the record's source lines; `enrolment/placed` against the steps' lists
- [x] 1.3 `tests/test_werkstatt.py`: `create` writes the source lines, `add` keeps them

## 2. Build

- [x] 2.1 `enrolment/commands/werkstatt-upgrade`, placed by `place.d/10-machine`
- [x] 2.2 `enrolment/placed`; the record's lines in `place.d/10-machine`
- [x] 2.3 `bin/werkstatt`: the two lines of the machine's parameter file
- [x] 2.4 `werkstatt-loaded --memory`; `enrolment/enrol`'s last lines with a stored token
- [x] 2.5 README, `docs/machine.md`
- [x] 2.6 Two lines in `enrolment/instructions.d/10-werkstatt.md`, a proposal for the principal (a commit of its own)
- [x] 2.7 Review by an agent that did not write it
- [x] 2.8 A trial in an agent machine: enrolled at a commit of `stable`, then `werkstatt-upgrade` to a later one (`tests/vm/machine-upgrade-trial.sh`, record in `trials.md`; the principal, 2026-12-16, item 234: "trial of course")
- [ ] 2.9 Hallway test
