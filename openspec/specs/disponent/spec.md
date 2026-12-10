# disponent Specification

## Purpose

The Disponent is the one Claude Code session that keeps the principal's board, in a rootless container on the host, with tokens that cannot push and a full login only while the principal uses Remote Control. Source: `design/requirements.md`, section 7; archived change `2026-12-10-disponent`.

## Requirements

### Requirement: The Disponent keeps the board from labels and assignees
The Disponent SHALL move a card when an agent's label or assignee says where its workstream stands, and agent machines SHALL hold no token for the board. Source: `design/requirements.md`, section 7 [D 124: 317, 328]; design, decisions 7 and 8.

#### Scenario: A hand-over to the principal (E70)
- **WHEN** an agent assigns the principal on an issue whose card is in *agent working*
- **THEN** the Disponent moves the card to *for the principal* on its next look, and the agent machine wrote nothing to the board

### Requirement: The Disponent writes only to the bot's trackers and the board
The Disponent's GitHub tokens SHALL allow writes to the board, to labels and to comments on the bot's repositories, and SHALL NOT allow a push or a write to an upstream repository. Every read SHALL pass the reading guard. Source: section 7 [D 124: 323, 325, 328]; design, decisions 2 and 4.

#### Scenario: An upstream pull request ready to merge (E71)
- **WHEN** a dependabot pull request on one of the principal's upstream repositories has passed CI
- **THEN** it is flagged on the board, and the Disponent neither commented on it nor merged it

#### Scenario: A push (assumed)
- **WHEN** the Disponent runs `git push` to a fork of the bot
- **THEN** GitHub refuses it for the token's permissions

### Requirement: A token for work, a full login only for Remote Control
The Disponent SHALL work with a Claude token. A full login SHALL exist only between the principal's log-in for Remote Control and their log-out, and `werkstatt disponent status` SHALL report one while it exists. Source: section 7 [D 124: 333]; round 15; design, decision 5.

#### Scenario: After a rebuild (E72)
- **WHEN** the Disponent's container is rebuilt
- **THEN** the session starts with its token and no login, takes up its work from the board and the trackers, and lists its own memory for the principal's review

#### Scenario: A login left in (assumed)
- **WHEN** the principal logged in for Remote Control and did not log out
- **THEN** `werkstatt disponent status` says that a full login is present
