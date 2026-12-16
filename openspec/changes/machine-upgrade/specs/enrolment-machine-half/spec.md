## ADDED Requirements

### Requirement: The record names where Werkstatt came from

`place.d/10-machine` SHALL write `werkstatt_remote` and `werkstatt_ref` into `/etc/werkstatt/enrolment` when the parameter file holds both, the remote as `https://github.com/OWNER/REPO` and the ref in letters, digits and `. _ / -`; a line of another form SHALL be left out of the record and named in the step's output. Source: `uellue-bot/werkstatt#94` ("the remote and the branch fixed from the enrolment's record").

#### Scenario: The source is recorded (assumed)

- **WHEN** the parameter file holds `werkstatt_remote=https://github.com/uellue/werkstatt` and `werkstatt_ref=stable`
- **THEN** the record holds both lines

### Requirement: The files the enrolment places are listed in its tree

`enrolment/placed` SHALL list, one absolute path per line, every file the placing steps write outside the user's home; a test SHALL keep it equal to the steps' own lists. Source: `uellue-bot/werkstatt#94` ("nothing of the first is left that the second does not place").
