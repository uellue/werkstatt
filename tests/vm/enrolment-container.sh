#!/bin/bash
# The enrolment in an agent machine that is a container (change containers, task 4.3, E96), on a
# host with rootless Podman or Docker and a devvm that has container backends (DEVVM names it):
#   1. devvm -n NAME create --agent --from the sandbox's upstream --backend BACKEND
#   2. devvm setup-dev with --enrol-* options, as werkstatt create's step [enrol] runs it, and a
#      made-up Claude token: the whole enrolment at COMMIT
#   3. what was placed: the record, the signing key, the instruction text, the commands
#   4. werkstatt-claude --version from a shell that is not a login shell
#   5. werkstatt-done: without a GitHub token in the machine (this run has none to give) the two
#      pushes cannot pass; every other line must
# Afterwards the machine is destroyed and the folder removed.
#
# Usage: tests/vm/enrolment-container.sh podman|docker COMMIT NAME [IMAGE]
#   COMMIT  the full id of a Werkstatt commit on https://github.com/uellue-bot/werkstatt
#   NAME    the machine's name; a machine of that name must not exist
#   IMAGE   devvm's --image, e.g. rocky:9; without it devvm's DEVVM_IMAGE
# devvm's own settings (~/.config/devvm/site.env) are used and not changed; HOME stays the user's,
# since rootless Podman keeps its storage there.
# Exit status 0 when steps 1 to 4 passed and werkstatt-done failed on nothing but the pushes.
set -euo pipefail

backend=${1:?usage: enrolment-container.sh podman|docker COMMIT NAME}
commit=${2:?usage: enrolment-container.sh podman|docker COMMIT NAME}
vm=${3:?usage: enrolment-container.sh podman|docker COMMIT NAME}
image=()
[ -z "${4:-}" ] || image=(--image "$4")
devvm=${DEVVM:-/home/dev/devvm/devvm}
upstream=https://github.com/werkstatt-sandbox/sandbox
case $backend in podman|docker) ;; *) echo "BACKEND is podman or docker" >&2; exit 2 ;; esac
[[ $commit =~ ^[0-9a-f]{40}$ ]] || { echo "COMMIT must be a full id of 40 hexadecimal digits" >&2; exit 2; }

TMP=$(mktemp -d "${TMPDIR:-/tmp}/enrolment-container.XXXXXX")
made_vm=''
log=${TMPDIR:-/tmp}/enrolment-container-$backend-$(date -u +%Y%m%dT%H%M%SZ).log   # kept after the run
# shellcheck disable=SC2317  # run by the trap
cleanup() {
    set +e
    [ -z "$made_vm" ] || "$devvm" -n "$vm" destroy -y > /dev/null
    rm -rf -- "${TMP:?}"
}
trap cleanup EXIT
exec > >(tee "$log") 2>&1
echo "The enrolment in a $backend agent machine, Werkstatt at $commit, devvm at $(git -C "$(dirname "$devvm")" rev-parse HEAD), $(date -u)"

printf '%s\n' 'bot_name=uellue-bot' 'bot_email=uellue-bot@users.noreply.github.com' 'bot_login=uellue-bot' \
    > "$TMP/params"
(umask 077 && echo sk-ant-oat01-made-up-for-the-container-trial > "$TMP/claude-token")

step() { echo; echo "=== $*"; }
check() {  # check DESCRIPTION -- COMMAND...: runs it; the run stops at the first that fails
    local what=$1 rc=0
    shift 2
    "$@" || rc=$?
    if [ "$rc" = 0 ]; then echo "PASSED: $what"; return 0; fi
    echo "FAILED: $what (status $rc). The trial FAILED at this step. Log: $log"
    exit 1
}

if "$devvm" -n "$vm" status > /dev/null 2>&1; then
    echo "A machine $vm exists; this run makes and destroys its own. Choose another NAME."
    exit 1
fi

step "1. create the agent machine"
# --trust-unread-definition: no terminal to answer the question about the sandbox's .devvm/
check "devvm create --agent --from $upstream --backend $backend ${image[*]}" -- \
    "$devvm" -n "$vm" create --agent --from "$upstream" --backend "$backend" "${image[@]}" --trust-unread-definition
made_vm=yes
"$devvm" -n "$vm" status
"$devvm" -n "$vm" ssh 'grep ^PRETTY_NAME= /etc/os-release' < /dev/null
step "2. setup-dev: the enrolment"
check "devvm setup-dev --enrol-*" -- "$devvm" -n "$vm" setup-dev \
    --enrol-remote https://github.com/uellue-bot/werkstatt --enrol-commit "$commit" \
    --enrol-script enrolment/enrol --enrol-params "$TMP/params" --claude-token-file "$TMP/claude-token" < /dev/null
step "3. what was placed"
check "record, key, instructions, commands" -- "$devvm" -n "$vm" ssh \
    'cat /etc/werkstatt/enrolment && cat /etc/werkstatt/own-key && head -n 3 /etc/claude-code/CLAUDE.md &&
     ls -l /usr/local/bin/werkstatt-claude /usr/local/bin/werkstatt-done /usr/local/bin/werkstatt-incoming /usr/local/bin/werkstatt-read &&
     git -C ~/sandbox remote -v && ps -o pid,comm -p 1' < /dev/null
step "4. werkstatt-claude finds the installed claude from a shell that is not a login shell"
check "werkstatt-claude --version" -- "$devvm" -n "$vm" ssh 'werkstatt-claude --version' < /dev/null
step "5. werkstatt-done, without a GitHub token in the machine"
rc=0
"$devvm" -n "$vm" ssh werkstatt-done < /dev/null > "$TMP/done" 2>&1 || rc=$?
cat "$TMP/done"
echo "werkstatt-done ended with status $rc"
other=$(grep '^FAILED ' "$TMP/done" | grep -v '^FAILED  a push to ' || true)
if [ -n "$other" ]; then
    echo "FAILED: werkstatt-done failed on more than the pushes:"
    echo "$other"
    echo "The trial FAILED. Log: $log"
    exit 1
fi
echo "PASSED: werkstatt-done failed on nothing but the pushes, which need the machine's GitHub token"
echo
echo "The trial PASSED. Log: $log"
