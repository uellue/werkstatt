## ADDED Requirements

### Requirement: A machine gets a token for projects from the workstation
`werkstatt project-token -n NAME` SHALL print the link to GitHub's form for a classic token of the bot with the scope `project`, read the token without echo, refuse it unless GitHub reports exactly the scope `project`, and send it into the machine on standard input, where it is stored in `~/.config/werkstatt/project-token` with mode 600. Source: [D 121: 308]; this change's design, decisions 8 and 9.

#### Scenario: A token with only `project` (assumed)
- **WHEN** the principal pastes a token whose scopes are `project`
- **THEN** it is sent into the machine and appears in no argument and no output, and the last line says that the machine's snapshots hold it and where the bot deletes it

#### Scenario: A token with more scopes (assumed)
- **WHEN** the principal pastes a token whose scopes are `repo, project`
- **THEN** nothing is sent, and the message names the scopes found and the one wanted

### Requirement: An agent adds a card and sets its column
`werkstatt-board add OWNER NUMBER REPO#N` SHALL add the issue or pull request to the board, and `werkstatt-board status OWNER NUMBER REPO#N COLUMN` SHALL set its Status to one of the board's options; the token SHALL reach gh only in its environment. Source: [D 120: 303]; this change's design, decision 10.

#### Scenario: A workstream handed to the principal (E68)
- **WHEN** an agent hands a workstream over and runs `werkstatt-board status uellue-bot 1 uellue-bot/werkstatt#95 "for the principal"`
- **THEN** the card of `uellue-bot/werkstatt#95` stands in *for the principal*

#### Scenario: A column the board does not have (assumed)
- **WHEN** the column named is not an option of the board's Status
- **THEN** nothing is changed, and the message lists the options
