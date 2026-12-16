## ADDED Requirements

### Requirement: The machine moves only to the tip of stable of its recorded source, as a fast-forward

The enrolment SHALL place `werkstatt-upgrade` in `/usr/local/bin`. It SHALL take the remote and the branch from `werkstatt_remote` and `werkstatt_ref` of `/etc/werkstatt/enrolment` and never from an argument; it SHALL follow only a ref `stable`, and SHALL refuse a remote whose owner is the record's `bot_login`, and a record without `bot_login`. It SHALL fetch `stable` from that remote and move the machine only when the recorded `commit` is an ancestor of its tip. Each refusal SHALL change nothing, say why and what to run instead, and end with status 1 (not a fast-forward) or 2 (wrong use, no record, no source in the record, another ref, the bot's remote, the fetch failed). Source: `uellue-bot/werkstatt#94`, the issue's list and decision 226.

#### Scenario: Not a fast-forward (from the issue)

- **WHEN** `stable` of the recorded remote does not contain the recorded commit
- **THEN** the command says that `stable` is not a fast-forward of the enrolled commit, names both, runs no step, and ends with status 1

#### Scenario: A remote as argument (from the issue)

- **WHEN** `werkstatt-upgrade https://github.com/uellue-bot/werkstatt` runs, or `--remote`, `--branch` or a ref is given
- **THEN** it ends with status 2, fetches nothing and runs no step

#### Scenario: No enrolment record (from the issue)

- **WHEN** `/etc/werkstatt/enrolment` does not exist, or has no `werkstatt_remote`
- **THEN** it ends with status 2, fetches nothing, and names the command for the workstation, `devvm -n VM setup-dev --enrol-commit ID`

#### Scenario: Already at the tip (assumed)

- **WHEN** the tip of `stable` is the recorded commit
- **THEN** it says the machine is at the release and ends with status 0, changing nothing

### Requirement: What would change is shown before anything changes

Before it changes anything, the command SHALL show, in full (no line cut, no limit on lines), with every character outside printable ASCII escaped: the commits between the two; the diff of the instruction text as the enrolled commit's placing step builds it from each tree, the kaizen plugin's standing instructions at each tree's pin included; the diff of the settings templates, of `enrolment/installs`, of `enrolment/kaizen.pin` and of the SessionStart hook; the names of every other file under `enrolment/` that changes; and the files and plugins that would be removed. It SHALL run no code of the new commit before the move, and SHALL offer no move when it cannot build what it shows. Source: decision 226; the reviews of 2026-12-16 (A and B, blocking). On a terminal it SHALL then ask and go on only on a typed `yes`; without a terminal it SHALL end, changing nothing, with the line that moves the machine, `werkstatt-upgrade --to FULL-ID`. Source: decision 226 ("shows what would change … and reconciles").

#### Scenario: Shown without a terminal (assumed)

- **WHEN** a newer commit's instruction line differs and the command runs without a terminal
- **THEN** its output holds the diff of that line and the last line `werkstatt-upgrade --to <the tip's full id>`, and no step has run

### Requirement: `--to` moves to the commit that was shown, and only to it

`werkstatt-upgrade --to ID` SHALL take a full id and go on only when it is the tip of `stable` after a fresh fetch; otherwise it SHALL refuse with status 1 and show the new tip's changes. It SHALL unpack the tree of that commit as root at `/var/lib/devvm/enrolment/<commit>`, run its `enrolment/enrol` with the record's machine name, checkouts and upstreams and devvm's parameter file, without a Claude token, and stop with that status when it fails. Source: decision 226 ("runs it on the principal's yes in the chat").

#### Scenario: Enrolled at one commit, then at a later one (from the issue)

- **WHEN** the later commit's tree places another instruction line, another managed setting and no longer places one command, and `werkstatt-upgrade --to LATER` runs
- **THEN** the placed instruction text and settings are the later commit's, the command the later commit does not place is gone, the record names the later commit, and nothing else the first placed is left that the second does not place

#### Scenario: stable moved after it was shown (assumed)

- **WHEN** `--to` names a commit that is no longer the tip
- **THEN** it refuses with status 1, runs no step, and the last line names the new tip

### Requirement: What the old commit placed and the new one does not is removed; what the session made stays

After the machine half ended well, the command SHALL remove every file that the old commit's `enrolment/placed` names and the new commit's does not, only under `/etc/claude-code/`, `/etc/werkstatt/`, `/opt/werkstatt/bin/` and `/usr/local/bin/werkstatt-*`, and SHALL uninstall every plugin of the old `enrolment/installs` that the new one does not list. It SHALL NOT touch the checkouts, worktrees, the auto memory, `~/.local/state/werkstatt/` or anything else a session made. At its end it SHALL list the auto memory (`werkstatt-loaded --memory`) for the principal's review, and say that devvm on the workstation still names the old commit. Source: decision 226 ("reconciles with what is in the machine"); this piece's request.

A move begun and not finished (the machine half failed after the record named the new commit, or a removal failed) SHALL be noted in a root-owned file, and the next run SHALL resume from the old commit. Source: the review of the build, finding 1.

#### Scenario: A failed move is resumed (assumed)

- **WHEN** the machine half failed after `10-machine` wrote the new commit into the record, and `werkstatt-upgrade --to TIP` runs again
- **THEN** it runs the machine half again and removes what the old commit placed and the new one does not, and then `--check` says the machine is at the release

#### Scenario: stable went back after a failed move (assumed)

- **WHEN** a move from OLD to NEW failed after the record named NEW, and `stable` no longer contains NEW
- **THEN** `--check` says so in one line, and `--to` refuses with status 1, runs no step, and names `devvm -n VM setup-dev --enrol-commit OLD`

#### Scenario: A signal to the command alone (assumed)

- **WHEN** the command gets SIGTERM, SIGHUP or SIGINT while a step runs
- **THEN** the step gets the signal, the command ends with status 128 + N once the step has ended, and its scratch repository is removed

#### Scenario: Two runs at the same time (assumed)

- **WHEN** a `werkstatt-upgrade` runs in the machine and a second one starts, other than `--check`
- **THEN** the second ends with status 1, says that another run holds the lock on `/var/lib/devvm/enrolment`, and changes nothing; `--check` still answers

#### Scenario: A session's files stay (assumed)

- **WHEN** the auto memory holds `MEMORY.md` and a checkout holds a worktree, and the upgrade runs
- **THEN** both are unchanged, and the output lists `MEMORY.md`

### Requirement: Whether a newer release exists, in one line

`werkstatt-upgrade --check` SHALL read the tip of `stable` (fetching its history only when the tip is not the recorded commit) and print one line: that the machine is at the release, that a newer release exists (with its id and the command to show it), that a move was not finished and what runs next, or why it cannot tell; it SHALL change nothing and end with status 0 when it could tell, 2 otherwise. Source: decision 226 ("The session offers it when a newer release exists").

#### Scenario: A newer release (assumed)

- **WHEN** `stable` has a commit after the recorded one
- **THEN** the line says a newer release exists and names `werkstatt-upgrade`, and the status is 0
