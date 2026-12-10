# Design of the board's fields

Not reviewed by a person. The cut is the principal's ("yes, with your cut", [D 132: 352]); every decision below that does not name the principal is the agent's lean.

## Decisions a builder would otherwise take alone

| # | Decision | Who decided | Reversible |
|---|---|---|---|
| 1 | `werkstatt-board field OWNER NUMBER FIELD OPTION REPO#N...` sets any single-select field with `updateProjectV2ItemFieldValue`, the mutation Status already uses; Status can be set through it too. Names are matched without regard to case, as columns were | the cut [D 132: 352]; the form is the agent's | yes |
| 2 | Only single-select fields. A text, date or number field is refused with the list of single-select fields: the Disponent's request names one single-select field (Workstream), "maybe text" was not cut in | agent's lean | yes |
| 3 | `werkstatt-board fields OWNER NUMBER` lists the single-select fields with their options and names the others; it is not called `columns`, and no command creates or changes a field or an option. An earlier `columns` verb rewrote the Status options; GitHub gives new option ids on such a rewrite, which would have cleared every card's column. A test checks that the only mutations are `addProjectV2ItemById` and `updateProjectV2ItemFieldValue` | the principal makes fields in the browser [D 132: 352]; the test is the agent's | yes |
| 4 | Several items per `add`, `status` and `field` call. Arguments that match `OWNER/REPO#N` are items, the others the column, or the field and the option in this order: so the earlier `status OWNER NUMBER REPO#N COLUMN` still works, and the column may stand first, as in the Disponent's example | agent's proposal | yes |
| 5 | With several items, all are checked first (each item found, the column, field and option on the board); one failure writes nothing. A write GitHub refuses partway stops the call and names what was written and what was not; GitHub has no transaction across mutations, so nothing is undone. A value already set is not written again. `--dry-run` prints `REPO#N: "Field" "current" -> "new"` (or `unchanged`, or `not on the board, would be added`), writes nothing, and exits as the real call would: 0 when it would write, 1 when it would refuse | lean given in the brief ("check all first, write none if any is invalid"), taken | yes |
| 6 | Board mode adds per card: the values of single-select fields other than Status, labels, assignees (with account numbers, so that the principal's are told apart), `draft` after a pull request's state, and the last update. Labels, field names and option names are text others can write: each is printed in quotes, escaped, a quote in it escaped, on a line headed `(data)`. 20 of each are read per card; more are counted on the line ("and 28 more the helper does not read"), not cut silently | agent's lean, from the requirement "every other value is printed as data" [D 132: 352] | yes |
| 7 | Open items without a card come always, after the cards, in one read, not behind a flag: E74 asks for both in one read, the Disponent cannot forget the flag, and the search costs a few requests (three for the 121 open items of 2026-12-10). They come from GitHub's search `user:OWNER is:open archived:false`, which covers every repository of the board's owner, forks included (probe P3). A search that gives fewer items than it counts is said on a line and does not stop the read (it can only leave items out, never mislabel one); a refused page prints nothing, as for the board | agent's lean | yes |
| 8 | Labels and assignees of a pull request: `gh issue edit N` with the pull request's number, with gh's own token. It works with gh 2.46 (probe P1), and the reading guard lets it pass (`tests/test_reading_guard.py`), so `werkstatt-board` needs no label verb and keeps the project token only; the project token, a classic token with only `project`, could not write labels anyway | agent's proposal, from the probe | yes |
| 9 | The Disponent's instructions put a card's workstream into the field Workstream and do not name the `ws:…` labels, which the Disponent set with the principal (uellue-bot/werkstatt#102, its text `I_kwDOV8hlOM8AAAABnMDLSw`, data): one place for the workstream in the instructions; whether the labels stay beside the field is the principal's call. Changed after the review (finding 8), which saw the workstream named in two places | agent's lean | yes |
| 10 | An option or column whose name has the form `OWNER/REPO#N` is taken as an item and cannot be named (review, finding 6): no such name exists on the board, so it is left as it is | agent's lean | yes |

## Questions

None blocking.

## Risks

- GitHub's search index lags behind (how far was not measured): an item opened just now may be missing from the list without a card. Said in `werkstatt-read --help`.
- `user:OWNER` finds items only in repositories the owner owns; items in repositories of other owners on the board are cards, but an upstream item without a card is not listed (the cut names "the bot's repositories").
- A mutation can select text in its answer; the guard lets every mutation pass (change `board-reading`, Risks). Not widened here.

## Ceiling

$50 at list price for the change, the ceiling rule reviewed at $38 [D 132: 352]; this build's own budget from the session that started it: about $30.
