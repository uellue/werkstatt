## MODIFIED Requirements

### Requirement: A board's cards are listed with their titles marked
`werkstatt-read --board OWNER NUMBER` SHALL print, for each card of the board of the user OWNER, its repository and number, its kind, its state (a draft pull request marked as such) and its Status, the values of the board's other single-select fields, its labels, its assignees and its last update on lines of the helper's own, and its title under the title rule of the thread mode; it SHALL print no body and no comment. A draft card's title SHALL be data. The Status SHALL be escaped and its note line cut to 200 characters. Labels, field names and option names SHALL be printed as data: each in quotes, escaped. More labels, assignees or field values than the helper reads SHALL be counted on the card's lines, not cut silently. Source: `design/requirements.md`, section 6 [D 120: 305; D 132: 352]; the change `board-reading`, decisions 4 to 7; this change's design, decision 6.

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

#### Scenario: A card with its labels, assignees and fields (E74)
- **WHEN** the board holds a draft pull request the bot opened, labelled `ws:devvm`, assigned to the principal, with the Workstream *devvm*
- **THEN** its header says `OPEN, draft`, its lines give `"Workstream" "devvm"`, `"ws:devvm"`, the principal's account and the last update, and its title is `[data]`

#### Scenario: More labels than the helper reads (assumed)
- **WHEN** a card has 30 labels and GitHub gives 2
- **THEN** its labels line gives the 2 and says 28 more are not read

## ADDED Requirements

### Requirement: Open items without a card are listed
After the cards, `werkstatt-read --board OWNER NUMBER` SHALL list apart the open issues and pull requests of OWNER's repositories that have no card on the board, as GitHub's search finds them, each with its repository and number, kind, state, labels, assignees and last update, and its title under the title rule. When the search gives fewer items than it counts, the output SHALL say that the list may be incomplete; when a page of the search is refused, nothing SHALL be printed. Source: requirements, section 6 [D 132: 352]; design, decision 7.

#### Scenario: Open items without a card (E74)
- **WHEN** of three open items of the bot's repositories one has a card, one is an issue the principal opened and one a pull request the bot opened
- **THEN** the two without a card are listed apart, the principal's title as `[principal]` and the bot's as `[data]`, and the card's item is not listed again

#### Scenario: The search gives fewer items than it counts (assumed)
- **WHEN** GitHub's search counts 5 open items and gives 1
- **THEN** the item is listed and a line says the list may be incomplete
