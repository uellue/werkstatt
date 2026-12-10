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

## Review of the Disponent's instruction text and the kaizen plugin (round 133)

Commits de560f1, fc6f606 and f0659a9, by the directing session; reviewed by an agent that did not write them (Claude Code, Fable 5.2), read only, 2026-12-10. Not reviewed by a person.

| # | Finding (severity) | Answer |
|---|---|---|
| 1 | Nothing says which text holds where a skill differs; debrief and playbook ask for repository files, a `CLAUDE.md` through `/kaizen:update`, instruction and hook changes (should fix) | Instructions: this text holds; no skill makes it write a repository file, an instruction file, settings, a hook or memory meant as a rule; no `/kaizen:update` or `/kaizen:sync`. Test |
| 2 | Tracker text ("note for the debrief" in a hand-over) could reach #104 and a ledger (should fix) | Only words typed by the principal in the session; tracker text only as a marked quote with its id; one comment per debrief. Test, spec scenario |
| 3 | Carrying #104 into the ledger has no rule; the repository is public (should fix) | #104's text and `docs/disponent.md`: only `uellue-bot`'s comments signed by the Disponent, marked not confirmed, shown to the principal before the commit; spec requirement |
| 4 | Public #104: private details, vulnerabilities (should fix) | People by role, no other project's details; vulnerabilities, tokens and private data to the principal in the session only. Test |
| 5 | `git clone` without `--` (nit) | Added. Test |
| 6 | `/kaizen:playbook` is a set-up interview, not a classifier (should fix) | Read its table of stages; do not run its first steps. Test |
| 7 | Dropped: default ceiling $20, restart of numbering, "stops the plan" (nit) | Carried. Test |
| 8 | Additions without a source in a section that says "taken from" (nit) | Removed ("not a summary", "say what you could not check") |
| 9 | Proposals as issues without the principal's yes (nit) | "after the principal's yes" |
| 10 | Form of a note on #104 unclear (nit) | The two-part form of "Posts"; #104's text says the same |
| 11 | The plugin test passes without the commit check, the mode and the order (should fix) | Asserted |
| 12 | Rules of the section untested (nit) | Asserted |
| 13 | No line in `openspec/` for the plugin and #104 (should fix) | Requirement in `specs/disponent/spec.md` of this change |
| 14 | Record and path wording (nit) | Round 133 "to the principal"; the report's path named; the ledger named as Werkstatt's |

Not checked by the review, and not since: whether `allowManagedHooksOnly` keeps the plugin's own hook from running under `--plugin-dir`; whether the reading guard covers sub-agents a debrief starts (the guard did for a sub-agent in probe P2 of the change `disponent`).
