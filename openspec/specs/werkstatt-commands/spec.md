# werkstatt-commands Specification

## Purpose

Two commands on the workstation. `werkstatt init` logs in once as the bot and writes Werkstatt's settings; `werkstatt create -n NAME --from URL` prepares the bot's fork of an existing public repository, makes the agent machine with devvm, runs the enrolment, puts the machine's GitHub token in and ends with `werkstatt-done`. They are for the person who sets up agent machines, with no `DEVVM_ENROL_…` lines or parameter file by hand.

Specified in the change w1-werkstatt-commands, archived 2026-12-07.

"Answer n" is the principal's answer to point n of `uellue-bot/werkstatt` issue 27 (2026-12-04); "review" and "line comment" are theirs on pull request 24 (2026-12-04); "question n" is their answer to question n of this change's first version (2026-12-04, quoted in `design.md`). Decisions are those of `design.md` of this change. `egg-bot` (account number 222) stands for the bot, `me` (number 111) for the principal.

## Requirements

### Requirement: Werkstatt's settings are one file of the workstation

`werkstatt` SHALL read its settings from `~/.config/werkstatt/site.env` only (under `$XDG_CONFIG_HOME` when set), as lines `WERKSTATT_NAME='value'`, without running the file as shell and without reading a setting from the environment (line comments: "a global config adjacent to current devvm config", "Please prefix all env variables with `WERKSTATT_`"; decision 2). The settings are `WERKSTATT_BOT_LOGIN`, `WERKSTATT_BOT_ID`, `WERKSTATT_BOT_NAME`, `WERKSTATT_BOT_EMAIL`, `WERKSTATT_PRINCIPAL_LOGIN`, `WERKSTATT_PRINCIPAL_ID` and `WERKSTATT_ENROL_SOURCE`. The file holds no secret.

#### Scenario: A setting in the environment does not count (assumed)

- **WHEN** the file names `egg-bot` and `werkstatt create` runs with `WERKSTATT_BOT_LOGIN=other` in its environment
- **THEN** the command works as `egg-bot` and says that it ignored the variable

#### Scenario: A line that is not a setting (assumed)

- **WHEN** the file holds the line `WERKSTATT_BOT_LOGIN=$(touch /tmp/x)` or a line that is not `WERKSTATT_NAME=value`
- **THEN** the command stops, names the file and the line number, and has run nothing of the line

#### Scenario: No settings yet (assumed)

- **WHEN** `werkstatt create` runs before `werkstatt init`
- **THEN** it stops before it asks or makes anything and names `werkstatt init`

### Requirement: `werkstatt init` takes the bot's administrative token and writes the settings

`werkstatt init` SHALL print a pre-filled link to GitHub's form for a classic personal access token with the scope `repo` and a description naming Werkstatt and the date, SHALL read the token at the prompt `[bot-token]` without echo, and SHALL take it only when GitHub reports it as an account that is not the principal's and its scopes (the header `X-OAuth-Scopes`) are exactly `repo`; a fine-grained token SHALL be refused. It SHALL then ask for each setting: the bot's login, name and address from the token's account, the principal's login from the principal's own `gh` login (without that login: typed, looked up and confirmed, as the scenario below has it), and the Werkstatt version to enrol by default (review: "`werkstatt init` to set up bot account identity and administrative token"; the principal, 2026-12-04: "First, we keep the bot's token ourselves in a file and pass it to gh."; decisions 2 and 3). It SHALL NOT ask for the account numbers: it SHALL take them from GitHub, the bot's from the token's account and the principal's from the principal's `gh` login or GitHub's answer for the typed login, and keep them in the settings (the principal, 2026-12-07, `uellue-bot/werkstatt#35`: "GitHub account number we don't need to confirm with the user, I cannot really check that. The name counts"). It SHALL NOT let a login be typed where it comes from an account: `[bot-login]` SHALL ask `The token belongs to the GitHub account LOGIN. Is that the bot? [Y/n]`, and `[principal-login]`, with the principal's own `gh` logged in, whether that account is the principal; Enter or `y` SHALL take the login, any other answer SHALL stop with nothing written (the principal, 2026-12-07, `uellue-bot/werkstatt#45`: "it is good to confirm the login, it should just be clear that we can't change it, so options are accept or abort"; a typed login would be stored with that account's number: review of these fixes, finding 3). It SHALL write the token to `~/.config/werkstatt/bot-token` (mode 600, never through a link), the settings and `~/.config/werkstatt/enrol-params` (the lines `bot_name`, `bot_email`, `bot_login`, `principal_id`, `principal_login` of the README) once, at the end, after a confirmation that shows them and the token's scopes. It SHALL run no `gh auth` command. On a second run it SHALL offer the files' values, Enter at `[bot-token]` keeping the token, which is checked again, and say which lines changed.

