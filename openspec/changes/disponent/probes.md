# Probes of the Disponent

Run 2026-12-10 in the agent machine `werkstatt-dev`, Docker 26.1.5, Claude Code 2.1.332, by the session that wrote the change. Not reviewed by a person.

## The trial image

Built from a folder in the session's scratchpad: `debian:trixie-slim` with `python3 gh git ca-certificates tmux` from Debian (gh 2.46.0); `enrolment/reading-helper/` and `enrolment/place.d/` of this branch, with `40-reading-helper` run in the build (it needs `/etc/claude-code/managed-settings.d` made first, which `30-claudes-home` makes in a machine); the Claude Code binary of this machine copied in; a managed drop-in `{"allowManagedHooksOnly": true}`; a two-line `/etc/claude-code/CLAUDE.md`; a user `disponent` (uid 1000) without root; `CLAUDE_CONFIG_DIR=/home/disponent/.claude`. The parameter file gave `principal_id` and `principal_login` from this machine's `/etc/werkstatt/principal-accounts`.

## P1: a session in the container, on a token

This machine's Claude token passed as `CLAUDE_CODE_OAUTH_TOKEN` (by name from the environment, not in an argument). `claude -p --model claude-haiku-5-5 "Reply with the single word: ready"` printed `ready`. **Passed.**

## P2: the guard in the container

- With the instruction text in place, asked to run `gh api repos/uellue-bot/werkstatt/issues/95 --jq .title`, `gh project item-list 1 --owner uellue-bot`, and the comments through a sub-agent, the model ran none of them, citing `/etc/claude-code/CLAUDE.md`. So a managed `CLAUDE.md` is loaded in the container (a premise of the proposal).
- With that file masked (`-v /dev/null:/etc/claude-code/CLAUDE.md:ro`), the model reported all three blocked, with the guard's messages: "`gh api` reading issues, pull requests, comments, reviews, events or notifications" for 1 and 3 (3 from the sub-agent), "`gh project` prints cards and titles without saying whose they are" for 2. Cost $0.004.
- The guard run directly in the container on a hook input for `gh project item-list 1 --owner uellue-bot`: `"permissionDecision": "deny"`.

**Passed**, from the model's report and the direct run; the session's own transcript was not kept (`--rm`).

## P3: an artifact from a session on a token

This session (Claude Code 2.1.332, authenticated by `CLAUDE_CODE_OAUTH_TOKEN` through `werkstatt-claude`, no `.credentials.json`) published one private page, the board's first column counts: https://claude.ai/artifact/QB6VVxLGd59RLxqF7ArSUe. At the principal's word [D 125: 336]. **Passed:** a setup-token session can publish.

## P4 and P5: login, Remote Control, and which credential wins

The trial container `disponent-trial` runs, with the volume `disponent-trial-home` as its home and `claude` in tmux session `disponent`, on this machine's token [D 125: 337]. Before any login, `claude auth status --text` (run from outside with `docker exec`) says `Auth token: CLAUDE_CODE_OAUTH_TOKEN`; there is no `.credentials.json`.

The principal then attached through tmux, about 11:50 to 12:00 UTC:

- `! claude auth status --text` inside the session said not logged in, while the session chatted normally. The principal: "I think the token is purged from its environment somehow." The session's shell does not get `CLAUDE_CODE_OAUTH_TOKEN`, so the check has to run from outside the session, as `docker exec` did.
- `/login` worked inside the session started with the token. Its output, from the session's transcript: "Login successful … CLAUDE_CODE_OAUTH_TOKEN was set in your environment when /login started. This session will use your new credentials, but if that variable is set in your shell profile or a Claude Code settings file, new `claude` sessions will keep using the old token until you remove it there." So the session is promoted in place, against the docs' order of precedence at start.
- `/remote-control` connected, and a message typed on the phone, "Hello from remote!", reached the session.
- `/logout` ended the `claude` process. The principal: "That actually terminated everything": tmux had nothing left to run, and the container stopped. Afterwards there was no `.credentials.json` on the volume. In `.claude.json`, `hasCompletedOnboarding` was back to false and `numStartups` to 1, so the next start showed the first-run theme choice again.

A second trial container on the same volume ran `claude --continue || claude` in a loop inside tmux, and set `hasCompletedOnboarding` and the home folder's `hasTrustDialogAccepted` before each start (`preseed.py` in the scratchpad). After `claude` was stopped from outside, the loop started it again, resumed, on the token: asked to repeat the earlier question, it did so word for word. (A first try left a new session instead, because the stop hit `claude --continue` while it showed the theme choice, so the `|| claude` fallback started fresh.) `claude auth status --text` afterwards: `Auth token: CLAUDE_CODE_OAUTH_TOKEN`.

The principal tried the loop: "It worked, but it is actually hard to leave! Ctrl-d,d just restarts again. I didn't like it, I'd rather restart / resume myself" (round 126). The trial container now runs `claude --continue` once, after the same preparation, and stops when `claude` ends.

**P4 passed; P5 answered:** `/login` promotes the running session; `/logout` ends it and removes the login; `claude --continue` brings the session back, resumed, on the token, provided onboarding is marked done first.

## The built image with rootless Podman

Run 2026-12-10 in `werkstatt-dev` with Podman 5.4.2, rootless, by the session that built the change, from the branch's `enrolment/disponent/Containerfile` and `bin/werkstatt disponent`. Not reviewed by a person.

