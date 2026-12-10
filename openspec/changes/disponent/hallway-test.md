# Hallway test of the Disponent, 2026-12-10

Brief: `hallway-brief.md`. Usage: 7.7 minutes, about 104k tokens, Sonnet 5.5 (from the harness's notice; `usage.py` found no transcript under the repository's folder). Expectations written at 14:00:32 UTC, before the first start. Written by the session that directed the change; not reviewed by a person.

## For people

A fresh agent played the principal setting the Disponent up for the first time, with only the README section, `docs/disponent.md`, the instruction text, requirements section 7 and E70 to E72, on real rootless Podman with this machine's tokens. The core flow held: start, status, stop, resume (a marker word survived the restart), attach and detach through a pseudo-terminal, the warning for a login left in, the refusals of every `token` kind, Ctrl-C at a token prompt, no secret printed by the tool, no capabilities in the container. It found three bugs and a dozen smaller points, all fixed in a909bc0 with tests; the most important: an expired or wrong Claude token went unnoticed by `start` and `status`, and the docs promised the container would stop. E70 and E71 were out of scope (they write to the real board).

## Findings and what became of them

| # | Finding | Fixed | What would have caught it |
|---|---|---|---|
| 1 | A wrong Claude token: `start` exits 0, `status` says the token works; the session shows "API Error: 401 … Please run /login"; docs said the container stops | `status` and `start` read the session's screen for fixed signs (authentication error, a waiting dialog, the prompt) and print a fixed line, never the screen's text; only the last turn counts; docs corrected. Limit: the error shows only after the session's first answer, so `start` alone cannot see it | A trial with a wrong token in the build's own checks; the docs' example was never tried |
| 2 | `attach` without a terminal prints escape codes and leaves a stale tmux client | Refused with exit 2 before podman runs; test | A test of `attach` with stdin not a terminal |
| 3 | `start --help`, `token --help` give an error | `-h`/`--help` anywhere after `disponent` prints the help; test | The CLI checklist, applied by the builder |
| 4 | `status` cannot see a session waiting on a dialog (a broken `settings.json`) | The same screen check as 1; the dialog wording is best known, not seen in the container | A probe with a broken settings file |
| 5 | tmux "focus-events off" notice in the session | tmux started with focus-events on | Reading the session's first screen |
| 6 | Wording: "runs already", the /logout advice twice, "Auth token: CLAUDE_CODE_OAUTH_TOKEN", "(answer 401)"; extra arguments to `stop`/`status` silently ignored | Reworded; extra arguments refused with exit 2; tests | The wording review on the help and the report |
| 7 | Docs: the board token stays as a file in the volume after stop; `.bashrc`/`.profile` always present; the empty line at a token prompt; the session's own `claude --resume` hint after `/exit`; the first build's downloads; exit statuses | All in `docs/disponent.md` and the help | A reread of the docs as the principal before the trial |
| 8 | The help said tokens of another account are refused, which the Claude token's check cannot do offline | The help says what each check covers | Same as 7 |

Decided without a change, the session's call: the memory is listed by name and date only, with one line in the docs on how to read a file (`podman exec … cat`); no online check of the Claude token at `token`.

## Answers given

None during the run: the tester sent no questions; its three open points are answered above (1, 3, and the memory listing).

## For the principal

- **Expired Claude token:** after a restart, `status` can say so only once the session has answered once. Lean: accept, and send a short "ready?" through `attach` after starting when in doubt.
- **The tester's own slip:** it printed `ghp_` and 2 more characters of the project token, a subset of the 7 the directing session had printed earlier.
- **Residue:** the volume `werkstatt-disponent-home` holds the test's session and a recreated `.claude.json`; `podman volume rm werkstatt-disponent-home` gives a clean first start.

## To repeat

The brief is `hallway-brief.md` with `$S` replaced by a scratch folder holding `config/werkstatt/site.env` and the three token files (mode 600); remove the volume first for a first start.
