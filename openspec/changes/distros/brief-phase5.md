# Mission A, phase 5: the hallway test's findings

Read first: `brief-common.md`, your `notes.md`, `design.md`, and the hallway record `/home/dev/werkstatt/.worktrees/distros/design/hallway/2026-12-12-distros.md` (commit it with your work; add under each bug what fixed it, its test, and "what would have caught this"). The main session measures the spend.

Fix in devvm's `distros`, tests first, and verify on real nested hosts (an Ubuntu 24.04 and a Rocky 9 workstation made as the tester did; name them `wk-a-…`, remove them afterwards):

1. Bug 1 with the lean in the record (Ubuntu 24.04 stays supported with the share: when the live snapshot is refused, take "clean" while the VM is off, with one line saying so; the README's prerequisites line says it). Then bug 3: `reset` to a snapshot taken while off must wait for ssh like `start` does and must not print a clock error that is expected; check `stop` afterwards.
2. Bug 2: find the cause of the silent exit 1 of `status`, `push`, `fetch` on Ubuntu 24.04 without a share; fix with a test that fails before.
3. Bugs 4 and 5: `setup` checks the prerequisites as the README says; on Rocky, libvirt installed but not running is named with the `systemctl` command; `ls -a` does not exit 0 with a raw libvirt error. Add E80's case "installed but not running" to the examples.
4. Bugs 6 to 8, and from "Surprises and gaps": where a bad `DEVVM_IMAGE` is set, the osinfo message, a repeated `family=`, `prune`'s reasons, `ssh`/`cp` to a stopped VM naming `devvm start`, `~/.local/bin` on Ubuntu's non-login PATH (README or install.sh), curl's meter in logs, `install.sh`'s first-install message. For bug 6: on this branch, the message must not name an option the branch lacks; Mission B's branch adds `--backend` and will adjust it when it rebases (note it on uellue-bot/devvm#28). Leave out what would be speculative (the RAM warning, Debian's sha512): say so in the record.
5. Whole checks: devvm `DEVVM_E2E_REQUIRED=1 tests/run.sh all`, Werkstatt `./check.sh`; push; a status comment on #107; a note on uellue-bot/devvm#28 for Mission B's next rebase.

Edit with the Edit or Write tool only. Never `--no-verify`; commit only when the fast check exits 0; do not rewrite pushed history.
