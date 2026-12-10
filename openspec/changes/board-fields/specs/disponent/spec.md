## ADDED Requirements

### Requirement: The Disponent's instructions name tools that work
The Disponent's instructions SHALL name, for each write they ask of it, a command that works with the gh of its image and passes the reading guard: labels and assignees of a pull request with `gh issue edit` and the pull request's number, since gh 2.46's `gh pr edit` fails on the removed Projects (classic); the board's fields with `werkstatt-board field`, a dry run first for several items. Source: `design/requirements.md`, section 6, "The board tools" [D 132: 352]; this change's design, decision 8 and probe P1.

#### Scenario: A label on a pull request (E75)
- **WHEN** the Disponent labels pull request 42 of `uellue-bot/werkstatt` with the command its instructions name
- **THEN** the label is set, and the reading guard let the command pass
