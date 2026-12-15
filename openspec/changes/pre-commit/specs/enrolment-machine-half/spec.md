## ADDED Requirements

### Requirement: The programs of the repository's check

The install step SHALL install pre-commit at the release `enrolment/installs` names, from PyPI into a virtual environment of its own under `~/.local`, with a Python 3.11 or later; where the machine has none, it SHALL first install the family's newer Python (`python3.11` and `python3.11-venv` with apt, `python3.12` with dnf). It SHALL install gitleaks from GitHub's release archive for linux x64 at the version the list names, and SHALL refuse the archive, unpacking nothing, when its SHA256 differs from the list's. A program already at the named version is left as it is. Source: `uellue-bot/werkstatt#87`, the principal's answers Q1 (every checkout needs pre-commit) and Q2 (gitleaks as the published release binary, its checksum checked, installed by the agent machine's setup and by CI).

#### Scenario: gitleaks with another checksum (assumed)

- **WHEN** the downloaded archive's SHA256 differs from the one on the `gitleaks=` line
- **THEN** the step stops, says that the archive does not match and that nothing was unpacked, and runs no `tar`

#### Scenario: pre-commit on Rocky 9 (assumed)

- **WHEN** the machine's `python3` is Python 3.9 and the package tool is dnf
- **THEN** the step installs `python3.12` and makes pre-commit's virtual environment with it

### Requirement: The hooks of each checkout are switched on

The placing step SHALL set `core.hooksPath .githooks` in each checkout that has a folder `.githooks` and no `core.hooksPath` of its own, and say so; a value set before SHALL be kept. Only agent machines run the enrolment, so this never happens on the workstation or the host. Source: `uellue-bot/werkstatt#87`, the principal's answer Q6 ("For now we can just switch on, since we run repo code anyway").

#### Scenario: A checkout with hooks (assumed)

- **WHEN** a checkout tracks `.githooks/pre-commit` and has no `core.hooksPath`
- **THEN** after the enrolment its `core.hooksPath` is `.githooks`, and the enrolment's output says that the hooks of that checkout are switched on

#### Scenario: A hooks path set before (assumed)

- **WHEN** a checkout has a folder `.githooks` and `core.hooksPath` is `/elsewhere`
- **THEN** it stays `/elsewhere`, and the output says it was set already and kept
