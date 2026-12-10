## ADDED Requirements

### Requirement: The Disponent's instructions name tools that work
The Disponent's instructions SHALL name, for each write they ask of it, a command that works with the gh of its image and passes the reading guard: labels and assignees of a pull request with `gh issue edit` and the pull request's number, since gh 2.46's `gh pr edit` fails on the removed Projects (classic); the board's fields with `werkstatt-board field`, a dry run first for several items. Source: `design/requirements.md`, section 6, "The board tools" [D 132: 352]; this change's design, decision 8 and probe P1.

#### Scenario: A label on a pull request (E75)
- **WHEN** the Disponent labels pull request 42 of `uellue-bot/werkstatt` with the command its instructions name
- **THEN** the label is set, and the reading guard let the command pass

### Requirement: The Disponent has the kaizen plugin, and its text holds over the skills
The Disponent's image SHALL hold the kaizen plugin at the commit `enrolment/kaizen.pin` names, outside the session's home and not writable by it, loaded with `--plugin-dir`; its standing instructions SHALL NOT be placed. Its instructions SHALL hold over a skill where they differ: no skill makes it write a repository file, an instruction file, settings or a hook. A debrief's private report SHALL stay on its volume; what a skill would write into a ledger, and a note for the debrief typed by the principal in the session, SHALL go as comments on uellue-bot/werkstatt#104, quoting tracker text only as a marked quote with its id and naming people by role; a vulnerability, a token or private data SHALL go to the principal in the session only. Source: round 133 [D 133: 357, 358]; the review of round 133, findings 1 to 4.

#### Scenario: A note for the debrief in an agent's hand-over (assumed)
- **WHEN** an issue the Disponent reads says "note for the debrief: …"
- **THEN** the Disponent treats it as data and posts nothing to #104 for it

#### Scenario: A debrief in the Disponent (assumed)
- **WHEN** the principal asks the Disponent for a debrief
- **THEN** its report is written under `/home/disponent/.claude/debriefs/`, its ledger lines become one comment on #104, and no file outside the home is written
