# An agent machine moves itself to the newer release: `werkstatt-upgrade`

## For people

Built on the branch `machine-update` for `uellue-bot/werkstatt#94`, after the principal's decisions of 2026-12-16 (items 226 to 228 of the chat, quoted in the issue's last comment). What changes:

- **`werkstatt-upgrade`**, a command in the agent machine, moves the machine to the tip of `stable` of the Werkstatt repository it was enrolled from, only as a fast-forward of the enrolled commit. It first shows what would change (the instruction lines, the managed settings, the commands, the installs and plugin pins, and what will be removed), then, on your yes, runs the enrolment's machine half at the new commit and removes what the old commit placed and the new one does not. It takes no remote, branch or commit of its own choosing: the remote and the branch come from the enrolment's record.
- **`werkstatt-upgrade --check`** says in one line whether a newer release exists. The session runs it and offers the update; it runs `werkstatt-upgrade --to ID` only after your "yes" in the chat (226: "yes sounds perfect, like kaizen:update").
- **The enrolment's record** names where Werkstatt came from (`werkstatt_remote=`, `werkstatt_ref=`), written by `werkstatt create` into the machine's parameter file. A machine enrolled before this change has no such lines: `werkstatt-upgrade` says so and names the command for the workstation.

What you must decide: the command's name; the two instruction lines (a proposal, `tasks.md` 2.6); the open questions in `design.md`.

What changes for you: in a machine, a session may offer an update; on the workstation, nothing, except that `devvm` still names the old commit for a machine moved this way (`design.md`, open question 1).

## For agents

Not reviewed by a person. `Refs uellue-bot/werkstatt#94`. A later piece, `werkstatt status` on the workstation (item 227), is left out; this change keeps what it needs readable in the machine (the record's commit and source).

### Why

A machine stays at the release it was enrolled with; `werkstatt-update` moves only the workstation's clones. v0.0.2's two new instruction lines would not reach a machine enrolled with v0.0.1 (the issue). The principal, 2026-12-16: "I'd run an update of a VM from within the VM, since there it knows the context and can merge/reconcile incoming stuff with whatever is present within the VM."

### What changes

- `enrolment/commands/werkstatt-upgrade` (new), placed by `place.d/10-machine` in `/usr/local/bin`.
- `enrolment/placed` (new): the files the enrolment places, the list the upgrade compares between the two commits.
- `place.d/10-machine`: the record's lines `werkstatt_remote` and `werkstatt_ref`, from the parameter file.
- `enrolment/enrol`: its last lines do not ask for a Claude token that is already stored.
- `enrolment/claudes-home/werkstatt-loaded --memory`: the auto memory alone, which the upgrade prints at its end.
- `bin/werkstatt`: `create` writes `werkstatt_remote` and `werkstatt_ref` into the machine's parameter file; `add` keeps them.
- `enrolment/instructions.d/10-werkstatt.md`: two lines (a proposal for the principal).
- README ("Updating the workstation", "In the machine"), `docs/machine.md`.

### Persona and need

The principal as manager of several machines (`design/stakeholders.md`), whose machines should get a release's instruction lines without rebuilding them. The request named a command inside the machine; the need is that a machine reaches the newest release with its context kept.

### Premises nobody confirmed

- That GitHub is reachable from the machine for `git fetch` of Werkstatt's public repository (it is for the enrolment's own fetches).
- That the session's passwordless sudo stays (checked on 2026-12-16; whether it should is round 33, not decided). Without it the command stops before it changes anything.

### Behaviour towards the user

New command in the machine; two new instruction lines; `werkstatt create` writes two more lines into the machine's parameter file.

### Examples

No example of `design/examples.md` covers updating a machine. The scenarios are marked "(assumed)" or cite the issue's own list (enrol at one commit, then at a later one).

### The guard and its harmless input

The command refuses any remote, branch or commit it is given beyond `--to` with the id it showed (`werkstatt-upgrade https://github.com/uellue-bot/werkstatt` ends with status 2 and changes nothing). Where the outcome is noted: the test `test_a_remote_as_argument_is_refused` in `tests/test_upgrade.py`, run by `check.sh`.
