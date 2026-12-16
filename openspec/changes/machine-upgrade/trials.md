# The trial of werkstatt-upgrade in an agent machine (task 2.8)

Run on 2026-12-16 on the build machine with `tests/vm/machine-upgrade-trial.sh` and `tests/vm/machine-upgrade-in-machine.sh`: a nested agent machine `mu-trial` made with devvm, destroyed afterwards. The branch `machine-update` at `4e778fc`. Two runs: the first at `ab5bfb1` (the lock, before the fix below) found one fault of the command and three of the trial's own checks; the second, after the fixes, passed all 33 checks.

## After the reviews of `c16db94`: the run at `98a4a12`

Two more runs, at `98a4a12` (the reviews' findings), with 7 checks added. The trial now:
- asserts that nothing is placed that the new commit's `enrolment/placed` does not list;
- asserts that what is shown holds the instruction text built from each tree, with the kaizen part at each pin, and names every other changed file;
- sends SIGTERM to the command alone, not to its process group, and asserts status 143, that no step of the enrolment runs on, and that `--check` reports the pending move in one line.

The first of the two runs failed only the three sideways checks: they still expected the old wording, "is not a fast-forward". The command's status and message were right. After the trial script was corrected, the second run passed all 40 checks:

```
OLD 39c416aacf0d0728d66a114520da9f2437460140
NEW e714a4f54386b0f51dd9810673e3dd142fd5f6b5
    | The instruction text (/etc/claude-code/CLAUDE.md) as built from each tree, with each repository's rules as upstream's default branch holds them now:
    |   … (the two lines on werkstatt-upgrade added) …
    |   -## The kaizen plugin's standing instructions (https://github.com/uellue/skills at 3c84b48…, plugins/kaizen/references/standing-instructions.md)
    |   +## The kaizen plugin's standing instructions (https://github.com/uellue/skills at dd4156a…, plugins/kaizen/references/standing-instructions.md)
    | Every file under enrolment/ that changes (A added, M changed, D deleted):
    |   M	enrolment/claudes-home/managed-settings.json
    |   D	enrolment/commands/werkstatt-trial-gone
    |   M	enrolment/instructions.d/10-werkstatt.md
    |   M	enrolment/kaizen.pin
    |   M	enrolment/place.d/10-machine
    |   M	enrolment/placed
The first run interrupted (SIGTERM to the command alone) after the record named NEW: status 143.
    | werkstatt-upgrade: signal 15; passed to the running step, waiting for it to end.
    | werkstatt-upgrade was ended by signal 15.
PASSED: the interrupted run ends with 128 + 15
PASSED: no step of the enrolment runs on after it
    | Werkstatt in mu-trial: a move from 39c416a… to e714a4f… was not finished (/var/lib/devvm/enrolment/upgrade-pending); werkstatt-upgrade --to e714a4f… takes it up again.
PASSED: --check while the move is pending says it in one line
PASSED: nothing is placed that NEW's enrolment/placed does not list
    | … stable moved sideways: "The tip of stable …, 99d1294…, does not contain mu-trial's commit e714a4f…: stable was moved back or rewritten, or the machine was enrolled from a commit that it never held. Nothing was changed; tell the principal."
In the machine: 0 check(s) failed.
The trial PASSED.
```

## How it was set up

- **The upstream** is a bare repository in the run's scratch folder, with three commits on the branch's tip:
  - OLD "trial: the old state": the two instruction lines on `werkstatt-upgrade` left out, `ListAgents` left out of the managed settings' deny list, the kaizen pin one commit earlier (`3c84b48`), and a command `werkstatt-trial-gone` that only OLD places (in `10-machine` and `enrolment/placed`).
  - NEW, the revert of OLD: its tree is the tip's.
  - SIDEWAYS: the tip's tree on the tip, not containing OLD.
  - `stable` starts at OLD.
- **The machine** is made with `devvm create --agent --from https://github.com/werkstatt-sandbox/sandbox` and enrolled with `devvm setup-dev` at OLD from that bare repository. Its parameter file is the one `werkstatt create` writes (`werkstatt_remote=https://github.com/werkstatt-trial/werkstatt`, `werkstatt_ref=stable`).
- **Tokens:** a made-up Claude token, as in `enrolment-whole.sh`. No GitHub token: nothing in the trial pushes.
- **The one stand-in:** the record must name a GitHub remote, so the run in the machine loads the placed `/usr/local/bin/werkstatt-upgrade` with its fetch pointed at a copy of the bare repository in the machine. That is the seam `tests/test_upgrade.py` uses. `sudo`, the enrolment, the placing steps, the installs and the removal are the real ones.
- **A session's files** are planted before the move: the auto memory, a file in `~/.local/state/werkstatt`, a scratchpad file, and a worktree of the checkout with a file in it that is not committed.

## Found and fixed

- **A run ended by SIGTERM left its scratch repository** `/tmp/werkstatt-upgrade-*`. SIGTERM and SIGHUP now end the run through its `finally`. A test interrupts a run with each signal (`test_a_run_ended_by_a_signal_leaves_no_scratch_repository_and_is_resumed`), and the second trial run checks that nothing is left.
- **Three faults of the trial's own checks** in the first run: `grep -c` under `pipefail`; the message expected for `--to URL`; and the exit status of `werkstatt-loaded` without an id, which is 2 by its documentation. The command's behaviour was right in all three.

## Not covered

- A real session, and with it `werkstatt-loaded SESSION-ID`: the trial has no Claude token. `werkstatt-loaded` and `--memory` ran.
- The typed yes on a terminal.
- The removal of a plugin that the new commit no longer lists: only kaizen's marketplace is reachable. The unit tests cover it.

## Transcript of the second run, trimmed

```
OLD cfcf619bdd5d6374615e0af4403198339965080f
NEW aa3db118da5a6b28b4f32f1dad4c3f0b7a4eb396
SIDEWAYS 5dbbbb92f5714388b5f8ea77465bf4c0f0a4360c
=== 0. enrolled at OLD; a session's files planted
PASSED: the record names OLD / the record names the remote / OLD placed werkstatt-trial-gone /
        OLD's instruction text has no werkstatt-upgrade line
=== 1. --check at the release
PASSED: --check with stable at OLD (status 0)
=== 2. stable moved to NEW
    | Werkstatt in mu-trial: a newer release exists, aa3db118… (this machine: cfcf619…); werkstatt-upgrade shows what it would change.
$ werkstatt-upgrade            (no terminal)
    | mu-trial is at Werkstatt cfcf619…. The tip of stable of https://github.com/werkstatt-trial/werkstatt is aa3db118…, 1 commit later:
    |   aa3db11 Revert "trial: the old state"
    | Werkstatt's instruction lines:   (the diff: the two lines on werkstatt-upgrade added)
    | The managed settings:            (the diff: "ListAgents" added to deny)
    | The installs and plugin pins:    (the diff: kaizen.pin 3c84b48… -> dd4156a…)
    | The commands and placing steps that change:
    |   M enrolment/claudes-home/managed-settings.json
    |   D enrolment/commands/werkstatt-trial-gone
    |   M enrolment/place.d/10-machine
    | Removed, because the new commit no longer places them:
    |   /usr/local/bin/werkstatt-trial-gone
    | Nothing was changed. To move this machine, after the principal's yes:
    | werkstatt-upgrade --to aa3db118da5a6b28b4f32f1dad4c3f0b7a4eb396
=== 3. refusals
$ werkstatt-upgrade https://github.com/uellue/werkstatt                   -> 2
    | werkstatt-upgrade takes no remote, branch or commit of its own: the remote and the branch are the enrolment record's. …
$ werkstatt-upgrade --to https://github.com/uellue/werkstatt              -> 2
    | --to takes the full id (40 hexadecimal digits) that werkstatt-upgrade showed.
$ werkstatt-upgrade --to OLD                                              -> 1
    | cfcf619… is not the tip of stable of https://github.com/werkstatt-trial/werkstatt; it is aa3db118… now. Nothing was changed. …
=== 4. a second run while the first moves; the first interrupted
$ werkstatt-upgrade --to NEW   (while the first is in the enrolment)      -> 1
    | Another werkstatt-upgrade is running in this machine (it holds the lock on /var/lib/devvm/enrolment). Nothing was changed. Wait for it to end, then run werkstatt-upgrade again.
The first run interrupted (SIGTERM to its process group) after the record named NEW.
    | Installing the plugin kaizen@uellue ...
    | werkstatt-upgrade was ended by signal 15.
/var/lib/devvm/enrolment/upgrade-pending: cfcf619… aa3db118…
PASSED: the interrupted run left no scratch repository
=== 5. run again: resumes
$ werkstatt-upgrade --to NEW                                              -> 0
    | A move from cfcf619… to aa3db118… was not finished (/var/lib/devvm/enrolment/upgrade-pending); it is taken up again.
    | … (what would change, as above; the enrolment's steps) …
    | Removed /usr/local/bin/werkstatt-trial-gone: the new commit does not place it.
    | mu-trial moved from Werkstatt cfcf619… to aa3db118….
    | On the workstation, devvm still names cfcf619… for mu-trial: … give setup-dev --enrol-commit aa3db118….
    | Restart running sessions to load the new instruction text and settings.
=== 6. what is placed now
PASSED: the record names NEW
PASSED: the instruction text holds NEW's lines on werkstatt-upgrade; it names NEW
PASSED: the managed settings are NEW's (ListAgents denied); they equal NEW's file
PASSED: werkstatt-trial-gone, placed only by OLD, is gone
{'mattpocock-skills@mattpocock': '1f8d61cb…', 'kaizen@uellue': 'dd4156a5b4b6dbb3e73e9f5c1b6a67f7cc509f18'}
PASSED: the kaizen plugin is at NEW's pin
PASSED: every file of NEW's enrolment/placed exists; its commands equal NEW's
Placed files not in NEW's list: none
PASSED: no move is pending
PASSED: memory, state, scratch and the worktree's file are untouched; the worktree is still listed
PASSED: --check at NEW (status 0): "at the release"
$ werkstatt-loaded                                                        -> 2
    |   none (nothing in ~/.local/state/werkstatt/instructions-loaded)
$ werkstatt-loaded --memory                                               -> 0
    |   MEMORY.md  24 bytes  … 1 line;  | - a memory of the trial
=== 7. stable moved sideways
$ werkstatt-upgrade --check                                               -> 0
    | Werkstatt in mu-trial: The tip of stable …, 5dbbbb9…, is not a fast-forward of mu-trial's commit aa3db118…: stable moved backwards or sideways. Nothing was changed; tell the principal.
$ werkstatt-upgrade ; werkstatt-upgrade --to SIDEWAYS                    -> 1, 1 (the same line)
PASSED: the record still names NEW
In the machine: 0 check(s) failed.
The trial PASSED.
```
