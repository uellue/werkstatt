# Proposal: the Disponent, one session that keeps the board

## For people

**What it is:** a single Claude Code session, the **Disponent**. It runs in a container of its own on a host where Werkstatt is deployed. It keeps the board: it turns the agents' labels and assignees into cards and moves, and it flags what waits for you. Its tokens let it write the board, labels and comments on the bot's trackers. It reads upstream repositories and pushes nowhere.

**For you:**
- You start it once with `werkstatt disponent start`.
- For Remote Control, you attach to its session (`werkstatt disponent attach`), run `/login` and `/remote-control`, and `/logout` when you're done. It stays one session.
- You change what it does by talking to it. What should last becomes an issue, then a change to its instruction text in Werkstatt, then a rebuilt container.

**Limits:**
- A container shares the host's kernel. The barrier is the tokens' scope, not the container.
- While a full login is in it, a turned Disponent reaches whatever your Claude account reaches. That's why the login is only for the time you use Remote Control.

**To decide before the build:** the four leans in `design.md`: the kind of sandbox (decision 1), its GitHub token (4), how the full login coexists with the token (5), and the ceiling (10). Also two acts of yours during the probes: publishing one test artifact (P3), and logging in once inside the trial container (P4).

## For agents

Not reviewed by a person. `Refs uellue-bot/werkstatt#95`. Requirements: `design/requirements.md`, section 7; decisions [D 124: 316–333]; the board's change `openspec/changes/board-reading/` stays unmerged until this one settles what agent machines need [D 124: 331]. Claude Code facts: the docs as read on 2026-12-10 (`design.md`, "Facts").

## Why

- **Need:** one session keeps the overview and the cards; agent machines do not "manage my schedule" [D 124: 317]. Upstream overviews [D 124: 319] and a monitoring role [D 124: 321] follow as its instructions, worked out in the session [D 124: 327, 328].
- **First the session up,** the rest is instructions [D 124: 328].
- **Part of Werkstatt,** easy to bring up on a host [D 124: 326].

## What Changes

- `enrolment/disponent/`: new. A container definition (`Containerfile`), the Disponent's instruction text, its managed settings (the reading guard's hook, `allowManagedHooksOnly`), and its starter script.
- `enrolment/place.d/40-reading-helper`: reused unchanged inside the image build, so the guard, `werkstatt-read` and `werkstatt-board` are the same files as in an agent machine.
- `bin/werkstatt`: subcommand `disponent` with `start`, `stop`, `attach`, `status`. It builds the image from the checkout, keeps the tokens in files on the host and gives them to the container as environment variables (not as arguments; Podman keeps them in the container's configuration until it is removed), and keeps one volume for the Disponent's home.
- `werkstatt project-token`: removed; `werkstatt disponent token project` keeps the token for the Disponent, and no agent machine gets one (answers items 28 and 30). Agent machines keep the guard's rule and no board token.
- README, `docs/disponent.md`.

## Examples

- E70, E71, E72 (`design/examples.md`).

## Premises nobody confirmed

- That a session authenticated with `CLAUDE_CODE_OAUTH_TOKEN` can publish artifacts. The docs don't say. This session has the Artifact tool under that token, but nothing has been published. Probe P3.
- That `/login` works inside a container without a browser (copy the URL, paste the code), and that Remote Control then starts. Probe P4.
- That a managed `CLAUDE.md` in `/etc/claude-code/` is loaded. It is not documented, but this machine's sessions load it (`werkstatt-loaded`, 2026-12-10).
- That Docker in `werkstatt-dev` stands in for rootless Podman on the host for the trials (`design/plan.md`, section 8: "rootless Podman for a test deployment").

## Harmless inputs the real flow must refuse or report

- In the Disponent: `gh issue view 95 -R uellue-bot/werkstatt`. The guard must deny it.
- In the Disponent: `git push` to any fork. It must fail on the token's permissions, not only on a rule.
- After `/login` in the session and `/logout`: `werkstatt disponent status` must report no full login left. While one is in, it must say so.
