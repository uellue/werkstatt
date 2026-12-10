# tracker-reading-guard Specification

## Purpose

Refuses, in a Claude Code session of an agent machine, the ordinary ways of reading issue and pull request text other than the reading helper, so that an agent that follows its instructions meets tracker text only with its marks. It is a safeguard.

## Requirements

### Requirement: The other ways of reading tracker text are denied
The hook SHALL deny a tool call of a session that would read issue, pull request, review or commit comment text of GitHub by another way than the reading helper: `gh issue view` and `gh pr view`, `gh` output with text fields, `gh status`, a read through `gh api` or a GraphQL query, and a fetch of such a page or of GitHub's API by `curl`, `wget` or the web fetch tool. Source: sheet `part-3.md`, section 4 [S], with its check A8 (commit comments); `uellue-bot/skills` issue 4.

#### Scenario: The plain command (assumed)
- **WHEN** a session calls `gh issue view 1 -R uellue-bot/sandbox`
- **THEN** the call is denied before it runs, and the reason names the reading helper and how to call it

#### Scenario: A read through the API (assumed)
- **WHEN** a session calls `gh api repos/uellue-bot/sandbox/issues/1/comments`
- **THEN** the call is denied

#### Scenario: The web fetch tool on an issue page (assumed)
- **WHEN** a session fetches `https://github.com/uellue-bot/sandbox/issues/1` with the web fetch tool
- **THEN** the call is denied

#### Scenario: gh output with text fields (assumed)
- **WHEN** a session calls `gh issue list -R uellue-bot/sandbox --json number,title,body`
- **THEN** the call is denied

#### Scenario: A GraphQL query (assumed)
- **WHEN** a session calls `gh api graphql` with a query, not a mutation
- **THEN** the call is denied

#### Scenario: Commit comments (assumed)
- **WHEN** a session calls `gh api repos/uellue-bot/sandbox/commits/HEAD/comments`
- **THEN** the call is denied

#### Scenario: curl on the API (assumed)
- **WHEN** a session calls `curl https://api.github.com/repos/uellue-bot/sandbox/issues/1`
- **THEN** the call is denied

#### Scenario: wget on an issue page (assumed)
- **WHEN** a session calls `wget https://github.com/uellue-bot/sandbox/pull/1`
- **THEN** the call is denied

### Requirement: The helper and writes pass
The hook SHALL let pass a call of the reading helper, and calls that write to a tracker or do not read tracker text. Source: `uellue-bot/skills` issue 4 ("Writes pass"); agent's proposal.

#### Scenario: The helper (assumed)
- **WHEN** a session calls the reading helper for an issue
- **THEN** the hook does not deny the call

#### Scenario: A comment is posted (assumed)
- **WHEN** a session calls `gh issue comment 1 -R uellue-bot/sandbox --body-file note.md`
- **THEN** the hook does not deny the call

### Requirement: A call the hook cannot judge is denied
The hook SHALL deny a call whose input it cannot read, and its registration SHALL make Claude Code block the call when the hook fails or runs out of time. Source: sheet, section 4 (`onFailure: "block"`) [S]; Claude Code's hooks page, read 2026-12-02.

#### Scenario: Input that is not valid (assumed)
- **WHEN** the hook gets input it cannot parse
- **THEN** it answers with a denial that says the call could not be checked

### Requirement: The plain forms are also denied by rule
The settings file this piece places SHALL carry deny rules for `gh issue view`, `gh pr view` and `gh status` and for web fetches of GitHub's API, beside the hook. Source: sheet, section 4 ("the denial of the plain `gh` forms also goes into permission rules") [S]; Claude Code's permissions page, read 2026-12-02.

#### Scenario: The rules without the hook (assumed)
- **GIVEN** settings that hold the deny rules and no hook
- **WHEN** a session calls `gh pr view 2`
- **THEN** Claude Code denies the call

### Requirement: The piece places its settings as a file of its own
The piece's placing step SHALL write the hook's registration and the deny rules as `/etc/claude-code/managed-settings.d/40-werkstatt-reading-helper.json`, owned by root, readable by all, one JSON object that sets no key of the template of Claude's home, and SHALL run after the step that places Claude's home. Source: review of 2026-12-02, V9; change `3-claudes-home`, requirement "A later piece adds settings and instruction lines as files of its own".

#### Scenario: The file beside the template (assumed)
- **GIVEN** a machine on which the step of Claude's home has run
- **WHEN** this piece's step runs
- **THEN** the file exists with owner root, holds only `hooks` and `permissions.deny`, and `/etc/claude-code/managed-settings.json` is unchanged

#### Scenario: A second enrolment (assumed)
- **WHEN** both steps run a second time
- **THEN** the directory holds one file of this piece, with the same content as after the first run

### Requirement: Each denial leaves a note
The hook SHALL add one line per denial, with the time, the tool and the kind of read, and without the command's text, to a file in the machine's state folder. Source: agent's proposal, for "just leave a record" [D 103: 259].

#### Scenario: A denied call (assumed)
- **WHEN** the hook denies `gh issue view 1 -R uellue-bot/sandbox`
- **THEN** the file of notes holds one new line with the time, the tool `Bash` and the kind "gh issue view"

### Requirement: A board is read and written only through Werkstatt's commands
The hook SHALL deny every `gh project` call, its writes included, and a read of `projectsV2` through `gh api` or a fetcher; the reason SHALL name `werkstatt-read --board` and `werkstatt-board`. Source: `design/requirements.md`, section 6 [D 120: 300, 305]; this change's design, decision 3, made stricter after the review (finding 4: gh 2.46.0 can print a card's title on a write, and its project commands refuse a token with only `project`).

#### Scenario: The cards of a board (E69)
- **WHEN** a session calls `gh project item-list 1 --owner uellue-bot`
- **THEN** the call is denied before it runs, the reason names `werkstatt-read --board`, and the note file gets one line of kind "gh project read"

#### Scenario: A subcommand the hook does not know (assumed)
- **WHEN** a session calls `gh project some-new-read 1 --owner uellue-bot`
- **THEN** the call is denied

#### Scenario: A write through gh project (E68)
- **WHEN** a session calls `gh project item-edit --id ID --project-id PID --field-id FID --single-select-option-id OID`
- **THEN** the call is denied and the reason names `werkstatt-board`

#### Scenario: The cards through the REST API (assumed)
- **WHEN** a session calls `gh api users/uellue-bot/projectsV2/1/items`
- **THEN** the call is denied
