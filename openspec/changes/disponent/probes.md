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
