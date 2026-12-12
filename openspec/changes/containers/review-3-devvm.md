# Review 3: devvm `containers`, commit 28c6e61 (the hallway test's findings)

By an agent that did not write the code, briefed with the commit, the hallway record, `brief-phase5.md`, devvm's CLAUDE.md, requirements F16 and the spec; 2026-12-12. Not reviewed by a person. Its findings as reported, shortened; answers go below each.

No HIGH finding. On the agent-machine mark every path traced stops or refuses: with libvirt silent at start-up, `vm_exists` returns 1, also when a project's `config.env` names another libvirt (verified by revert: `ssh -A` connects without that line, and two tests fail); the new variables are read-only before the project's file; a machine hidden by `DEVVM_CONTAINER_TOOLS` in the environment is not found, so every command stops on "No VM".

- **M1** (reasoned): libvirt installed, user not in the group `libvirt`: `LIBVIRT_OFF` without `LIBVIRT_SILENT`, so `create` of a container does not check libvirt's names and can take a VM's name (agent VMs included); later commands stop on "both". Fix: refuse there, or say in the spec that the case is accepted.
  - Answer: recorded in devvm's spec as accepted for now and put to the principal (Q9 on #108). A refusal would stop every container create on such a host, with no setting to leave libvirt out; the outcome is the safe stop of a later run.
- **M2** (verified): no test reaches `vm_mark`'s "Cannot ask libvirt" (libvirt answers at start-up, the list fails at the mark's read).
  - Answer: fixed, `test_libvirt_that_fails_after_start_up_stops_the_command` (devvm bc699a6).
- **L1** (verified): no test catches the removal of `trap 'exit 130' INT TERM HUP` before the first start; bash runs the EXIT trap on those signals anyway.
  - Answer: kept, as it costs nothing and makes the intent explicit; not tested further.
- **L2**: with both tools silent, only one was named and the advice named the other silent tool.
  - Answer: fixed: every silent tool is named, the advice keeps only the tools that answered; test `test_the_way_on_leaves_every_silent_tool_out`.
- **L3**: `setting_origin` named a project's `config.env` as the origin of `DEVVM_CONTAINER_TOOLS`, whose value is never used.
  - Answer: fixed: the origin is computed at start-up (`CONTAINER_TOOLS_ORIGIN`); test in `test_a_tool_left_out_is_not_asked`.
- **L4**: as root, the advice was to add root to the group `docker`.
  - Answer: fixed: root goes to the daemon's branch.
- **L5**: with a tool left out on purpose, a new machine of a hidden machine's name reuses the pool's host key.
  - Answer: not changed: leaving a tool out is the user's choice and documented as "neither checks their names"; next step if a case appears.
- **N1** duplicate help line of `status`: fixed. **N2** wording of Docker's daemon line: fixed. **N3** the advice names the environment when it sets the value: fixed. **N4** `require_vm`'s special case: left as is.

Tests that fail without their fix, verified by revert: the gate in `vm_exists`, the INT trap after the first start, `ENV_POOL_DIR`, the refusal for a silent tool and for a silent libvirt.
