## ADDED Requirements

### Requirement: A board is read and written only through Werkstatt's commands
The hook SHALL deny every `gh project` call, its writes included, and a read of `projectsV2` through `gh api` or a fetcher; the reason SHALL name `werkstatt-read --board` and `werkstatt-board`. Source: `design/requirements.md`, section 6 [D 120: 300, 305]; this change's design, decision 3, made stricter after the review (finding 4: gh 2.46.0 can print a card's title on a write, and its project commands refuse a token with only `project`).

#### Scenario: The cards of a board (E69)
- **WHEN** a session calls `gh project item-list 1 --owner uellue-bot`
- **THEN** the call is denied before it runs, the reason names `werkstatt-read --board`, and the note file gets one line of kind "gh project read"

#### Scenario: A subcommand the hook does not know (assumed)
- **WHEN** a session calls `gh project some-new-read 1 --owner uellue-bot`
- **THEN** the call is denied

#### Scenario: A write through gh project (E68)
- **WHEN** a session calls `gh project item-edit --id ID --project-id PID --field-id FID --single-select-option-id OID`
- **THEN** the call is denied and the reason names `werkstatt-board`

#### Scenario: The cards through the REST API (assumed)
- **WHEN** a session calls `gh api users/uellue-bot/projectsV2/1/items`
- **THEN** the call is denied
