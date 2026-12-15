# The Disponent: one session that keeps the board

The Disponent is one Claude Code session, in a container of its own on your workstation, that keeps the bot's board. It turns the agents' labels and assignees into card moves and flags what waits for you. You talk to it in its terminal or, while you are logged in there, by Remote Control. There is only ever one.

**What it may do:** read issues and pull requests through `werkstatt-read` (the same reading guard as in an agent machine denies the other ways), read the board, move cards and set their fields (such as Workstream; fields and options you make in the browser), set labels and assignees and write comments on issues and pull requests of the bot's repositories, and read public upstream repositories. Overviews of upstream repositories, CI state and quiet agent machines are not set up yet; you work them out with it in the session.

**What it may not do:** push, make branches or pull requests, or write anything to a repository that is not the bot's (no comment, no label, no merge upstream). Its GitHub tokens do not allow it; that is the barrier, not a rule it follows. Its instructions also ask your word before it publishes anything, closes an issue, or edits a text the bot did not write.

## What you need

- Podman, rootless, on the workstation (`sudo apt install podman` on Debian and Ubuntu, `sudo dnf install podman` on Rocky). The image is built from your Werkstatt checkout; it downloads Debian packages and Claude Code.
- `werkstatt init` done: the Disponent takes your GitHub account and the bot's from its settings.
- The board, made once as the bot (README, "The board").

## Its three tokens

Each command asks you to paste the token (it is not shown; an empty line stops without writing), checks it, and at `[write]` Enter or `y` keeps it in `~/.config/werkstatt/disponent/` on the workstation, readable by you only; where a token file is there already, only `y` replaces it. A new token reaches the Disponent at its next start. `werkstatt tokens` checks the two GitHub tokens with GitHub, says when one ends soon, has expired or was revoked, and offers to replace it.

- `werkstatt disponent token claude`: the Claude token it works with. Run `claude setup-token` on a machine with Claude Code, logged in to the Claude account the Disponent is to use, and copy what it prints (`sk-ant-oat01-…`). Do it outside any screen recording.
- `werkstatt disponent token github`: a fine-grained token of the bot. The command prints a link to GitHub's form that fills in the bot as resource owner and the repository permissions: Issues read and write, Pull requests read and write, Contents read, Metadata read. Nothing else: without Contents write it can neither push nor merge. Open it in the browser profile where you are logged in as the bot, choose **All repositories** (the link cannot fill that in) and an expiration.
- `werkstatt disponent token project`: a classic token of the bot with the scope `project` and nothing more, for the board. The command prints the link to GitHub's form with the scope filled in.

The GitHub tokens are checked with GitHub: one of another kind or of another account than the bot is refused, and the project token with any scope but `project`; the command then asks again. The Claude token is checked by its form only: which account it belongs to, and whether it still works, cannot be seen without using it (see below for an expired one).

## Start, talk, stop

```sh
werkstatt disponent start     # builds the image, starts the container
werkstatt disponent attach    # your terminal in its session; Ctrl-b d detaches, the session goes on
werkstatt disponent status    # whether it runs, its Claude login, its memory
werkstatt disponent stop      # stops the container; its memory and sessions stay
```

`start` refuses until all three tokens are kept and says which command makes the one missing. It builds the image every time, from what your checkout holds now. The first build downloads Debian packages and Claude Code and takes a few minutes; Podman reuses what has not changed, so a later start is quick. Each subcommand exits with 0 when done or when there was nothing to do, 1 when refused or failed, 2 on wrong usage, and 130 when interrupted. The tokens go in as the container's environment variables, never in an argument or on the screen; Podman keeps them in the container's configuration (`podman inspect`) until the container is removed when it stops.

At each start the Disponent takes up its last session again (`claude --continue`). `start` waits up to about 15 seconds for the session's screen to show its prompt or an error, then prints what `status` prints: its Claude credential, what its screen shows, its memory, and the other files of its home that a session loads (`~/.bashrc` and `~/.profile` show as present from the start: the image puts them there). If the container stops within those seconds (a session that cannot be resumed, for example), `start` prints the end of its start log instead.

