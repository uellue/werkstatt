# Review of the change guard-naming

Not reviewed by a person. Review by an agent that did not write the change, on Fable, of commit `efca4c0` against `upstream/main`, briefed to find a command that reads tracker text and passes the narrowed guard. It tested `decide()` of both guards on strings and the shell's and Python's behaviour with harmless stand-ins; nothing ran against GitHub. Each finding below is answered with a test in `tests/test_reading_guard.py` (`NAMING_REFUSED`, the block "found by the review", or `NAMING_ALLOWED`).

## Holes the change opened (refused on `main`, passed by `efca4c0`)

| Finding | Answer |
|---|---|
| A1: a here-document on another file descriptor (`python3 -I - 3<<'B'`, `3>&0 <<'B' 0>&3`) was judged as the program's code while a pipe fed it | Code from standard input only without a pipe and without a redirection that names or duplicates a descriptor (design, decision 5) |
| A2: `<<EO\` + newline + `F` was taken as a quoted delimiter, so `$(…)` in the body went unseen | A backslash before a newline quotes nothing; a delimiter across lines is not followed |
| A3: a name of `INERT` replaced in a folder of `PATH` by the same command (`cp /usr/bin/curl ~/.local/bin/jq; jq …`) | After a command that may write a file, only builtins; the fetcher rule applies to the blanked text |
| A4: the Python judge passed `match … case object(system=run)`, `fractions.operator`, `enum.bltns`, a `string.Formatter` subclass | `match` and class definitions refused; exported modules and builtins read from the modules (`py_exports`); `Formatter` and its methods named |

## Closures that did not hold

| Finding | Answer |
|---|---|
| A script named by a pattern (`python3 /tmp/x.p?`) | A script word with a pattern counts as code of the command |
| `python3 -I 3<<'B'` taken for a script | A redirection word counts as code of the command |
| `g{h..h}`, `/usr/bin/g[[:lower:]]` | Sequences opened; POSIX classes read |
| `xargs` with a flag value or `sh -c 'gh "$@"'` | `xargs` with gh refused unless group and action are given and the group cannot read; `$` counts as a placeholder |

## False refusals and minor points

- `if __name__ == '__main__':` refused: `__name__` and `__file__` allowed.
- Matching a script's name counted a substring (`a.py` in `data.py`): now a whole name.
- `>& file` was not a write: it is.
- `<<-`: the judged code is the body without its leading tabs, as Python gets it.
- Kept as refusals, conservative: an unquoted here-document with any `$`; a command word with a path (`/bin/cat`); `for` loops; `git commit -F - <<'EOF'` (git can run hooks a command writes). Two `cat` commands that each write a file are refused too (decision 5).
- Not followed: bash's `/dev/tcp` redirections (plain HTTP only, no read of GitHub; passed on `main` too).
