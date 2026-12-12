## ADDED Requirements

### Requirement: `werkstatt create` passes the guest's image to devvm
`werkstatt create` SHALL take `--image SPEC` and pass it unchanged to `devvm create --agent`; without it, devvm's default SHALL hold. Source: round 136, item 361 and lean 72; design, decision 15.

#### Scenario: An Ubuntu agent machine (E82)
- **WHEN** the principal runs `werkstatt create -n NAME --from URL --image ubuntu:24.04`
- **THEN** the agent machine runs Ubuntu 24.04 and `werkstatt-done` in it reports every step of the enrolment done

#### Scenario: A SPEC devvm does not take stops before the first step
- **WHEN** the principal runs `werkstatt create -n NAME --from URL --image ubuntu:24.4`
- **THEN** create asks `devvm images ubuntu:24.4`, which makes nothing, shows devvm's reason with the short names, and stops with "Nothing was made." before any call to GitHub and before `[token]` (review 1 of this change, finding 3)

### Requirement: Install commands name the host's distribution
Where `werkstatt init` and `werkstatt disponent` name a command to install a missing program, they SHALL name the host family's (apt on Debian and Ubuntu, dnf on Rocky, read from `/etc/os-release`), and for gh GitHub's packages where the distribution has none or one older than the minimum. This replaces "on Debian" in the scenario "init checks every dependency first" of `werkstatt-commands`. Source: round 136, item 361; design, decisions 12 and 13.

#### Scenario: gh too old (E83)
- **WHEN** `werkstatt init` runs on an Ubuntu 24.04 workstation whose gh is the distribution's 2.45.0
- **THEN** init names the minimum gh version and GitHub's package repository, and stops before its first question

### Requirement: Werkstatt runs with Python 3.9 and newer
Werkstatt's host commands and the scripts it places in agent machines SHALL run with Python 3.9 and every newer release of the supported set, from the distribution, python.org or uv. Source: lean 71; research (Rocky 9's `/usr/bin/python3` is 3.9); design, decision 13.

#### Scenario: Oldest and newest Python (E83)
- **WHEN** `./check.sh` runs with Python 3.9 and with the newest Python release
- **THEN** both pass

### Requirement: Werkstatt runs with git 2.34 and newer
Werkstatt's host commands and the scripts it places in agent machines SHALL run with git 2.34, the oldest git of the supported set (Ubuntu 22.04), and every newer release of the set; `werkstatt init` SHALL name a git older than 2.34 as missing. Source: brief of phase 3 ("Decide git's minimum version from what the supported set ships"); design, decision 18.

#### Scenario: Oldest and newest git
- **WHEN** `./check.sh` runs on Ubuntu 22.04 (git 2.34.1) and on Ubuntu 26.04 (git 2.53.0)
- **THEN** both pass

#### Scenario: git too old
- **WHEN** `werkstatt init` runs where `git --version` says 2.30.2
- **THEN** init names "git 2.34 or newer (this git is 2.30.2)" among what is missing and stops before its first question

### Requirement: The enrolment installs per family
The enrolment SHALL choose apt or dnf from the machine's `/etc/os-release`, install the packages of the `apt=` or `dnf=` line of `enrolment/installs`, and install gh from GitHub's repository for the family, signed with GitHub's keys as `enrolment/keys/` holds them; it SHALL fetch no key from the network. Source: round 136, item 361; leans 71 and 73; design, decisions 10, 11, 14 and 19.

#### Scenario: A Rocky agent machine (E82)
- **WHEN** an agent machine on `rocky:9` is enrolled
- **THEN** gh from GitHub's rpm repository, Xvfb, xterm, xdotool, ImageMagick, Node.js and Claude Code are installed, and `werkstatt-done` reports every step done