An expired or revoked Claude token does not stop the container: the session starts at its prompt, and its first answer is an authentication error ("Please run /login"). From then on `status` prints "Session screen: an authentication error in its last turn". `/login` is not the fix, since it puts a full login in: make a new token with `werkstatt disponent token claude`, then `werkstatt disponent stop` and `start`. The resumed session still shows that old turn until it answers again; send it a message and check `status`. A dialog that waits for an answer is reported too; attach and answer it.

Its state is on GitHub, so a fresh start loses nothing that matters. After `attach`, tell it what to do; to have it look for changes on its own, ask it to start a loop (`/loop`). A loop ends with the session, so ask again after a restart.

When the session ends (`/exit`, or `/logout`), the container stops. Nothing restarts it on its own: run `werkstatt disponent start`. The hint Claude Code prints at its end (`claude --resume …`) does not apply here; `start` resumes the session.

## Remote Control

Remote Control needs a full login to your Claude account; the Claude token is not enough. Log in only while you use it:

- `werkstatt disponent attach`, then `/login` in the session: copy the link it shows into your browser, and paste the code back.
- `/remote-control`, then reach the session from the Claude app.
- When you no longer need it: attach again and `/logout`. That removes the login and ends the session; `werkstatt disponent start` brings it back, resumed, on its token.

While a login is in, a turned Disponent could reach whatever your Claude account reaches. `werkstatt disponent status` says "Full login: yes" while one is in, and reminds you to log out.

`attach` needs a terminal; from a script or a pipe it refuses.

## Changing what it does

Talk to it: it changes how it works through its memory, whose files `start` and `status` list by name and date. To read one, ask the session, or run `podman exec werkstatt-disponent cat /home/disponent/.claude/projects/-home-disponent/memory/MEMORY.md` (another file by its name). What should last, it files as an issue on the bot's Werkstatt repository; the change then goes into its instructions (`enrolment/disponent/instructions.md`) by a pull request, and the next `werkstatt disponent start` after `stop` builds the image with it.

The kaizen plugin is in its session, at the commit `enrolment/kaizen.pin` names: ask it for a debrief (`/kaizen:debrief`), and say "note for the debrief: …" to have your words kept. Since it cannot commit, its notes for the ledger go as comments on the bot's Werkstatt issue "Ledger notes from the Disponent" (#104), from where an agent with push rights carries them into Werkstatt's ledger, `design/kaizen.md`, when you ask it to: only comments of `uellue-bot` signed "Written by the Disponent", each marked in the ledger as from the Disponent and not confirmed, and shown to you before the commit. A debrief's private report stays on its volume, in `/home/disponent/.claude/debriefs/`.

The image has Debian's `gh` and the Claude Code of the stable channel at the time of its first build; neither is pinned. To update Claude Code in it, remove the image before the next start: `podman image rm werkstatt-disponent`.

## Limits

- A container shares the workstation's kernel. The barrier is the tokens' scope, not the container.
- Inside the container the session can read all three of its tokens: they stay in the environment the container started with, and the board's token is also a file in its home (mode 600). That file stays in the volume after `stop`, until the next start replaces it or the volume is removed. Keep their scope as above.
- A turned session can write its home: its memory, and files Claude Code loads at the next start (`CLAUDE.md`, `settings.json`, skills, agents, commands, MCP servers, `~/.bashrc`). `start` and `status` list them with their dates; look for ones you did not expect. Only `podman volume rm werkstatt-disponent-home` clears them all (with its memory and sessions).
- The container runs without capabilities and cannot gain privileges.
- Its instructions name the bot `uellue-bot` and the board `uellue-bot` number 1.

## Undo

`werkstatt disponent stop`; `podman volume rm werkstatt-disponent-home` deletes its memory, its sessions and the copy of the board's token in it; `podman image rm werkstatt-disponent`; `rm ~/.config/werkstatt/disponent/*-token`, then delete the GitHub tokens as the bot on GitHub.
