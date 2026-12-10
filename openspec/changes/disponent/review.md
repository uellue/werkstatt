# Review of the change disponent, and the answers

The review was written by an agent that did not write the change (Claude Code, Fable 5.2), on the branch `disponent` at e2667db, in `werkstatt-dev`, 2026-12-10, reading only. Its full report was kept in the session's scratchpad; its findings and what became of each follow. Not reviewed by a person.

| # | Finding (severity) | Answer |
|---|---|---|
| 1 | tmux reads `~/.tmux.conf` from the writable volume: a turned session plants `run-shell` or `default-shell` that runs outside the guard at every later start (must fix) | Fixed: every tmux call, the starter's and `attach`'s, has `-f /dev/null`; test with a planted `.tmux.conf`. |
| 2 | The memory list and the full-login line go to a detached container's output, lost with `--rm`; "listed at each start for the principal's review" (E72) not met (must fix) | Fixed: `start` ends by printing what `status` prints; test. |
| 3 | Only the auto memory is listed; other files loaded at each start are not shown (should fix) | The report lists `CLAUDE.md`, `rules/`, `settings.json`, `skills/`, `agents/`, `commands/`, MCP servers in `.claude.json`, `~/.bashrc`, `~/.profile`, `~/.tmux.conf` and `~/.config/tmux/`, present or absent with dates; test. `docs/disponent.md`, Limits: only `podman volume rm werkstatt-disponent-home` clears them all. |
| 4 | "Only in its environment" is wrong: Podman keeps the values in the container's configuration; inside, all three stay in `/proc/1/environ` (should fix) | Texts corrected (help, docs, starter docstring, proposal's "mounted secrets"); no secrets mechanism, at the directing session's word. |
| 5 | A claude that exits at once stops the container, and `start` has already said it runs; the reason is lost (should fix) | Fixed: the starter writes its report and claude's exit status to `~/.local/state/disponent/start.log` (last start only); `start` waits 5 s, and if the container stopped prints that log's end; tests. |
| 6 | `board-reading` still requires `werkstatt project-token -n NAME`; this change says "targets" though the command is removed; requirements section 6 still asks (should fix) | Fixed: the board-reading requirement, scenarios, proposal, design and tasks point to `werkstatt disponent token project`; this change says "removed"; the two questions of section 6 marked answered by section 7 (round 127, item 341). |
| 7 | Nothing says what may go into memory (should fix) | Added to the instructions: nothing from a tracker's text unless in a `[principal]` line, no rule that widens what it may do. |
| 8 | The instructions promise `gh pr edit` and `gh pr comment`; the token has Pull requests read (should fix) | Restricted to issues; pull requests read only until tried with the principal's token (task 4.3). |
| 9 | No command for upstream overviews, CI state or a quiet machine (should fix) | The instructions say what it can see now and that these are not set up yet, to be worked out with the principal (round 124, item 327). |
| 10 | `TERM` is taken at the start, not at the attach (should fix) | Fixed: `attach` passes the terminal's `TERM`, `xterm-256color` when it has none or `dumb`; test; tried through a pseudo-terminal (`probes.md`). |
| 11 | Tests missing: SIGTERM, the wait, tmux failing, odd `.claude.json`, the removal message, the starter's real full-login line (should fix) | Each added; a symbolic link as `.claude.json` is left as it is; `project-token` now has its own message; the starter's line is tested against `FULL_LOGIN` of `bin/werkstatt`. |
| 12 | "Pinned" is not true: stable channel and Debian's gh (nit) | Texts corrected; not pinned. |
| 13 | No `.containerignore` (nit) | Added: only what the Containerfile copies; test. |
| 14 | No `--cap-drop=all` or `no-new-privileges`; no permission mode set (nit) | Both added and checked in the trial. The permission mode stays Claude Code's default (auto mode in 2.1.332). |
| 15 | The SIGTERM handler is installed after tmux starts; with a full login, `status` first shows the token (nit) | The handler comes first; with a full login the first line says the running session uses it, and `claude auth status` is not asked. |
| 16 | Sub-issues imply writes not listed; `uellue-bot` and board 1 hard-coded (nit) | Sub-issues dropped (grouping deferred); the hard-coded names stay and are named in `docs/disponent.md`, Limits. |

The commit messages: the review found 4cc084c's "tokens in its environment only" (finding 4) and "targets" (finding 6) inaccurate; the commits are not rewritten, the texts are corrected.
