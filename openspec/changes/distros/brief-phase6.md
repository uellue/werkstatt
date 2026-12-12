# Mission A, phase 6: the virt-install race, and the hand-over

Read first: `brief-common.md`, your `notes.md`, `tasks.md`. The main session measures the spend.

1. **Two creates at once** fail with virt-install's "pool 'boot-scratch' already exists" / "has asynchronous jobs running" (hallway test and your phase 5 on a fresh Ubuntu 24.04 host). Werkstatt may make machines in parallel. Find the cause, fix it (a lock around the part that races, or a way that avoids the shared pool), with a test that fails before; verify with two parallel creates on a fresh nested host. Push.
2. **The hand-over (task 7.4)**, as the machine's rule says: one issue on uellue-bot/werkstatt assigned to the principal (`uellue`), titled "Hand-over: more distributions as host and guest (devvm and Werkstatt)", holding two pull requests for the principal to open, each with the link to GitHub's compare page, the title and the description in fenced blocks of their own (the description fenced with four backticks):
   - devvm: `uellue-bot:devvm:distros` into `modama-rdm/devvm` `main`;
   - Werkstatt: `uellue-bot:werkstatt:distros` into `uellue/werkstatt` `main`; say that the branch also holds round 136 and the archive of `board-fields` (uellue-bot/werkstatt#106), so #106 goes first.
   Each description starts from `git log` and `git diff --stat` against its base, grouped by area, nothing left out; a part for people (what changes for a user, what to do after the merge: the CI files in `openspec/changes/distros/ci/` to put in place by hand, since the bot cannot push workflows), then the part for agents (what was verified with which command and output, the reviews and the hallway test with their files, what was not verified, the new dependencies accepted in round 137, the decisions still open with their leans: decision 19 shipped keys; Ubuntu 24.04 with the share; E83 gh's minimum). Lists every accepted lean: implemented as agreed, or deviated and why. Run both texts through `tools/check_private_data.py`. Mission B's pull requests follow later and build on these; say so.
3. A last whole check of both repositories at the heads you hand over; the outputs in the issue's part for agents.

Edit with the Edit or Write tool only. Never `--no-verify`; do not rewrite pushed history. Do not open pull requests yourself.
