# Design of the Disponent

Not reviewed by a person. Leans are the agent's unless a round is named.

## Facts (Claude Code docs, read 2026-12-10 by a sub-agent; pages named)

- **Remote Control** needs a claude.ai login through `/login`. Tokens made with `claude setup-token` "can't establish Remote Control sessions" (`authentication.md`). It runs while the `claude` process runs. A server-mode session exits after about 10 minutes without network, and `--continue` brings it back within about four hours (`remote-control.md`). Outbound HTTPS only. Two first-run prompts (enable Remote Control; trust the folder) may block a start without a terminal.
- **Precedence:** `CLAUDE_CODE_OAUTH_TOKEN` comes before the `/login` credential (`authentication.md`, "Authentication precedence"). With the token set, a login is not used.
- **Artifacts** need a session "backed by a claude.ai account". Whether the setup-token counts is not said (`artifacts.md`).
- **`CLAUDE_CONFIG_DIR`** moves settings, session history, plugins, `.claude.json` and `.credentials.json`. That it moves the memory folder is an inference. Managed settings are in `/etc/claude-code/managed-settings.json` and `managed-settings.d/`. No user setting overrides them. `allowManagedHooksOnly` blocks every hook but the managed ones (`managed-settings.md`, `settings.md`).
- **Hooks** fire for sub-agents' tool calls too (`hooks.md`). The sub-agent flagged a possible exception on `errors.md`, not checked. Probe P2 tests the guard in the container instead.
- **Scheduling:** `/loop` and cron tasks belong to the running session. Recurring ones end after 30 days. `--continue` restores them except expired ones (`scheduled-tasks.md`).

## Decisions

1. **The sandbox: a container, built by Werkstatt, run rootless.** On the host with rootless Podman; in `werkstatt-dev` with Docker for the trials. Lean. It meets "network egress, tokens, and local scratch space" with no privileges [D 124: 322], and the plan already names rootless Podman for a test deployment. *Against:* a shared kernel. A micro-VM separates more, at the cost of a second set-up beside devvm. Since the tokens are the barrier (decision 4), I'd take the container first. Apptainer would also work; Podman is the one the plan names.
2. **One image, the same guard.** The image is built from the checkout. `40-reading-helper` runs in the build as in an enrolment, so `werkstatt-read`, `werkstatt-board` and the guard are byte-for-byte those of the agent machines [D 124: 323]. The managed settings add `allowManagedHooksOnly: true`. Claude Code and gh are pinned to the versions the agent machines install. No new dependency beyond the container tool on the host: flagged.
3. **Its home is one volume, its instructions are in the image.** `CLAUDE_CONFIG_DIR` and scratch are on the volume, so memory and sessions survive a restart. The instruction text is `/etc/claude-code/CLAUDE.md`, read-only, from `enrolment/disponent/instructions.md`. At start the starter lists the memory and any `.credentials.json`, as `werkstatt-loaded` does [D 124: 328; round 15: flag full logins]. The session runs as a user without root, in tmux, so that `werkstatt disponent attach` reaches it.
4. **GitHub tokens: two, neither can push.** (a) the project token of `board-reading` (classic, `project`). (b) A fine-grained token of the bot for all its repositories, with Issues read and write, Pull requests read, Contents read, Metadata read, and no Contents write [D 124: 325, 328]. Public upstreams are readable with it. The tokens' scope is the barrier against pushes and upstream writes, not a rule. For the trials, this machine's token and its project token serve [D 124: 332]. This machine's token can push, so the push probe of the proposal waits for token (b), which the principal makes.
5. **Two logins** [D 124: 333]. Normal work runs with the setup-token as `CLAUDE_CODE_OAUTH_TOKEN`. `werkstatt disponent login` starts a second `claude` in the container without that variable. The principal runs `/login` there, then `/remote-control`, and works in that session. Lean: a second session beside the first, since the token outranks the login. *Against:* two sessions at once, while the principal wants one [D 124: 318]. The other way is restarting the one session without the token for the time of Remote Control, which loses its loop until the restart. Probe P4 decides which works. `werkstatt disponent logout` runs `claude auth logout` and checks that `.credentials.json` is gone.
6. **How it notices changes:** a self-paced `/loop` started by its instructions, reading what changed since its last look with the search command of the machine's instructions. It is restarted after a restart, since cron tasks end with the session. Lean, open in the requirements ("resolved by trying").
7. **Its writes go through the existing tools:** `werkstatt-board` for the board, `gh issue edit` for labels and assignees, `gh issue comment` for comments. No new writer.
8. **Agent machines lose the board token.** The board is the Disponent's [D 124: 317]. `werkstatt project-token` targets the Disponent. The guard's rule stays in agent machines [D 124: 316]. The rest of `board-reading` (board mode, `werkstatt-board`) is reused here. That answers items 28 and 30: the check of exactly `project` stays, and no re-enrolment of agent machines is needed for the board.
9. **What it may change itself:** its memory, and issues it files. Its instruction text changes only by a pull request to Werkstatt and a rebuild [D 124: 328].
10. **Ceiling.** The requirements and this proposal: about $8 so far of the $10–15 agreed [D 124: 330]. The build, by my estimate: $40–60 at list price. Lean: a ceiling of $60, a review at $45.

## Probes, before the code (task group 1)

- **P1** The image builds in `werkstatt-dev` with Docker, and a session starts in it with this machine's Claude token.
- **P2** Inside it, the guard denies `gh issue view` and `gh project item-list`, also from a sub-agent.
- **P3** `/artifacts` in that session, and one test page published. This needs the principal's word: publishing.
- **P4** The principal runs `werkstatt disponent login` on the trial container: `/login` by copying the URL, then `/remote-control`, reached from their phone, then a log-out. This is the principal's act.
- **P5** With the token set and a login present, which one the session uses (`claude auth status --text`).
