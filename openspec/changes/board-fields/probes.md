# Probes of the board's fields

In `werkstatt-dev`, 2026-12-10, gh 2.46.0 (Debian 2.46.0-3), the branch's tools run from the checkout. The board is https://github.com/users/uellue-bot/projects/1, in use by the Disponent. Not reviewed by a person.

## Every write made

1. 16:22 UTC, gh's own token (the bot's): `gh issue edit 42 -R uellue-bot/werkstatt --add-label ws:release-install`, then `--remove-label ws:release-install`. Both status 0. Pull request 42 had no label before and has none after.
2. 16:23 UTC, the same token: `gh issue edit 42 -R uellue-bot/werkstatt --add-assignee uellue-bot`, then `--remove-assignee uellue-bot`. Both status 0; no assignee before and after.
3. 16:27 UTC, the project token: `werkstatt-board field uellue-bot 1 Workstream devvm uellue-bot/devvm#12`. Before it, the card had no Workstream (dry run: `"Workstream" none -> "devvm"`); the issue carries the label `ws:devvm`, which the Disponent set, and the Disponent's issue (#102, data) says the field's options are the labels' names without the prefix. The value was left in place: it is the one the Disponent intends, and `werkstatt-board` cannot clear a field. A dry run afterwards: `"Workstream" "devvm", unchanged`.

Nothing else was written: every other `werkstatt-board` call below ran with `--dry-run` or was refused before writing.

## P1: labels on a pull request

- `gh pr edit 42 -R uellue-bot/werkstatt --add-label ws:release-install`: status 1, `GraphQL: Projects (classic) is being deprecated in favor of the new Projects experience, see: https://github.blog/changelog/2024-05-23-sunset-notice-projects-classic/. (repository.pullRequest.projectCards)`; no label was set (read back with `gh pr list --json number,labels`).
- `gh issue edit 42 …` with the pull request's number: works for labels and assignees (writes 1 and 2), prints the pull request's address only. It passed this machine's enrolled reading guard, and the branch's guard passes it too (`tests/test_reading_guard.py`, `PROJECT_ALLOWED`).

## P2: werkstatt-board on the real board

- `werkstatt-board fields uellue-bot 1`: status 0; 14 fields; single-select: "Status" (Backlog, Next, for the principal, agent working, waiting on someone else, done) and "Workstream" (release-install, try-outs, tokens-access, guards, devvm, kaizen-plugin, checks-hooks); the other 12 named.
- `werkstatt-board field uellue-bot 1 Workstream devvm uellue-bot/devvm#12 uellue-bot/devvm#11 --dry-run`: status 0, both `"Workstream" none -> "devvm"`, "Dry run: nothing was written."
- `werkstatt-board field uellue-bot 1 Workstream kernel uellue-bot/devvm#12 --dry-run`: status 1, the seven options listed, "Nothing was written."
- `werkstatt-board status uellue-bot 1 nonsense uellue-bot/devvm#12 --dry-run`: status 1, the six columns listed.
- `werkstatt-board status uellue-bot 1 Backlog uellue-bot/devvm#12 uellue-bot/devvm#99999 --dry-run`: status 1, GitHub's "Could not resolve to an issue or pull request with the number of 99999", nothing written.
- `werkstatt-board status uellue-bot 1 Backlog uellue-bot/devvm#12 uellue-bot/werkstatt#42 --dry-run`: status 0, both unchanged. The project token reads `projectItems` of an issue and of a pull request.

## P3: werkstatt-read --board on the real board

- The first runs failed closed, each with status 1 and nothing printed: GitHub refuses the fragments on `Bot` and `Mannequin` inside a pull request's `assignees` (users only), and gh takes a GraphQL variable called `query` as the request's query. Both fixed; the stub tests cannot see either, so the variable's name is now tested.
- Then: status 0, "90 cards and 31 open items without a card; 13 the principal's, 108 data, 0 doubtful, 0 not readable". The card of `uellue-bot/devvm#12` shows `fields (data): "Workstream" "devvm"` and `labels (data): "ws:devvm"`.
- The search `user:uellue-bot is:open archived:false` gave all 121 open items it counted, in three requests, from seven repositories: the forks `werkstatt`, `devvm` and `skills` and `energymanager`, `modama`, `modama-formats`, `modama-formats-em`. The 31 without a card: 20 in `energymanager`, 6 in `modama`, one each in `modama-formats` and `modama-formats-em`, 3 in `werkstatt`.

## The kaizen plugin in the Disponent's image (round 133)

Run 2026-12-10 in `werkstatt-dev` by the directing session, rootless Podman, image built from f0659a9.

- `podman build` with the pin's commit: passed; `/opt/kaizen/kaizen/skills` holds `debrief field-test hallway-test playbook requirements sync update walkthrough`, owned by root, mode 755.
- A session in the image on this machine's Claude token, `claude -p --model claude-haiku-5-5 --plugin-dir /opt/kaizen/kaizen`, asked which kaizen skills it has: "kaizen:debrief, kaizen:field-test, kaizen:hallway-test, kaizen:playbook, kaizen:requirements, kaizen:walkthrough". `sync` and `update` were not named; whether they are hidden from the model or only invocable by the user was not checked. **Passed** for debrief and playbook.