#### Scenario: init checks every dependency first (the principal, 2026-12-07, `uellue-bot/werkstatt#38`: "Generally, `werkstatt init` should check for all dependencies being in place, first"; on Claude Code: "Yes, it should name the mising Claude and point out that some Claude somewhere will be needed to create the token -- doesn't have to be on that machine.")

- **WHEN** `werkstatt init` starts on a workstation where `git`, `gh`, `curl` or devvm is missing, or `devvm ls -a` (run in `/` and without any `GIT_*` variable, so that no project's `.devvm/` is read; the latter: review of these fixes, finding 2) fails because devvm's own prerequisites are missing
- **THEN** before its first question and before any call of `gh`, `init` lists every missing one in one go, each with the command to install it on Debian (`sudo apt install …`; devvm's first install of the README; devvm's own report as devvm prints it; while devvm is missing or `devvm ls -a` fails and `~/.ssh/` holds no `id_*.pub` file, the pattern `devvm setup` offers, an SSH key, `ssh-keygen -t ed25519`, since `devvm setup` asks for one: `uellue-bot/werkstatt#43`, `uellue-bot/devvm#18`), and stops with nothing written; a missing Claude Code is named, with the line that a Claude Code on this or another machine is needed to make the Claude token, and does not stop `init`

#### Scenario: A first init (review; the principal, 2026-12-04)

- **WHEN** the principal runs `werkstatt init`, makes a classic token with the link in the browser profile of `egg-bot`, pastes it, presses Enter at each default and answers `y`
- **THEN** `~/.config/werkstatt/bot-token` holds it with mode 600; `site.env` holds the seven settings with `egg-bot`, `222`, `me` and `111`; the parameter file holds the five lines; no `gh auth` command ran; and the last lines name `werkstatt create`

#### Scenario: No bot account yet (the principal, 2026-12-07, `uellue-bot/werkstatt#44`: "how is the situation handled where users don't have a bot account yet?"; the lean asked there: "Sounds good!")

- **WHEN** `bot-token` holds no token and the principal answers `[bot-account] Does the bot have a GitHub account already? [Y/n]` with anything but Enter or `y`
- **THEN** `init` prints the short steps to make one (a browser profile of its own, sign-up at `https://github.com/signup` with an address of its own, two-factor authentication, `werkstatt init` again) and stops before the token step with nothing written; the README holds the same steps. With a token kept, the question is not asked

#### Scenario: The version to enrol is resolved (the principal, 2026-12-07, `uellue-bot/werkstatt#43`: "I could tell it to enroll a non-existing branch. We need to check that.")

- **WHEN** the principal gives at `[enrol-source]` a repository GitHub does not serve publicly, or a branch or tag that repository does not have (resolved with `git ls-remote`, as `create`'s `werkstatt`), or keeps the default `https://github.com/uellue/werkstatt@stable` while there is no `stable`
- **THEN** `init` says which was not found, the repository or the branch or tag, and asks again; for the default it says that there is no release yet and to give a candidate, such as `https://github.com/uellue-bot/werkstatt@FULL-COMMIT-ID`; a full commit id is taken without a check

#### Scenario: The logins are confirmed, not edited (the principal, 2026-12-07, `uellue-bot/werkstatt#45`)

- **WHEN** `init` asks `[bot-login] The token belongs to the GitHub account egg-bot. Is that the bot? [Y/n]`, or `[principal-login]` with the principal's own `gh` logged in as `me`, and the principal answers anything but Enter or `y` (`n`, or a login)
- **THEN** `init` stops there, says that nothing was written and how to go on (the token made as the bot; `gh auth login` as the principal), and writes nothing

#### Scenario: The principal's own account is refused as the bot (assumed; security)

- **WHEN** the pasted token is one of `me`, the account the principal's own `gh` is logged in with
- **THEN** `init` says that this is a token of the principal's own account, keeps nothing and asks again; an empty line stops it with nothing written

#### Scenario: A token with too much or too little (the directing session's brief, 2026-12-04; the allowed list: the last look at the change, the same day; security)

- **WHEN** the pasted token has any scope besides `repo` (such as `delete_repo`, `admin:org`, `workflow`, `gist`, `delete:packages` or `user`), lacks `repo`, is a fine-grained token, or is no classic token at all
- **THEN** `init` names the extra scopes or what is wrong, says to make a new token with `repo` only, keeps nothing, and asks again

#### Scenario: A link at Werkstatt's folder or the token file (the narrow look at the keyring fix)

- **WHEN** `~/.config/werkstatt` or `~/.config/werkstatt/bot-token` is a symbolic link
- **THEN** `init` and `create` stop, name it, and write and read nothing through it

#### Scenario: Nothing of the principal's is changed (assumed; security)

- **WHEN** `init` has ended, with or without settings written
- **THEN** `~/.gitconfig`, `~/.config/gh/` and the principal's own gh login are as before; gh as the principal only read who is logged in

#### Scenario: init without the principal's own gh login (the principal, 2026-12-05: "You mean it will just fail if I'm not logged in with `gh`? Can it not ask me for my GitHub username in that case?"; security)

- **WHEN** the principal's own `gh` is not logged in or answers with an error, and the principal runs `werkstatt init`
- **THEN** `init` does not stop: it says that its check is weaker than a `gh` login and that `gh auth login` gives the stronger one; it asks `[principal-login]` with no default; it refuses a login outside GitHub's form (letters, digits, single hyphens, at most 39 characters) without asking GitHub; it looks a login up without a token at `https://api.github.com/users/LOGIN`, refuses one GitHub does not know and one that is the bot's by login or number, and asks again; it shows the login GitHub gives, not the number (`uellue-bot/werkstatt#35`, 2026-12-07), and asks `[principal]` `y`, saying that this account's texts will count as the principal's for `werkstatt-read`; any other answer writes nothing. With the principal's `gh` logged in, nothing of this is asked and GitHub is not asked without a login

#### Scenario: The answer no (answer 5)

- **WHEN** the principal answers anything but Enter or `y` at the last confirmation, or the input ends there
- **THEN** no token file, no settings and no parameter file are written or changed, and `init` says that the token was not kept and where the bot deletes it

### Requirement: The administrative token reaches only the bot's gh calls

No part of `werkstatt` SHALL pass the administrative token in an argument, on standard input, in a file other than `bot-token`, in its output, or to any child but a `gh` that acts as the bot. Acts as the bot SHALL be children `gh` with the token as `GH_TOKEN`, an empty `GH_CONFIG_DIR` of their own, and without `GITHUB_TOKEN`, `GH_ENTERPRISE_TOKEN` and `GH_HOST`; `devvm` and its children SHALL get neither `GH_TOKEN` nor `GH_CONFIG_DIR` (decisions 3 and 4). Before the first act of a run as either account, `werkstatt` SHALL compare the account number and login GitHub reports for that token or login with the settings and stop on a difference.

#### Scenario: A token in the principal's environment is not used as the bot's (assumed; security)

- **WHEN** `werkstatt create` runs with `GH_TOKEN` set to a token of `me`
- **THEN** every act as the bot is done by `egg-bot`; no act as the bot is done by `me`

#### Scenario: Where the token is not (assumed; security)

- **WHEN** `werkstatt init` and `werkstatt create` run against stubs of `gh` and `devvm` that record their arguments, environment and standard input
- **THEN** the token appears in no argument, no standard input and not in the commands' output; only in the environment of `gh` calls as the bot, as `GH_TOKEN`; no record of `devvm` holds `GH_TOKEN` or `GH_CONFIG_DIR`; and no file but `bot-token` holds it

#### Scenario: Another account is logged in (assumed; the login: review of w1, finding 5)

- **WHEN** the token in `bot-token` belongs to an account whose number or login is not `WERKSTATT_BOT_ID` and `WERKSTATT_BOT_LOGIN`, or the principal's `gh` is logged in with another number or login than `WERKSTATT_PRINCIPAL_ID` and `WERKSTATT_PRINCIPAL_LOGIN`, or `bot-token` is missing
- **THEN** `create` stops before it asks or makes anything, names both accounts, and names `werkstatt init`

### Requirement: Every parameter shows its default and every step asks

`werkstatt create` SHALL show each parameter with its default where it has one, keep it on Enter and take a typed value instead; and SHALL, before each step that makes or changes something, say what it will do, where and as which account, ask `[Y/n]`, and go on at Enter or `y`. Any other answer, or the end of input, SHALL stop the command with a list of what exists so far and the command to go on. Four questions SHALL ask `[y/N]` instead and take only `y` as yes: `[delete-claude-token]`, `[principal]` of `init`, `[token-permissions]` and, at `limit`, setting a new limit when one is set already [D 141: 395, 398]. Each question SHALL carry its name of the table below in brackets. A step whose work is found done SHALL say so and ask nothing. A parameter that an option gives (`-n`, `--from`, `--werkstatt`, `--claude-token-file`) SHALL NOT be asked again, and `create` SHALL show every parameter's value in a summary before its first step; no option answers a step's question (the principal, 2026-12-07, `uellue-bot/werkstatt#36`: "VM name and upstream repo doesn't need to be repeated.", which reverses answer 5's confirmation of every parameter and the double check kept on 2026-12-05; decision 5 for the steps).

#### Scenario: The parameters and steps of create (answer 5; the steps: runbook `new-repository.md`, steps 2 to 4, 7 and 8)

- **WHEN** `werkstatt create -n agent-1 --from https://github.com/me/project` runs for a public repository that `egg-bot` has not forked
- **THEN** it asks, in this order, `name` and `from` only when `-n` and `--from` are not given, `werkstatt` only without `--werkstatt`, `claude-token` only without `--claude-token-file` (`uellue-bot/werkstatt#36`), and shows the four values before `fork`:

| Name | Parameter or step | Default, or as whom |
|---|---|---|
| `name` | the machine's name | the upstream's repository name |
| `from` | the upstream | no default |
| `werkstatt` | the Werkstatt version | `WERKSTATT_ENROL_SOURCE`; shown with the full commit id |
| `claude-token` | the Claude token's file | none |
| `fork` | fork upstream as `egg-bot/project` | the bot |
| `issues` | switch Issues on, on the fork | the bot |
| `invite` | invite `me` to the fork with write access | the bot |
| `accept` | accept that invitation | the principal |
| `limit` | limit comments on the fork to collaborators for six months | the bot |
| `label` | make the label `idea` on the fork; the question says that it is for parking ideas as issues and that no issue is opened (`uellue-bot/werkstatt#40`, 2026-12-07) | the bot |
| `token` | the machine's GitHub token: the link, then the prompt | the principal, in the browser as the bot |
| `machine` | `devvm -n agent-1 create --agent --from https://github.com/me/project` | the workstation |
| `enrol` | `devvm -n agent-1 setup-dev` with the enrolment's four options | the workstation |
| `token-in` | send the token into the machine | the workstation |

  and then runs `werkstatt-done` in the machine without asking

#### Scenario: Enter means yes at a step, no at the four exceptions ([D 141: 395, 398])

- **WHEN** the principal presses Enter at every step of `create`, and at `[principal]`, `[token-permissions]`, `[delete-claude-token]` or at `limit` with a limit set already
- **THEN** `create` goes through every step; `[principal]` and `[token-permissions]` stop, `[delete-claude-token]` keeps the file, and the limit found stays

#### Scenario: A wrong answer makes nothing (answer 5)

- **WHEN** the principal answers `n` at `fork`
- **THEN** no fork exists, no later step ran, and the last lines say that nothing was made and name the same command to start again

#### Scenario: Found done (E56; runbook `agent-account.md`, step 0; the limit: review of w1, finding 5)

- **WHEN** the fork exists with Issues on, `me` as a collaborator and the label `idea`
- **THEN** `create` says so for `fork`, `issues`, `invite`, `accept` and `label` and asks at none of them; at `limit` it shows the limit GitHub reports with its end date and asks before it sets a new one; any answer but `y` keeps the current limit and goes on

#### Scenario: A second machine on the same fork (w2's question 5: "One just has to specify a VM name in that case."; decision 14)

- **WHEN** `agent-1` works on `egg-bot/project` and `werkstatt create -n agent-2 --from https://github.com/me/project` runs
- **THEN** the steps on GitHub are found done and the fork is reused; at `token` the link carries `agent-2` as its name and `create` takes a new token for `agent-2`; `agent-1` and its token are not touched

#### Scenario: A second start goes on (E56; decision 10)

- **WHEN** `create` was interrupted after `machine` and the same command is started again
- **THEN** it finds the steps on GitHub done, says that an agent machine `agent-1` exists and from which remote devvm says it was made, asks whether to go on with it, and at `y` goes on with `token`, where it says that the token pasted before was not kept and names the page where the bot deletes it; when that remote is not the upstream given, it stops

#### Scenario: Nothing is deleted (decision 10)

- **WHEN** `create` stops at any step, by an answer, an error or an interrupt
- **THEN** it has deleted nothing on GitHub, no machine, and no file but a Claude token's file at `[delete-claude-token]` `y`; its last lines list what exists, and for a token already made the page where the bot deletes it. (`werkstatt tokens` deletes a machine at `[destroy NAME]` `y`, see its requirement.)

### Requirement: An upstream is an existing public repository on GitHub, named in one form

`create` SHALL take the upstream only as `https://github.com/OWNER/REPO`, with or without `.git`, OWNER and REPO in ASCII letters, digits, `.`, `_` and `-` and not starting with `-` or `.`; SHALL leave out one trailing `/` of `--from` and `--add-repo`, as a URL copied from the browser has it (`uellue-bot/werkstatt#96`, the principal: "it was the trailing slash"); SHALL refuse a second `--from`; and SHALL stop before it asks for a step when GitHub does not know the repository or reports it as private (line comment: "Normally one will start with an existing repo."; question 5, 2026-12-04: "We don't handle an upstream that doesn't exist yet"; a private upstream is `uellue-bot/werkstatt#29`; security).

#### Scenario: A name that is not a repository's (assumed; security)

- **WHEN** `--from` is `https://github.com/me/project;touch x`, `https://github.com/me/../egg-bot/project`, `https://github.com/me/-x`, `git@github.com:me/project` or `https://www.github.com/me/project`
- **THEN** `create` stops, shows the form it takes, has called neither `gh` nor `devvm`, and no file `x` exists

#### Scenario: A trailing slash (`uellue-bot/werkstatt#96`)

- **WHEN** `--from` is `https://github.com/me/project/` and `--add-repo` is `https://github.com/me/lib/`
- **THEN** `create` goes on with `https://github.com/me/project` and `https://github.com/me/lib`, without the slash, in every step and in the machine's parameters; `werkstatt add` does the same with `--add-repo`

#### Scenario: A typo (question 5)

- **WHEN** `--from https://github.com/me/projetc` names no repository
- **THEN** `create` says that GitHub knows no such repository, as seen by the bot, and makes nothing

#### Scenario: A private upstream (question 5: "create an issue to implement that some time after we have it working smoothly with public ones")

- **WHEN** GitHub reports the upstream as private
- **THEN** `create` stops, says that a private upstream is not supported yet and names `uellue-bot/werkstatt#29`, and makes nothing

#### Scenario: Two upstreams (answer 3; question 1)

- **WHEN** `--from` is given twice
- **THEN** `create` stops before it asks anything, says that a machine with several repositories is not built yet, and names issue 27 of `uellue-bot/werkstatt`; it does not go on with the last one

### Requirement: The fork is derived and proved, not assumed

`create` SHALL take `BOT/<upstream's name>` as the fork only when GitHub reports it as a fork whose parent carries the upstream's repository number; SHALL offer to make it when no such repository exists; and SHALL stop when a repository of that name exists and is not that fork (line comment: "`--work` we will be able to derive from existing forks in `uellue-bot`."; decision 6). When the upstream's owner is the bot's account, `create` SHALL say that upstream and the work repository are one, with what follows as the enrolment says it, skip `fork`, and refuse nothing (answer 78 P: "Warn, say what is what, but no refusal.").

#### Scenario: A repository of that name that is not the fork (the harmless input)

- **WHEN** `egg-bot/project` exists with the description "egg: not a fork" and is no fork, or is a fork of `someone/project`
- **THEN** `create --from https://github.com/me/project` stops before any step, names `egg-bot/project` and what GitHub reports as its parent, and has made nothing on GitHub and no machine

#### Scenario: A hostile answer is shown as data (assumed; security)

- **WHEN** GitHub's answer for a repository holds a description or a name with an escape sequence or a line break
- **THEN** what `create` prints of it is printable ASCII on one line, and nothing of it is used as an argument, a path or a part of the link

#### Scenario: The fork is new (review: "forks if needed"; question 5: "we do support creating a fork if needed")

- **WHEN** the principal answers `y` at `fork`
- **THEN** `create` asks GitHub for the fork, waits until GitHub reports it with the upstream's number as its parent, and stops with a message after five minutes without it

### Requirement: The fork is prepared as the runbook has it, the invitation before the limit

At `y`, `create` SHALL switch Issues on, invite the principal with write access, accept the invitation with the principal's own `gh` login (without that login: in the principal's browser, checked as the bot, as the scenario below has it), set the limit `collaborators_only` for `six_months`, and make the label `idea`, in this order (runbook `new-repository.md`, steps 2 to 4: "Do this before step 3's limit: with the limit set and the invitation open, your own comments on the fork are shut out too."; line comment: "If we assume `gh` is authenticated with the normal user, can we also accept the invitation as a collaborator?"). It SHALL print the limit's end date as GitHub returns it. It changes nothing on upstream.

#### Scenario: The limit waits for the invitation (runbook, step 2)

- **WHEN** the principal answers `y` at `invite` and `n` at `accept`
- **THEN** no limit is set, and the last lines say that the invitation is open and that the limit comes after it

#### Scenario: accept without the principal's own gh login (the principal, 2026-12-05: "Can it not ask me for my GitHub username in that case?" and "I authorize this change"; security)

- **WHEN** the principal's own `gh` is not logged in or answers with an error, and `create` or `add` comes to `accept` for `egg-bot/project`
- **THEN** before any step it has looked up `WERKSTATT_PRINCIPAL_LOGIN` as the bot and compared the number with `WERKSTATT_PRINCIPAL_ID`; at `accept` it prints `https://github.com/egg-bot/project/invitations` for the principal's own browser, asks to confirm once it is accepted, then checks as the bot that `me` is a collaborator of the fork and asks again while not; when `me` already is one, the step is found done as before. `site.env` naming the bot as the principal stops it before anything is asked, with or without the principal's `gh`. With the principal's `gh` logged in, the invitation is accepted with it as before

#### Scenario: The limit's date (runbook, step 3: "Write down: `<fork> limit until <date>`")

- **WHEN** the limit is set
- **THEN** one of the last lines of `create` reads `egg-bot/project: comments limited to collaborators until <date>`, with the date of GitHub's answer

#### Scenario: The account has a limit of its own (GitHub's documentation, answer 409)

- **WHEN** GitHub answers the limit with 409
- **THEN** `create` says that a limit set on the bot's account covers the fork, and goes on

### Requirement: The machine's GitHub token comes from a pre-filled link and is pasted once

At `token`, `create` SHALL print a link to `https://github.com/settings/personal-access-tokens/new` that carries the machine's name as `name`, a `description`, the bot's login as `target_name`, `expires_in=30`, and the permissions of `design/runbooks/agent-account.md`, step 0: `write` for `contents`, `issues`, `pull_requests` and `workflows`, `read` for `actions`, `code_quality`, `statuses`, `vulnerability_alerts`, `deployments`, `security_events` and `repository_advisories` (answer 2: "let's keep the pre-filled link for now"; the principal, 2026-12-04, in the README: "30 days sounds about right, scope 'whatever is needed'"). It SHALL say to open it as the bot and to choose "All repositories" there, which the link cannot fill in (GitHub's form takes no parameter for the repository access: "Managing your personal access tokens", read 2026-12-07), and that the token then reaches every repository of the bot, so that a turned machine can push to every fork of the bot (`uellue-bot/werkstatt#67`; the principal, 2026-12-07: "for now we go with one token that has rights on all repos in uellue-bot … Extending the default scope is a very minimal fix for now"; it was "Only select repositories" and the fork before), and SHALL then read the token from the terminal without echo. It SHALL send the token on only when it is a fine-grained token, GitHub reports the bot's account number for it, and GitHub reports write access to the fork for it.

#### Scenario: The link holds no secret (security)

- **WHEN** `create` prints the link for the machine `agent-1`
- **THEN** its query holds only the parameters named above, URL-encoded, and nothing of `bot-token`

#### Scenario: The token is pasted once (E53)

- **WHEN** the principal pastes the token at the prompt
- **THEN** it is not echoed, it appears in no argument and no output of `create` or of a child, it reaches the machine on standard input and is written there only to gh's store, and `create` says that the machine's later snapshots hold it and that deleting it on GitHub is the remedy

#### Scenario: A token that is not the machine's (assumed; security)

- **WHEN** the pasted text is a classic token, a token of another account, or a token without write access to `egg-bot/project`
- **THEN** `create` says which of the three it is, sends nothing to a machine, and asks again; an empty line stops the command

#### Scenario: The end date (assumed)

- **WHEN** GitHub's answer for the token names its end date
- **THEN** `create` prints it, and says so when it is more than 30 days ahead

### Requirement: The machine is made and enrolled through devvm at a named commit of Werkstatt

`create` SHALL resolve `--werkstatt https://github.com/OWNER/REPO@REF` to a full commit id on the workstation, show it at `werkstatt`, and say when OWNER is the bot's account that agents write that repository's branches (line comment: "where do we specify which version of `werkstatt` we want to enroll? That should be a separate argument pointing to somewhere on GitHub?"; decision 8). At `machine` and `enrol` it SHALL run devvm's `create --agent --from` and `setup-dev` with that id, `enrolment/enrol`, the parameter file and the Claude token's file when one is named, pass devvm's own questions and output through, and stop with devvm's status when devvm fails (answer 4: "I'd say we wrap them and see where that goes!"; requirements D1 and D2 of `design.md`).

#### Scenario: A branch is resolved before anything runs (decision 8)

- **WHEN** `--werkstatt https://github.com/uellue/werkstatt@stable` is given
- **THEN** the parameter `werkstatt` shows the 40 digits `stable` points to now, and `setup-dev` is called with `--enrol-commit` and those digits

#### Scenario: A reference that does not exist (assumed)

- **WHEN** REF names no branch, tag or commit of that repository
- **THEN** `create` stops at the parameter, before any step

#### Scenario: devvm stops (answer 4)

- **WHEN** `devvm create` ends with status 1, or the principal answers devvm's question about the definition with `n`
- **THEN** `create` ends with that status, runs no later step, and lists what exists

#### Scenario: The Claude token's file (the principal, 2026-12-07, `uellue-bot/werkstatt#39`: "Yes, offering to make it readable for user only is friendlier"; "it would be nice to offer deleting the file. In many cases it will just be a temporary file.")

- **WHEN** the file named at `claude-token` or by `--claude-token-file` starts with `~` or `~/`, or others can read it
- **THEN** `~` and `~/` stand for the home folder; for a file others can read, `create` asks `[claude-token-mode]` whether to make it readable for the principal only (`chmod 600`, `[Y/n]`), sets mode 600 on `y` or Enter before devvm reads it, and on any other answer asks for another file; after `enrol` has succeeded, it says that the token now lies in the machine and asks `[delete-claude-token]` whether to delete the file (`[y/N]`), deleting it only on `y`. A symbolic link at the path is refused; the mode is changed through the file opened without following a link; and the file is deleted only while it is still the one chosen (the same device and inode, no link) (review of these fixes, finding 1)

#### Scenario: Run again by hand (requirement D2; README, "After `devvm reset`")

- **WHEN** the principal later runs `devvm -n agent-1 setup-dev` without options
- **THEN** the enrolment runs at the commit `create` named, and `devvm -n agent-1 status` shows that commit and its remote

### Requirement: create ends with the machine's own check and says what is not proved

After `token-in`, `create` SHALL run `werkstatt-done` in the machine, show its output as printable ASCII, and end with its status. Its last lines SHALL give the machine's name, upstream, the fork, Werkstatt's commit, the end dates of the limit and of the token, the command that starts a session, and that the token's reach beyond the fork was set on GitHub's form and is not checked.

#### Scenario: The last step is werkstatt-done (E55)

- **WHEN** every step was answered with `y` and the token reaches the fork only
- **THEN** the output shows `werkstatt-done`'s lines with the push to upstream refused and the push to the fork allowed, and `create` ends with status 0

#### Scenario: The check fails (E55)

- **WHEN** `werkstatt-done` ends with a status that is not 0
- **THEN** `create` ends with that status and says that the machine exists and is not ready

### Requirement: `werkstatt tokens` checks every token and offers to replace it or to delete the machine

`werkstatt tokens` SHALL check, one line each, the administrative token, the Disponent's GitHub and board tokens where they are kept, and the GitHub token of every agent machine that `devvm ls -a` lists and Werkstatt's enrolment enrolled; with `-n NAME`, only that machine's (`uellue-bot/werkstatt#76`; the principal, 2026-12-15: "`werkstatt -n <vm> renew` or also `werkstatt renew` for the host and all VMs tokens. It checks all tokens if they work. Revoked tokens should be flagged with a warning, expired is normal but need to be acted on. It then offers to renew the tokens, or alternatively delete the VM (might be a good entry point to not only renew tokens but also to review what VMs are catching dust)"; on the name: "Ok, let's run with that! `tokens` is also a term the user understands"). A machine's token SHALL be checked by the machine's own `gh` (`devvm -n NAME ssh`) and never brought to the workstation; its answer SHALL be read as data. Each line SHALL say that the token works, with its end date and the days left, or that it ends within 7 days, that it has expired, or, marked `WARNING`, that GitHub refuses it before its end date (revoked) or that it is not the bot's; a token that could not be checked SHALL be named with the reason. Since GitHub refuses an expired and a revoked token alike, `werkstatt` SHALL record the end date GitHub names for each token it takes (`init`, `disponent token github|project`, `[token-in]`) or finds working, in `~/.config/werkstatt/token-ends`, which holds no secret. The Claude tokens SHALL be named as not checked, with the command that replaces each. No token, nor any part of one, SHALL be printed or passed as an argument. In a terminal it SHALL then ask `[replace KEY] [Y/n]` for each workstation token that does not work or ends soon, and `[machine NAME]` for every machine: `r` replaces its GitHub token with `create`'s `[token]` and `[token-in]`, `d` deletes the machine after `[destroy NAME] [y/N]` (Enter keeps it: it guards data, [D 141: 398]), Enter leaves it. Without a terminal it SHALL list only. It SHALL end with status 1 while a GitHub token is left expired, refused, missing or not the bot's, else 0. An end date that is not a real date SHALL count as none; a workstation token whose file is gone or unfit SHALL count as missing and be offered; a machine whose `devvm` call fails or times out SHALL be named as not checked, and the next follows (review of the branch, findings 1, 2 and 4).

#### Scenario: Every token is listed (`uellue-bot/werkstatt#76`)

- **WHEN** `werkstatt tokens` runs without a terminal, with the three Disponent tokens kept and the machine `agent-1` holding a token that ends in 29 days
- **THEN** it prints a line for the administrative token, the Disponent's GitHub and board tokens (works, with the end date or "no end date"), its Claude token and `agent-1`'s Claude token (not checked, with the command that replaces it), and `agent-1`'s GitHub token (works, the end date, 28 or 29 days left), asks nothing, and ends with status 0

#### Scenario: Expired, revoked, ending soon (`uellue-bot/werkstatt#76`)

- **WHEN** `agent-1`'s token ends in 3 days; or GitHub refuses it and the recorded end date has passed; or GitHub refuses it before the recorded end date; or GitHub refuses the administrative token and no end date is recorded
- **THEN** the line says that it ends within 7 days (status 0); `EXPIRED on DATE` without a warning (status 1); `WARNING: revoked` with the end date (status 1); `WARNING` and "revoked, or ended (no end date recorded)" (status 1)

#### Scenario: A machine that does not run (`uellue-bot/werkstatt#76`)

- **WHEN** `agent-1` is shut off
- **THEN** its line says "not checked" with devvm's reason and the recorded end date with the days left, and the machine is not started

#### Scenario: Replace or delete (`uellue-bot/werkstatt#76`)

- **WHEN** in a terminal the principal answers `r` at `[machine agent-1]` and pastes a token that reaches the machine's forks; or `d` and then Enter at `[destroy agent-1]`; or `d` and `y`; or Enter
- **THEN** the new token is sent in at `[token-in]` and its end date recorded; the machine stays; `devvm -n agent-1 destroy -y` runs and the output names the page where the bot deletes the machine's token; nothing changes

### Requirement: werkstatt says which version runs

`werkstatt --version` SHALL print the commit of the clone it runs from, that commit's date, and whether it is a release (the tip of `stable` of `origin` or an ancestor of it, as `werkstatt-update --status` judges it) or a candidate, from the clone's own refs and without the network (`uellue-bot/werkstatt#34`, asked for by the principal during the field test of 2026-12-07; the same for devvm: `uellue-bot/devvm#16`).

#### Scenario: A release, a candidate, not known

- **WHEN** `werkstatt --version` runs from a clone whose `refs/werkstatt-update/release`, or else `refs/remotes/origin/stable`, is HEAD or a descendant of it; or is not; or neither ref exists
- **THEN** it prints the full commit id and date and says, in turn, a release, a candidate, or that whether it is a release is not known; it reaches no network
