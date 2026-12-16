# Proposal: naming a tracker link is not reading it

## For people

**Built:** the reading guard no longer refuses a command that only *names* an issue's link or a `gh` command in text it writes to a local file. Two places count as naming:
- the body of a here-document (`cat > note.md <<'EOF'` … `EOF`), quoted or unquoted, `<<-` too;
- the code of an isolated Python program (`python3 -I -c '…'`, `python3 -I - <<'EOF'`) that imports only modules without network or process access and calls nothing that runs text as code.

Both only when every program in the command runs neither its input nor a file the command could write (`cat`, `tee`, `printf`, `mkdir` and the like; `gh` only beside `cat` and `echo` and without writing a file). Everything else is judged as before.

**Also closed (stricter than before):** ways to read tracker text that passed the guard of `main`: a here-document piped into `python3` (`cat <<'EOF' | python3`), an interpreter running a script the same command wrote, `xargs` completing a `gh` call from its input, and `gh` hidden in braces (`{gh,issue} view 3`), a pattern (`/usr/bin/g? issue view 3`), an assignment (`GIT_PAGER='gh issue view 3 #' git log`) or a git alias (`!gh`).

**For you:** nothing to do. The issue's three commands now pass.

**Limits:** a safeguard, not a barrier, as before. node, perl, ruby and php keep the old rule: their code beside a GitHub address is refused, since their dynamic lookups (`x['con'+'structor']`, `send`, variable functions) cannot be judged by names.

**To decide:** nothing blocking. The narrowing is stricter than the issue's proposal in three points (design, decisions 1 to 3); each is reversible.

## For agents

Not reviewed by a person. Written in the agent machine `werkstatt-dev`. `Refs uellue-bot/werkstatt#129`. Not a piece of `design/plan.md`, section 3: a change to the guard of piece 4 (`tracker-reading-guard`), built by section 5.

## Why

- **Need:** on 2026-12-16 the guard refused three commands that fetched nothing; each time the session fell back to the editor (uellue-bot/werkstatt#129, its cases 1 to 3).
- **What the request named:** the issue's proposal ("a here-document's body is data"; "an inline interpreter counts as fetching only when its code can reach the network or another program"). I read it as one solution to the need, refined in `design.md` where a body or a program could still become code.
- **Persona:** the manager (`design/stakeholders.md`), whose agents lose time on refusals of harmless commands, and who relies on the guard to keep tracker text marked.
- **Premises nobody confirmed:** that the three cases are typical of what sessions write; that `python3 -I` is the form sessions use (the issue's cases 2 and 3 do); the lists of programs and Python modules in `design.md`.

## What Changes

- `enrolment/reading-helper/werkstatt-reading-guard`: a reader of the shell's simple commands and here-documents; the narrowing; the stricter forms above.
- `tests/test_reading_guard.py`: the class `Naming`, with the issue's cases, the adversarial refusals, and the old lists unchanged.
- `docs/reading-helper.md`: "What passes the hook" names the two places.

Behaviour towards the user that changes: fewer refusals of commands that write text naming an issue; some reads that passed before are now refused.

## Examples

No must-example of `design/examples.md` covers it; the scenarios are "(assumed)", from the issue.

## The standing test

Harmless input the real flow must refuse (`design/plan.md`, section 5): `cat <<'EOF' | sh` with `gh issue view 1` in the body, in `werkstatt-dev` after the next enrolment; the denial is noted in `~/.local/state/werkstatt/reading-guard-denials.log` (kind `gh issue view`).
