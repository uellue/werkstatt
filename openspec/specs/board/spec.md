# board Specification

## Purpose

The principal's board, a GitHub Project of the bot, is written only with `werkstatt-board` and the project token, which the Disponent holds; agent machines hold no board token. Source: `design/requirements.md`, section 6; archived change `2026-12-10-board-reading`.

## Requirements

### Requirement: The Disponent gets a token for projects from the workstation
`werkstatt disponent token project` SHALL print the link to GitHub's form for a classic token of the bot with the scope `project`, read the token without echo, refuse it unless GitHub reports exactly the scope `project`, and keep it on the workstation with mode 600; `werkstatt disponent start` passes it to the Disponent, whose starter stores it in `~/.config/werkstatt/project-token` with mode 600. Agent machines get no token for the board. Source: [D 121: 308]; this change's design, decisions 8 and 9; the change `disponent`, decision 8 [D 124: 317; D 127: 341].

#### Scenario: A token with only `project` (assumed)
- **WHEN** the principal pastes a token whose scopes are `project`
- **THEN** it is kept for the Disponent and appears in no argument and no output, and the last line names the start that passes it in

#### Scenario: A token with more scopes (assumed)
- **WHEN** the principal pastes a token whose scopes are `repo, project`
- **THEN** nothing is kept, and the message names the scopes found and the one wanted

### Requirement: An agent adds a card and sets its column
`werkstatt-board add OWNER NUMBER REPO#N` SHALL add the issue or pull request to the board, and `werkstatt-board status OWNER NUMBER REPO#N COLUMN` SHALL set its Status to one of the board's options; the token SHALL reach gh only in its environment. Source: [D 120: 303]; this change's design, decision 10.

#### Scenario: A workstream handed to the principal (E68)
- **WHEN** an agent hands a workstream over and runs `werkstatt-board status uellue-bot 1 uellue-bot/werkstatt#95 "for the principal"`
- **THEN** the card of `uellue-bot/werkstatt#95` stands in *for the principal*

#### Scenario: A column the board does not have (assumed)
- **WHEN** the column named is not an option of the board's Status
- **THEN** nothing is changed, and the message lists the options
