## ADDED Requirements

### Requirement: A board's cards are listed with their titles marked
`werkstatt-read --board OWNER NUMBER` SHALL print, for each card of the board of the user OWNER, its repository and number, its kind, its state and its Status on lines of the helper's own, and its title under the title rule of the thread mode; it SHALL print no body and no comment. A draft card's title SHALL be data. Field values SHALL be escaped and cut to 200 characters. Source: `design/requirements.md`, section 6 [D 120: 305]; this change's design, decisions 4 to 7.

#### Scenario: A card the bot opened (E69)
- **WHEN** the board holds an issue the bot opened
- **THEN** its title is printed as `[data]`

#### Scenario: A card the principal opened and nobody renamed (E67)
- **WHEN** the board holds an issue the principal opened, never renamed, in the column *for the principal*
- **THEN** its title is printed as `[principal]` and its Status as *for the principal*

#### Scenario: A title of the principal's renamed by the bot (assumed)
- **WHEN** the bot renamed an issue the principal opened
- **THEN** the title is withheld as DOUBTFUL and the header says who renamed it and when

#### Scenario: GitHub refuses a page (assumed)
- **WHEN** a page of the board's items cannot be read
- **THEN** the helper prints no title and ends with a status that is not 0
