# Mission A, phase 3: the rest of the families, CI, and the open tasks

Read first: `brief-common.md`, then your `notes.md`, `design.md`, `tasks.md` (phases 1 and 2 were yours).

About the budget: the main session measures the spend from the transcripts. Phase 2 cost about $18 at list price, not the $110 you estimated; do not stop on your own estimate. Work through the list below; the main session stops you if needed.

In this order:

1. **Werkstatt's tests on the other families.** Make `./check.sh` pass in containers of ubuntu:22.04, ubuntu:24.04, ubuntu:26.04, rocky:9 and rocky:10 (your phase-2 list in `notes.md`: `test_update` with git 2.34, `TheRecordIsNotTheRelease…`, the `test_claudes_home` signal test, `test_check_text` on Rocky 9). Find each cause before fixing; a fix in the code where the code is wrong for that family, a fix in the test where the test assumed Debian. Decide git's minimum version from what the supported set ships, and say it in the docs and in the prerequisite check.
2. **The guest network on a Rocky 10 host** (probe P3): find why the guest had no route out, fix in devvm or document, with the probe's commands.
3. **Prune with a shared pool:** devvm checkouts of different versions share one pool; your prune deleted an image another checkout's devvm still named. Make prune keep every base image a VM disk uses (as before) and every image named by a pin of any known table — or, simpler, only images no disk uses and older than N days; your call, as a decision with its test.
4. **CI:** Werkstatt's `check.yml` matrix and devvm's `tests.yml` matrix (lint and unit in containers of each family; oldest and newest gh and Python, Python via uv; e2e on GitHub's Ubuntu runners with one guest per family as far as the 30-minute limit allows). The machine's token cannot push workflow files (no `workflow` scope; do not look for a way around it): keep them in the change folder as files the principal puts in place, with a line in the hand-over saying so. Try them with `act` where it can.
5. **The open tasks:** 4.1 (devvm README, requirements N7 with the new dependencies, accepted in round 137), 5.5 (every Python file parses with 3.9: a test), 5.6 (`design.md` [D 136: 361], `design/plan.md:39`), E83 (the gh minimum: read gh's release notes for the commands Werkstatt uses instead of running old gh against the reading guard).
6. A status comment on #107: what works with evidence, what is left, the CI files for the principal.

- Edit with the Edit or Write tool only (no inline Python, no sed, no heredoc appends). Never `--no-verify`, also not for a local commit: for an archive of uncommitted files use `git stash create` or a scratch copy.
- Before the hand-over: devvm `DEVVM_E2E_REQUIRED=1 tests/run.sh all` and Werkstatt `./check.sh` in your worktrees, last lines in the report and `notes.md`.
