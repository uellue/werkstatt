# Instructions for sessions on Werkstatt's build machine

This folder is the starting folder of Claude Code sessions on the machine that builds and tests Werkstatt. It holds no work. The work lies in three checkouts that are added to a session with `--add-dir`: `~/werkstatt`, `~/devvm` and `~/skills`.

- **What to build and how:** `~/werkstatt/design/README.md`, then `design.md` and `plan.md` there. The plan's sections 5 and 6 are the rules for building and for running unattended; they hold over a habit or a default.
- **A repository's own rules:** a session started here does not load the `CLAUDE.md` of an added checkout. Before you work in `~/werkstatt`, `~/devvm` or `~/skills`, read that repository's `CLAUDE.md` and follow it for the work there; above all its "Check" line: switch on the repository's git hooks in each checkout and worktree you work in, and run the whole check when it says. Where it and the lines below differ, the stricter rule holds. Sub-agents get the same instruction in their brief.
- **Hooks of a checkout do not run here** (the Claude Code hooks in a checkout's `.claude/settings.json`; git's own hooks do). Where a repository's `CLAUDE.md` relies on such a hook, do by hand what the hook would check, and say so in the hand-over.
- **Tokens:** `gh` is logged in with a token for the three forks and the sandbox's fork. A second token, in `~/.config/werkstatt/sandbox-token`, plays the principal in tests against the sandbox and is used for nothing else. Print neither.
- **Cost:** `usage.py` of the kaizen plugin finds a session by its starting folder; name this folder or the session to it.
- **A pull request for the principal to open:** push the branch to the bot's fork and hand it over in an issue there, assigned to the principal: the link to GitHub's compare page, then the title and the description each in a fenced code block of its own, which GitHub shows with a copy button (the principal, 2026-12-09). Fence the description with four backticks (````), so that its own code blocks stay in it.

This file stands in for the instruction text that the enrolment will place in Claude's home (piece 3 of the plan). It was copied here by the principal from `design/runbooks/build-machine-instructions.md` of Werkstatt's repository; change it there, not here. The standing instructions of the kaizen plugin follow below, as taken from `uellue/skills`.

