# Mission B, phase 5: the hallway test's findings

Read first: `brief-common.md`, your `notes.md`, `design.md`, and the hallway record `/home/dev/werkstatt/.worktrees/containers/design/hallway/2026-12-12-containers.md` (commit it with your work; add under each bug what fixed it, its test, and "what would have caught this"). The main session measures the spend.

Fix in devvm's `containers`, tests first (fetch and rebase onto `origin/distros` first if Mission A pushed more; `werkstatt-incoming` before, as before):

1. Bug 1 with the new lean of item 98: `create` refuses when an installed container tool does not answer, naming why and a setting that leaves a tool out on purpose (your design; the host where the user is not in `docker` must have a clear way on). Update review 2's answer to 4a, the requirements (F16) and spec.
2. Bug 2: an unreachable libvirt hides only libvirt's machines, as Podman and Docker do; an agent-machine check that cannot ask libvirt must still never treat a machine as ordinary (keep review 1's finding 1 closed; test both).
3. Bugs 3 to 7, and from "Surprises and gaps": prune and the README agree (your call which changes), `status -v` without raw JSON, "VM:" headings, the `ssh -A` advice, `ip` help, the ':' refusal before the size block with the way on, the Docker base-image README line, the README section on what a rootless Podman machine reaches, a duplicate marked in `ls -a`, Ctrl-C during create (a message and the way on, or cleanup). Leave out what would be speculative; say so.
4. Whole checks: devvm `DEVVM_E2E_REQUIRED=1 tests/run.sh all`, Werkstatt `./check.sh`.
5. A status comment on #108.

Edit with the Edit or Write tool only: no sed, no Python or heredoc edits, also for appending (this slipped in phases 2 and 4). Never `--no-verify`.
