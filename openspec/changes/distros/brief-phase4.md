# Mission A, phase 4: the review's findings, and real enrolments

Read first: `brief-common.md`, your `notes.md`, `design.md`, `tasks.md`, and `review-1.md` in this folder (commit it with the change, your answer under each finding). The main session measures the spend.

1. Fix, tests first, each answered in `review-1.md`: 1 (pin the Docker and gh keys: fetch and verify the fingerprints yourself from the vendors' published documentation, do not take the review's as given; your choice between a fingerprint check and shipping the key file, as a decision; `--proto =https --proto-redir =https`), 2 (unit tests with stubbed `run`, the mutations named must fail), 3 (SPEC checked before `[token]` through a devvm entry point that creates nothing), 4, 5 (refuse credentials in the URL, hint `~/.netrc`), 6, 7, 8 (a lock on the base image file), 9 (align the CI files).
2. Real agent-machine enrolments on rocky:9 and ubuntu:24.04 guests here (Mission B's `tests/vm/enrolment-container.sh` on its branch shows how a whole enrolment is run as a trial; for VMs see `tests/vm/enrolment-whole.sh` on yours). Do not copy this machine's GitHub token into the test machines: the pushes at the end fail without one, as in Mission B's trial, and that is expected.
3. Whole checks: devvm `DEVVM_E2E_REQUIRED=1 tests/run.sh all`, Werkstatt `./check.sh`; last lines in the report and notes.
4. A short status comment on #107.

Mission B is rebasing devvm's `containers` onto your `distros`; push your fixes promptly and do not rewrite pushed history of `distros` (add commits).

Edit with the Edit or Write tool only. Never `--no-verify`; commit only when the fast check exits 0.
