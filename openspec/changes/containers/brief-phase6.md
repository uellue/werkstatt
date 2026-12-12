# Mission B, phase 6: the last rebase, the enrolment trial, and the hand-over

Read first: `brief-common.md`, your `notes.md`, `tasks.md`. The main session measures the spend.

1. **Rebase** both `containers` branches onto the final `distros` of the same repository (devvm `fc4821d` or later; Werkstatt `1b126cd` or later, which adds round 137 to the decision record), after `werkstatt-incoming` on each. Mission A's notes for you are on uellue-bot/devvm#28 (put `--backend` back into the OCI message and its test; the new `virt_install_lock`; the changed libvirt probes in `setup`/`ls`). Make sure Mission A's libvirt start-up probe and your `libvirt_probe` are one mechanism, not two. Force-push your branches.
2. **E96 again:** `tests/vm/enrolment-container.sh` for Podman and Docker at the rebased heads; and one container agent machine with `--image rocky:9`. No GitHub token copied in; the final pushes fail as before.
3. **Whole checks** at the heads you hand over: devvm `DEVVM_E2E_REQUIRED=1 tests/run.sh all`, Werkstatt `./check.sh`.
4. **The hand-over**, as the machine's rule says: one issue on uellue-bot/werkstatt assigned to the principal (`uellue`), titled "Hand-over: Podman and Docker as backends, and GPUs (devvm and Werkstatt)", with two pull requests for the principal to open (compare link; title and description in fenced blocks of their own, the description fenced with four backticks):
   - devvm: `uellue-bot:devvm:containers` into `modama-rdm/devvm` `main`, after Mission A's (uellue-bot/werkstatt#109);
   - Werkstatt: `uellue-bot:werkstatt:containers` into `uellue/werkstatt` `main`, after #106 and Mission A's.
   Each description from `git log` and `git diff --stat` against Mission A's branch (what this adds on top), grouped by area, nothing left out; a part for people (what changes for a user, the GPU test on Monday with `design/runbooks/gpu-monday.md`, the CI patch to apply by hand), then the part for agents (verification with commands and outputs, reviews 1 to 3 and the hallway test with their files, what was not verified, every accepted lean implemented or deviated and why, the open questions with leans: Q2 to Q9 and the principal's items 92 to 94, 98, 99, 101 as the session numbered them: Docker machines beside agent machines; a tool that does not answer; tini from EPEL and catatonit; libvirt outside its group). Run both through `tools/check_private_data.py`. Link it from #108.

Edit with the Edit or Write tool only. Never `--no-verify`. Do not open pull requests yourself.
