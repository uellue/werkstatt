# Review of the change board-fields

By a sub-agent of the building session (Opus 5.5) that did not write the change, on `git diff fc6f606 d15383d`, with the change's specs, `design/requirements.md` section 6 ("The board tools"), E73 to E75 and the coding standards of `uellue/skills`. It did not read the proposal, the design or the commit messages. It ran `./check.sh --fast` in a clone (617 tests, OK) and reproduced findings 1 to 6 with stub answers; no network, no write. Not reviewed by a person.

| # | Severity | Finding | Answer |
|---|---|---|---|
| 1 | medium | A card added whose field GitHub then refuses was reported as not written, or as "Nothing was written" when it was the first item | Fixed: the message names it, "was added to the board, its field not set"; test `test_a_card_added_whose_field_github_refuses` |
| 2 | medium | Label, field and assignee lines were cut at 200 characters, so the count of what the helper does not read could be cut off | Fixed: such lists go on in lines headed `… (data, cont.):`; only a single name longer than a line is cut. Test `test_a_long_list_of_labels_goes_on_over_lines` |
| 3 | low | A backslash in a name was not escaped, so a name could seem to end its quotes | Fixed in both commands; tests `test_a_backslash_cannot_end_a_quoted_name`, `…_label` |
| 4 | low | A field value with `"field": null` raised a traceback | Fixed; test `test_a_field_value_without_its_field` |
| 5 | low | An item whose value was set already counted as written | Fixed: "N items written …; M unchanged", and `unchanged:` in a partial failure; test `test_only_items_written_are_counted` |
| 6 | low | An option or column named like `OWNER/REPO#N` cannot be named | Left as is: no such name exists; design, decision 10 |
| 7 | low, not verified | Whether `user:OWNER` finds the issues of forks | Probe P3: it does, for the three forks |
| 8 | low, text | A long line in both `--help` texts; "lags by a minute" without a source; the workstream named both as labels and as the field in the instructions | The lines rewrapped, the minute dropped; the instructions name only the field (design, decision 9) |