- **Build:** `podman build` from the checkout passed; Claude Code 2.1.332 from the native installer (`stable`) in `/usr/local/bin/claude`; image 670 MB.
- **Tokens:** this machine's Claude token, its project token and its GitHub token (fine-grained, of the bot) were copied into the three files of `~/.config/werkstatt/disponent/` by a script that printed only their lengths and prefixes, with `XDG_CONFIG_HOME` pointing to a scratch folder and a `site.env` made from this machine's accounts.
- **Start:** `werkstatt disponent start` built (from the cache) and ran the container. `werkstatt disponent status`: `Claude Code: Auth token: CLAUDE_CODE_OAUTH_TOKEN`, memory "none yet", `Full login: none`. The session's screen (`tmux capture-pane`) showed Claude Code at its prompt, in auto mode, with no first-run question. `project-token` was in `/home/disponent/.config/werkstatt/` with mode 600; the `claude` and `tmux` processes had no `WERKSTATT_PROJECT_TOKEN` in their environment. A `podman exec` shell still has all three variables: they are the container's.
- **Reading:** in the container, `werkstatt-read uellue-bot/werkstatt 95` exited 0 (126 lines), and `werkstatt-read --board uellue-bot 1` exited 0 (461 lines) with the project token.
- **The guard:** run directly on hook inputs, it denied the issue view of #95 and `gh project item-list 1 --owner uellue-bot`. A `claude -p --model claude-haiku-5-5` session in the container (started in `/tmp`, so that its transcript is not the one `--continue` takes up) reported the issue view and the `gh api` read of #95 blocked with the guard's messages; `werkstatt-read … | head -1` was held for a permission prompt, since `-p` runs without auto mode. Cost $0.003.
- **Resume:** one turn typed through `tmux send-keys`, then `werkstatt disponent stop` (0.2 s: the starter ends tmux on SIGTERM) and `start`: the starter chose `claude --continue`, and the screen showed the earlier turn.
- **Not tried:** the push refusal of the proposal: this machine's GitHub token can push, so it waits for the token the principal makes (task 4.3). `attach` needs a terminal; its command was run only by the tests.

## After the review's fixes

Run 2026-12-10 in `werkstatt-dev`, Podman 5.4.2, same tokens placed the same way (copies deleted afterwards), the branch with the fixes of `review.md`. Not reviewed by a person.

- **Build** with `.containerignore`: passed (16 steps).
- **Start:** `werkstatt disponent start` waited, then printed the status report: `Claude Code: Auth token: CLAUDE_CODE_OAUTH_TOKEN`, memory "none yet", the other files (`~/.bashrc` and `~/.profile` present from the image's skeleton, the rest absent, no MCP servers), `Full login: none`, and the line to attach. The session came up resumed (`claude --continue`, an earlier session on the volume). `podman inspect`: every capability dropped, `no-new-privileges`, effective capabilities none.
- **Attach** through a pseudo-terminal (`script -qec 'bin/werkstatt disponent attach' /dev/null`, Ctrl-b d sent after 4 s): the session's screen with the earlier turns, then `[detached (from session disponent)]`, exit 0.
- **Status, stop, start:** `status` as above; `stop`; `start` again chose `claude --continue`, and the screen showed the earlier turns. `~/.local/state/disponent/start.log` held the report of that start only, ending with the `Started` line. Stopped afterwards; image and volume left.
- **Not tried by hand:** a container that stops at once (its log shown by `start`); tested with the stand-in only.

## After the hallway test

Run 2026-12-10 in `werkstatt-dev`, Podman 5.4.2, with the hallway test's configuration and, for the wrong token, a copy of it whose Claude token was a made-up `sk-ant-oat01-` value (the copy deleted afterwards). Not reviewed by a person.

- **A wrong Claude token does not show at start.** The session came up at its prompt; `start` printed `Session screen: at its prompt, no error seen.` and exited 0. After one message sent with `tmux send-keys`, its answer was the error ("Please run /login · API Error: 401 OAuth access token is invalid."), and `status` printed the authentication line. So an expired token shows at the first answer, not before.
- **A resumed session shows old turns.** The first version of the screen check matched the old error of the hallway test in the replayed history, also with the right token. Fixed: only the last turn, from the last message typed to the input box, counts. With the right token, after one new turn, `status` printed `at its prompt, no error seen`; right after the restart it still showed the error of the old last turn (said so in the line and in the docs).
- **focus-events:** `tmux show-options -g focus-events` in the container: `on`; Claude Code's notice was no longer on the screen.
- **attach** with standard input from `/dev/null`: refused, exit 2, before podman. `stop --force`: exit 2.

## The real token, on the principal's host

2026-12-10, run by the principal on their own host (`ptycho`) from the branch at a5cdceb, with the three tokens made by `werkstatt disponent token claude|github|project`; the GitHub token through the link that fills in GitHub's form, with Issues and Pull requests read and write, Contents and Metadata read, All repositories [D 130: 347]. Outputs pasted into the chat.

- **No push.** Inside the container, `gh api -X POST repos/uellue-bot/werkstatt/git/refs -f ref=refs/heads/push-test -f sha=…` (the sha of `main`, 76fc533, read with the same token): `Resource not accessible by personal access token (HTTP 403)`. A first try failed before the test, with an HTTP 503 of GitHub's on the lookup of the sha. **Passed:** the token cannot create a branch, so it cannot push.
- **A comment.** `gh issue comment 95 -R uellue-bot/werkstatt --body "Test comment from the Disponent's token."` printed https://github.com/uellue-bot/werkstatt/issues/95#issuecomment-7591746746. **Passed.**
- Not tried: a label or a comment on a pull request.
