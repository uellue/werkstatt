# Mission B, phase 4: onto Mission A's base, and every family in a container

Read first: `brief-common.md`, your `notes.md`, `design.md`, `tasks.md`. The main session measures the spend; do not stop on your own estimate.

1. **Rebase** devvm's `containers` onto the current `distros` of uellue-bot/devvm (Mission A; its phase 3 is still adding commits there, so fetch first and rebase onto what is pushed). Resolve conflicts keeping both missions' behaviour; the short-name table `images` is A's file, you add the container keys on its lines (as A's design decisions 2 to 4 say). Run `werkstatt-incoming` on `origin/distros` before the rebase (the machine's rule for another machine's branch: this is the same machine's work, but the rule asks for it; report its output). Force-push your own branch afterwards (allowed for this machine's branches).
2. **Every short name as a container** (task 1.4): the container image for debian:13, ubuntu:22.04, 24.04, 26.04, rocky:9 and rocky:10, built from one Containerfile or one per family (your decision), with tini (EPEL on Rocky: look it up), openssh-server, sudo, cloud-init, iproute2, curl, xz-utils; each brought up by `devvm create --backend podman --image NAME` and by Docker, with ssh and provisioning checked. Record in `notes.md`.
3. Werkstatt's `containers` branch: rebase onto `distros` of uellue-bot/werkstatt only if the two conflict in ways the principal would otherwise meet at merge time; otherwise leave it and note it.
4. Whole checks before the hand-over: devvm `DEVVM_E2E_REQUIRED=1 tests/run.sh all`, Werkstatt `./check.sh`; last lines in the report.

A second independent review of your fix commits (9588e10, 2334129) runs in parallel, read-only; its findings come to you afterwards.

Edit with the Edit or Write tool only. Never `--no-verify`.
