## ADDED Requirements

### Requirement: A board's cards are listed with their titles marked
`werkstatt-read --board OWNER NUMBER` SHALL print, for each card of the board of the user OWNER, its repository and number, its kind, its state and its Status on lines of the helper's own, and its title under the title rule of the thread mode; it SHALL print no body and no comment. A draft card's title SHALL be data. The Status SHALL be escaped and its note line cut to 200 characters. Source: `design/requirements.md`, section 6 [D 120: 305]; this change's design, decisions 4 to 7.

#### Scenario: A card the bot opened (E69)
- **WHEN** the board holds an issue the bot opened
- **THEN** its title is printed as `[data]`

#### Scenario: A card the principal opened and nobody renamed (E67)
- **WHEN** the board holds an issue the principal opened, never renamed, in the column *for the principal*
- **THEN** its title is printed as `[principal]` and its Status as *for the principal*

#### Scenario: A title of the principal's renamed by the bot (assumed)
- **WHEN** the bot renamed an issue the principal opened
- **THEN** the title is withheld as DOUBTFUL and the header says who renamed it and when

#### Scenario: A long Status (assumed)
- **WHEN** a card's Status is 300 characters long
- **THEN** its note line ends with "(cut)" after 200 characters

### Requirement: A board's answer counts only when complete
A card's history of renames and deletions that GitHub gives incompletely SHALL make the principal's title doubtful; a page GitHub refuses, an answer without the token's account number, or one with fewer cards than the board's count SHALL print nothing and end with a status that is not 0. Source: the review of this change, findings 2, 5 and 6 (`review.md`).

#### Scenario: A rename history shorter than its count (assumed)
- **WHEN** GitHub counts 3 renames and deletions of an issue the principal opened and gives none
- **THEN** the title is withheld as DOUBTFUL

#### Scenario: GitHub refuses a page (assumed)
- **WHEN** a page of the board's items cannot be read
- **THEN** the helper prints no title and ends with a status that is not 0

#### Scenario: Fewer cards than the board holds (assumed)
- **WHEN** GitHub counts 90 cards and gives one
- **THEN** the helper prints nothing and ends with a status that is not 0
