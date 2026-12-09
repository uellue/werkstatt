## ADDED Requirements

### Requirement: Reads of a project through gh are denied
The hook SHALL deny a `gh project` call unless its subcommand is one of the listed writes and it carries no `--format`, `--jq` (`-q`) or `--template` (`-t`) option; the reason SHALL name `werkstatt-read --board`. Source: `design/requirements.md`, section 6 [D 120: 300, 305]; this change's design, decision 3.

#### Scenario: The cards of a board (E69)
- **WHEN** a session calls `gh project item-list 1 --owner uellue-bot`
- **THEN** the call is denied before it runs, the reason names `werkstatt-read --board`, and the note file gets one line of kind "gh project read"

#### Scenario: A subcommand the hook does not know (assumed)
- **WHEN** a session calls `gh project some-new-read 1 --owner uellue-bot`
- **THEN** the call is denied

#### Scenario: A write that would print the item (assumed)
- **WHEN** a session calls `gh project item-add 1 --owner uellue-bot --url URL --format json`
- **THEN** the call is denied

#### Scenario: A plain write (E68)
- **WHEN** a session calls `gh project item-edit --id ID --project-id PID --field-id FID --single-select-option-id OID`
- **THEN** the hook does not deny the call
