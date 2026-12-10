# Design of the board's reading and writing

Not reviewed by a person.

## Decisions a builder would otherwise take alone

| # | Decision | Who decided | Reversible |
|---|---|---|---|
| 1 | A classic token of the bot with only the scope `project` | the principal [D 121: 308] | yes |
| 2 | Writes to the board pass the guard; reads go through the helper | the principal, to the agent's lean [D 120: 305] | yes |
| 3 | The guard denies every `gh project` subcommand except a list of writes (`item-add`, `item-edit`, `item-archive`, `item-delete`, `item-create`, `field-create`, `field-delete`, `create`, `edit`, `close`, `delete`, `copy`, `link`, `unlink`, `mark-template`); an unknown or new subcommand is denied, and so is `--format`, `--jq` (`-q`) or `--template` (`-t`) on any of them, since writes can print the item they touched. **Changed after the review (finding 4), stricter:** every `gh project` call is denied, writes included, and so is a read of `projectsV2` through `gh api` (finding 3); writes go through `werkstatt-board` | agent's lean, accepted by the principal [D 122: 309]; the stricter form is the agent's, to be put to the principal | yes |
| 4 | Board mode prints, per card: repository and number, kind (issue, pull request, draft), state, Status, and the title under the title rule of the thread mode (the principal's only if they opened it and every rename is theirs; renamed by another account: DOUBTFUL, withheld; history unreadable: withheld). No bodies, no comments | agent's proposal, from the requirement "A title is the principal's only if they opened the thread and every rename is theirs" of `tracker-reading` | yes |
| 5 | A draft card (made in the project, not an issue) is always `[data]`: GitHub keeps no rename history for it | agent's lean, accepted [D 122: 309] | yes |
| 6 | The Status option (the only field asked for) is printed on a note line, escaped and cut to 200 characters like a login, not as marked text: they are names the board's writers set | agent's lean, accepted [D 122: 309] | yes |
| 7 | Board mode keeps no first-seen copies; reading the card's issue with the thread mode does | agent's proposal: the board is an overview | yes |
| 8 | (Changed by the change `disponent`, decision 8: one token, the Disponent's, and none in agent machines.) One classic token per machine, kept in `~/.config/werkstatt/project-token`, mode 600, and given to gh only as `GH_TOKEN` by `werkstatt-read --board` and `werkstatt-board`; gh's own store keeps the machine's token | agent's lean (a token per machine is revoked per machine), accepted [D 122: 309] | yes |
| 9 | `werkstatt disponent token project` (first `werkstatt project-token -n NAME`, removed by the change `disponent`) checks the token's scopes from GitHub's `X-OAuth-Scopes` answer and refuses any token whose scopes are not exactly `project` | agent's proposal: a classic token with `repo` would widen far beyond the board | yes |
| 10 | `werkstatt-board` takes `add OWNER NUMBER REPO#N` and `status OWNER NUMBER REPO#N COLUMN`; the column must be one of the board's Status options | agent's proposal: the two writes E68 needs | yes |
| 11 | Only boards of a user; no organization's board | agent's proposal: one concrete user, `uellue-bot` | yes |

## Questions

None blocking. The premises of the proposal are checked in the tasks, before code relies on them.

## Order and ceiling

`werkstatt project-token` is built first, so that the principal can send a token into `werkstatt-dev` and the probe (task 1.1) runs before the rest [D 122: 312]. Ceiling for the change: $100 at list price, with the review of the ceiling rule at $75 [D 122: 310].

## Models

The guard and the helper: Opus 5.5, reviewed on Fable 5.2 (`design/plan.md`, section 5). `werkstatt-board` and `project-token`: Opus 5.5 too (they hold a token), reviewed on Fable 5.2.

## Risks

- A mutation can select text in its answer; the guard lets every mutation pass (`tests/test_reading_guard.py`, `KNOWN_TO_PASS`). Not new and not widened here: the guard is a safeguard for an agent that follows its instructions.
- The project token is readable by the agent. Its reach is the bot's projects, which the principal accepted [D 120: 300].
