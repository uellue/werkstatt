#!/bin/bash
# The enrolment in an agent machine of another guest (change distros, E82; review 1, finding 2), on
# a host whose devvm (DEVVM names it) takes --image:
#   1. devvm -n NAME create --agent --from the sandbox's upstream --image IMAGE
#   2. devvm setup-dev with --enrol-* options, as werkstatt create's step [enrol] runs it, and a
#      made-up Claude token: the whole enrolment at COMMIT
#   3. what was placed and installed: the record, the instruction text, the commands, gh from
#      GitHub's repository with the key of enrolment/keys/, the tools of the hallway test
#   4. werkstatt-claude --version from a shell that is not a login shell
#   5. werkstatt-done: without a GitHub token in the machine (this run gives none) the two pushes
#      cannot pass; every other line must
# Afterwards the machine is destroyed and the folder removed. Written after Mission B's
# tests/vm/enrolment-container.sh (change containers).
#
# Usage: tests/vm/enrolment-image.sh IMAGE COMMIT NAME
#   IMAGE   a SPEC devvm takes, such as rocky:9 or ubuntu:24.04
#   COMMIT  the full id of a Werkstatt commit on https://github.com/uellue-bot/werkstatt
#   NAME    the machine's name; a machine of that name must not exist
# devvm's own settings (~/.config/devvm/site.env) are used and not changed.
# Exit status 0 when steps 1 to 4 passed and werkstatt-done failed on nothing but the pushes.
set -euo pipefail

usage="usage: enrolment-image.sh IMAGE COMMIT NAME"
image=${1:?$usage}
commit=${2:?$usage}
vm=${3:?$usage}
devvm=${DEVVM:-/home/dev/devvm/devvm}
upstream=https://github.com/werkstatt-sandbox/sandbox
[[ $commit =~ ^[0-9a-f]{40}$ ]] || { echo "COMMIT must be a full id of 40 hexadecimal digits" >&2; exit 2; }

TMP=$(mktemp -d "${TMPDIR:-/tmp}/enrolment-image.XXXXXX")
made_vm=''
log=${TMPDIR:-/tmp}/enrolment-image-${image//[^a-z0-9.]/-}-$(date -u +%Y%m%dT%H%M%SZ).log   # kept after the run
# shellcheck disable=SC2317  # run by the trap
cleanup() {
    set +e
    [ -z "$made_vm" ] || "$devvm" -n "$vm" destroy -y > /dev/null
    rm -rf -- "${TMP:?}"
}
trap cleanup EXIT
exec > >(tee "$log") 2>&1
echo "The enrolment in an agent machine of $image, Werkstatt at $commit, devvm at $(git -C "$(dirname "$devvm")" rev-parse HEAD), $(date -u)"

printf '%s\n' 'bot_name=uellue-bot' 'bot_email=uellue-bot@users.noreply.github.com' 'bot_login=uellue-bot' \
    > "$TMP/params"
(umask 077 && echo sk-ant-oat01-made-up-for-the-image-trial > "$TMP/claude-token")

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

step "0. devvm checks the image, making nothing"
check "devvm images $image" -- "$devvm" images "$image"
step "1. create the agent machine"
# --trust-unread-definition: no terminal to answer the question about the sandbox's .devvm/
check "devvm create --agent --from $upstream --image $image" -- \
    "$devvm" -n "$vm" create --agent --from "$upstream" --image "$image" --trust-unread-definition < /dev/null
made_vm=yes
step "2. setup-dev: the enrolment"
check "devvm setup-dev --enrol-*" -- "$devvm" -n "$vm" setup-dev \
    --enrol-remote https://github.com/uellue-bot/werkstatt --enrol-commit "$commit" \
    --enrol-script enrolment/enrol --enrol-params "$TMP/params" --claude-token-file "$TMP/claude-token" < /dev/null
step "3. what was placed and installed"
check "record, instructions, commands" -- "$devvm" -n "$vm" ssh \
    'grep -E "^(ID|VERSION_ID)=" /etc/os-release && cat /etc/werkstatt/enrolment && head -n 3 /etc/claude-code/CLAUDE.md &&
     ls -l /usr/local/bin/werkstatt-claude /usr/local/bin/werkstatt-done /usr/local/bin/werkstatt-incoming /usr/local/bin/werkstatt-read' < /dev/null
check "gh from GitHub's repository, its key from enrolment/keys/" -- "$devvm" -n "$vm" ssh \
    'gh --version | head -n 1 &&
     if command -v rpm > /dev/null; then rpm -q --qf "%{NAME} %{VERSION} from %{FROMREPO}\n" gh 2> /dev/null || rpm -q gh;
         cat /etc/yum.repos.d/gh-cli.repo; sha256sum /etc/pki/rpm-gpg/githubcli-archive-keyring.asc;
     else apt-cache policy gh | head -n 4; cat /etc/apt/sources.list.d/github-cli.list;
         sha256sum /etc/apt/keyrings/githubcli-archive-keyring.gpg; fi' < /dev/null
step "3b. the tools of the hallway test (a missing one is named by the enrolment, not an error)"
# shellcheck disable=SC2016  # expanded in the machine
"$devvm" -n "$vm" ssh 'for t in Xvfb xterm xdotool convert; do printf "%s: " "$t"; command -v "$t" || echo missing; done' < /dev/null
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
