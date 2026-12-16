## ADDED Requirements

### Requirement: Naming a tracker link or a reading form is not reading it
The hook SHALL let pass a command whose only mentions of a GitHub address or of a reading form of `gh` stand in the body of a here-document or in the code of an isolated Python program that can reach neither the network nor another program, provided every program the command runs runs neither its input nor a file the command could write. It SHALL judge every other command whole, as before; an unquoted here-document with `$`, a backquote or a backslash, and the code of node, perl, ruby or php, count as code. Source: `uellue-bot/werkstatt#129` (the principal: "file it and immediately start working on it, please!"); this change's design, decisions 1 to 3 (agent's proposal).

#### Scenario: A here-document that names a reading form (assumed)
- **WHEN** a session calls `cat > /tmp/s/issue.md <<'EOF'` with a body that holds `gh issue view 3`
- **THEN** the hook does not deny the call

#### Scenario: An isolated program that edits local files (assumed)
- **WHEN** a session calls `python3 -I - <<'EOF'` with a program that imports `json` and `pathlib` and writes an issue's link into a local file
- **THEN** the hook does not deny the call

#### Scenario: A one-line isolated program with an issue's link (assumed)
- **WHEN** a session calls `python3 -I -c '…'` whose code holds an issue's link as a string and opens and writes a local JSON file
- **THEN** the hook does not deny the call

#### Scenario: A here-document that becomes code (assumed)
- **WHEN** a session calls `cat <<'EOF' | sh` with a body that holds `gh issue view 3`
- **THEN** the call is denied

#### Scenario: A command substitution in a here-document (assumed)
- **WHEN** a session calls `cat <<EOF` with a body that holds `$(gh issue view 3)`
- **THEN** the call is denied

#### Scenario: An inline program that can fetch (assumed)
- **WHEN** a session calls `python3 -I -c` with code that uses `__import__`, `getattr`, `exec`, `importlib`, `subprocess` or `os.system`, and a GitHub address in the command
- **THEN** the call is denied

### Requirement: Reads through runners and hidden names are denied
The hook SHALL deny, beside a GitHub address, an interpreter whose code follows on the lines after it or whose script's name the command names once more; and SHALL deny a reading form of `gh` named through braces, a shell pattern, an assignment or a git alias, and a `gh` call whose deciding words `xargs` supplies from its input. Source: this change's design, decision 4 (agent's proposal, found while testing).

#### Scenario: A program piped in from a here-document (assumed)
- **WHEN** a session calls `cat <<'EOF' | python3 -I` with a body that fetches `https://api.github.com/repos/o/r/issues/1`
- **THEN** the call is denied

#### Scenario: A script the command wrote (assumed)
- **WHEN** a session calls `echo "…urlopen('https://api.github.com/repos/o/r/issues/1')…" > /tmp/g.py && python3 /tmp/g.py`
- **THEN** the call is denied

#### Scenario: gh in braces (assumed)
- **WHEN** a session calls `{gh,issue} view 3`
- **THEN** the call is denied
