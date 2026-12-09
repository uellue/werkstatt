# Probes on the real board

In `werkstatt-dev`, 2026-12-09, on https://github.com/users/uellue-bot/projects/1, with the classic project token the principal placed in the machine. Not reviewed by a person.

## The token

`GH_TOKEN=... gh api -i user`, the header only: `X-Oauth-Scopes: project` and the login `uellue-bot`; the file's mode 600. Later the principal added `read:org` and `read:discussion` (round 123): `X-Oauth-Scopes: project, read:discussion, read:org`.

## gh's project commands with a token that has only `project`

- `gh project item-add 1 --owner uellue-bot --url https://github.com/uellue-bot/werkstatt/issues/95`: status 1, standard output empty, standard error `unknown owner type`.
- The same with `--owner "@me"`: status 1, `error: your authentication token is missing required scopes [read:org read:discussion]`.

gh 2.46.0 (Debian 2.46.0-3). Consequence: `werkstatt-board` writes with GraphQL mutations (`addProjectV2ItemById`, `updateProjectV2ItemFieldValue`, `updateProjectV2Field`) through `gh api graphql --input -`, which work with `project` alone. What a plain `gh project item-add` prints was therefore not probed; the guard's rule (decision 3) stands as specified.

## The board mode and the writes

- `werkstatt-read --board uellue-bot 1` on the empty board: status 0, "0 cards".
- `werkstatt-board columns uellue-bot 1 Backlog Next "for the principal" "agent working" "waiting on someone else" done`: status 0; GitHub took `updateProjectV2Field` with the options.
- `werkstatt-board status uellue-bot 1 REPO#N COLUMN` for the 90 open issues and pull requests of `uellue-bot/werkstatt`, `uellue-bot/devvm` and `uellue-bot/skills`: 90 times status 0.
- `werkstatt-read --board uellue-bot 1` afterwards: status 0, "90 cards; 5 the principal's, 85 data, 0 doubtful, 0 not readable"; Status 70 Backlog, 8 Next, 1 agent working, 11 for the principal, as written. The 5 are the issues the principal opened.

## Not probed yet

- A card from a repository of the user `uellue` or of the organization `modama-rdm` (requirements, section 6, `[unknown]`).
