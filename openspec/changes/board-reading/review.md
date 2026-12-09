# Review of the change board-reading, and the answers

The review was written by an agent that did not write the change (Claude Code, Fable 5.2), on the branch `board-requirements` at 2ad2484, in `werkstatt-dev`, 2026-12-09. Its full report was kept in the session's scratchpad; its findings and what became of each follow. Not reviewed by a person.

| # | Finding (severity) | Answer |
|---|---|---|
| 1 | `werkstatt-board columns` sends options without their ids, so every card would lose its column; the verb has no requirement (must fix) | Verb removed; the columns are set in the browser. It ran once, on the empty board, before any card was added (`probes.md`), so no card lost anything. |
| 2 | Board mode does not compare a card's events with `filteredCount` (must fix) | Fixed: an incomplete history makes the principal's title doubtful; test and scenario. |
| 3 | `gh api users/…/projectsV2/…/items` and fetchers pass the guard (should fix) | Fixed: `projectsV2` among the guard's API words; tests; scenario. |
| 4 | The list of passing `gh project` writes serves no call with a `project`-only token, and gh can print titles on writes (should fix, the principal's decision) | Made stricter: every `gh project` call is denied, writes go through `werkstatt-board`. Put to the principal at the hand-over. Draft cards converted to issues: noted as an open probe. |
| 5 | Board mode takes an answer without the token's account number (should fix) | Fixed; test. |
| 6 | Cards not compared with the board's count (should fix) | Fixed; test. |
| 7 | Tests that pass without their code: the helper's `GH_TOKEN`, the token file's form, a state check, `GITHUB_` variables (should fix) | Tests added for each; `columns` checks gone with the verb. |
| 8 | Spec and tests apart: the cut to 200, the refusal message, a stale `.new` file's mode, task 1.1 ticked, the proposal's paths, `docs/reading-helper.md` silent (should fix) | Each fixed: test of the cut and of the message; `rm -f` of the `.new` file before writing; task 1.1 says what is half done; proposal and docs corrected. The readers do not check the file's mode (left open). |
| 9 | Nits: `-[qt]` misread a value; an unused count; a second escape function without the list of invisible letters; two options differing in case; column names sent unchecked | The first, the count and the last went with findings 1 and 4; the other two left as they are. |

Not done by the review: the second pass (commit messages against the code).
