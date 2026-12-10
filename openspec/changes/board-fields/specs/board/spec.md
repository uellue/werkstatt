## MODIFIED Requirements

### Requirement: An agent adds a card and sets its column
`werkstatt-board add OWNER NUMBER REPO#N...` SHALL add each issue or pull request to the board, and `werkstatt-board status OWNER NUMBER COLUMN REPO#N...` SHALL set the Status of each to one of the board's options (the column may also follow the items, as before); the token SHALL reach gh only in its environment. Source: [D 120: 303]; the change `board-reading`, decision 10; this change's design, decisions 1 and 4 [D 132: 352].

#### Scenario: A workstream handed to the principal (E68)
- **WHEN** an agent hands a workstream over and runs `werkstatt-board status uellue-bot 1 uellue-bot/werkstatt#95 "for the principal"`
- **THEN** the card of `uellue-bot/werkstatt#95` stands in *for the principal*

#### Scenario: A column the board does not have (assumed)
- **WHEN** the column named is not an option of the board's Status
- **THEN** nothing is changed, and the message lists the options

## ADDED Requirements

### Requirement: A single-select field is set on cards
`werkstatt-board field OWNER NUMBER FIELD OPTION REPO#N...` SHALL put each item on the board if needed and set the single-select field FIELD to OPTION, with the same mutation as Status. A field the board does not have, one that is not single-select, or an option the field does not offer SHALL be refused with the field's options or the board's single-select fields listed. No command SHALL create or change a field or its options. Source: `design/requirements.md`, section 6, "The board tools" [D 132: 352]; this change's design, decisions 1 to 3.

#### Scenario: A workstream set on several cards, dry run first (E73)
- **WHEN** the Disponent runs `werkstatt-board field uellue-bot 1 Workstream devvm uellue-bot/devvm#12 uellue-bot/devvm#11 --dry-run`, then the same without `--dry-run`
- **THEN** the dry run prints each item with its current value and the value it would get, writes nothing and exits 0, and the real call sets both

#### Scenario: An option the field does not offer (E73)
- **WHEN** the option named is not one of the field's options
- **THEN** nothing is written, and the message lists the field's options

### Requirement: The board's fields are listed
`werkstatt-board fields OWNER NUMBER` SHALL list the board's single-select fields, Status included, with their options, and name the other fields; it SHALL write nothing. Every name of a field or an option SHALL be printed as data: in quotes, escaped and cut. Source: requirements, section 6 [D 132: 352]; design, decision 3.

#### Scenario: The board's fields are listed (assumed)
- **WHEN** an option's name holds a quote and a control character
- **THEN** it is printed in quotes, the quote and the control character escaped

### Requirement: A write takes several items, checks them all first, and has a dry run
`add`, `status` and `field` SHALL take several items. Every item SHALL be checked before any is written: when one cannot be found, nothing SHALL be written and the message SHALL name it. A value an item has already SHALL not be written again. `--dry-run` SHALL print per item what would change and write nothing, exiting 0 when the write would go ahead and 1 when it would be refused. When GitHub refuses a write partway, the command SHALL stop and name the items written and those not written. Source: requirements, section 6 [D 132: 352]; design, decision 5.

#### Scenario: One of several items cannot be found (assumed)
- **WHEN** one of three items does not exist
- **THEN** nothing is written, the message names that item, and the status is 1

#### Scenario: GitHub refuses a write in the middle (assumed)
- **WHEN** GitHub refuses the write of the second of three items
- **THEN** the first stays written, the message names it as written and the other two as not written, and the status is 1
