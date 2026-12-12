## ADDED Requirements

### Requirement: CI tests a sample of each family and the span of versions
The CI of devvm and Werkstatt SHALL run, on every pull request, the lint and unit tests in a Debian, an Ubuntu and a Rocky environment of the supported set, Werkstatt's check with the oldest and newest Python and git (its tests call gh only through stand-ins, so the gh minimum rests on gh's release notes, not on CI), and devvm's e2e test with one guest of each family on the newest Ubuntu runner and one guest on the oldest. Source: round 136, item 361 ("a sample that includes at least one of each flavor, and a span of very old and very new versions of our dependencies"); lean 74; design, decision 16.

#### Scenario: A pull request (E84)
- **WHEN** a pull request is opened on devvm or Werkstatt
- **THEN** CI shows a job per environment of the matrix, each passing, and the e2e jobs made a Debian, an Ubuntu and a Rocky guest

#### Scenario: A release out of support (assumed)
- **WHEN** a release of the matrix passes its end of standard support
- **THEN** the unit test of the short-name table fails until the entry and its CI job are removed
