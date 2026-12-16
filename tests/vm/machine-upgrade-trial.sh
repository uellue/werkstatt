#!/bin/bash
# The trial of werkstatt-upgrade in a real agent machine (change machine-upgrade, task 2.8,
# uellue-bot/werkstatt#94), on the build machine:
#   1. a scratch Werkstatt upstream, a bare repository in this run's folder, with three commits on
#      TIP: OLD ("trial: the old state": without the two instruction lines on werkstatt-upgrade,
#      without "ListAgents" in the managed settings' deny list, the kaizen pin one commit earlier, and
#      a command werkstatt-trial-gone that only it places), NEW (the revert of OLD: the tree of TIP)
#      and SIDEWAYS (TIP's tree on TIP, not containing OLD); stable at OLD
#   2. an agent machine made with devvm -n mu-trial create --agent --from the sandbox, enrolled
#      with devvm setup-dev at OLD from that bare repository, with a made-up Claude token and the
#      parameter file werkstatt create writes (werkstatt_remote=https://github.com/werkstatt-trial/
#      werkstatt, werkstatt_ref=stable); no GitHub token
#   3. in the machine, tests/vm/machine-upgrade-in-machine.sh: the steps and checks it lists
# Afterwards the machine is destroyed and the folder removed; the log is kept.
#
# The one stand-in: the record names a GitHub remote, as werkstatt-upgrade requires, and the run in
# the machine loads the placed /usr/local/bin/werkstatt-upgrade with its fetch pointed at a copy of
# the bare repository in the machine (protocol file allowed), as tests/test_upgrade.py does. sudo,
# the enrolment, the placing steps, the installs and the removal are the real ones.
#
usage() {
    cat << 'EOF'
Usage: TMPDIR=FOLDER tests/vm/machine-upgrade-trial.sh [TIP]
       TMPDIR=FOLDER tests/vm/machine-upgrade-trial.sh --setup-only [TIP]
       tests/vm/machine-upgrade-trial.sh --help
  TIP           the full id of a commit of this checkout that holds werkstatt-upgrade; default HEAD
  --setup-only  for a hallway test: make the scratch upstream, create and enrol the machine at OLD,
                move stable to NEW and leave the machine running, with werkstatt-upgrade in it
                standing in for the placed command (its fetch pointed at the copy of the upstream);
                the last lines name the machine, how to reach it and how to clean up
TMPDIR (default /home/dev/wt/tmp) holds the run's folder and its log; VM_LOCK the lock for nested
VMs (default /home/dev/wt/vm.lock); DEVVM devvm's path (default /home/dev/devvm/devvm).
EOF
}
# devvm's settings are read from ~/.config/devvm/site.env and copied, with the enrolment's four
# lines added, into a HOME of this run's own; the real site.env is not changed.
# It does not start when a VM mu-trial exists. Exit status 0 when every step passed.
set -euo pipefail

setup_only=''
case ${1:-} in
    -h|--help) usage; exit 0 ;;
    --setup-only) setup_only=yes; shift ;;
    -*) usage >&2; exit 2 ;;
esac
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
repo=$(git -C "$here" rev-parse --show-toplevel)
tip=${1:-$(git -C "$repo" rev-parse HEAD)}
devvm=${DEVVM:-/home/dev/devvm/devvm}
lock=${VM_LOCK:-/home/dev/wt/vm.lock}   # the lock for nested VMs
vm=mu-trial
sandbox=https://github.com/werkstatt-sandbox/sandbox
remote=https://github.com/werkstatt-trial/werkstatt   # never fetched: the record's name for the copy
old_pin=3c84b48b2d26b6eb3f27a035c4962896b26932ab        # the parent of the kaizen pin of TIP
real_home=$HOME
[[ $tip =~ ^[0-9a-f]{40}$ ]] || { echo "TIP must be a full id of 40 hexadecimal digits" >&2; exit 2; }

TMP=$(mktemp -d "${TMPDIR:-/home/dev/wt/tmp}/mu-trial.XXXXXX")
made_vm=''
log=${TMPDIR:-/home/dev/wt/tmp}/mu-trial-$(date -u +%Y%m%dT%H%M%SZ).log   # kept after the run
# shellcheck disable=SC2317,SC2329  # run by the trap (SC2329: newer shellcheck, Ubuntu 26.04)
cleanup() {
    set +e
    if [ -n "$made_vm" ]; then
        HOME=$TMP/home flock "$lock" "$devvm" -n "$vm" destroy -y > /dev/null
    fi
    rm -rf -- "${TMP:?}"
}
trap cleanup EXIT
exec > >(tee "$log") 2>&1
echo "The trial of werkstatt-upgrade, TIP $tip, $(date -u)"
step() { echo; echo "=== $*"; }

step "1. the scratch upstream"
g() { git -C "$TMP/work" -c user.name=trial -c user.email=trial@example.invalid -c commit.gpgSign=false "$@"; }
git clone -q --no-checkout "$repo" "$TMP/work"
g checkout -q --detach "$tip"
grep -v 'werkstatt-upgrade' "$TMP/work/enrolment/instructions.d/10-werkstatt.md" > "$TMP/instr"
cp "$TMP/instr" "$TMP/work/enrolment/instructions.d/10-werkstatt.md"
sed -i 's/, "ListAgents"\]/]/' "$TMP/work/enrolment/claudes-home/managed-settings.json"
sed -i "s/^commit=.*/commit=$old_pin/" "$TMP/work/enrolment/kaizen.pin"
printf '#!/bin/sh\necho only the old commit places this\n' > "$TMP/work/enrolment/commands/werkstatt-trial-gone"
chmod 755 "$TMP/work/enrolment/commands/werkstatt-trial-gone"
sed -i 's|^    "werkstatt-upgrade": "usr/local/bin/werkstatt-upgrade",$|&\n    "werkstatt-trial-gone": "usr/local/bin/werkstatt-trial-gone",|' \
    "$TMP/work/enrolment/place.d/10-machine"
echo /usr/local/bin/werkstatt-trial-gone >> "$TMP/work/enrolment/placed"
g add -A
g commit -q -m "trial: the old state"
old=$(g rev-parse HEAD)
g revert --no-edit HEAD > /dev/null
new=$(g rev-parse HEAD)
git -C "$TMP/work" diff --quiet "$tip" "$new" || { echo "NEW's tree is not TIP's" >&2; exit 1; }
sideways=$(g commit-tree -p "$tip" -m "trial: sideways" "$tip^{tree}")
git init -q --bare --initial-branch=stable "$TMP/upstream.git"
g push -q "$TMP/upstream.git" "$old:refs/heads/stable" "$new:refs/trial/new" "$sideways:refs/trial/sideways"
git -C "$TMP/work" diff --stat "$tip" "$old"
echo "OLD $old"; echo "NEW $new"; echo "SIDEWAYS $sideways"

# devvm's settings in a HOME of this run's own, with the enrolment's lines
mkdir -p "$TMP/home/.config/devvm"
grep -v '^DEVVM_ENROL_' "$real_home/.config/devvm/site.env" > "$TMP/home/.config/devvm/site.env"
printf '%s\n' 'bot_name=uellue-bot' 'bot_email=uellue-bot@users.noreply.github.com' 'bot_login=uellue-bot' \
    "werkstatt_remote=$remote" werkstatt_ref=stable > "$TMP/params"
printf '%s\n' "DEVVM_ENROL_REMOTE=$TMP/upstream.git" "DEVVM_ENROL_COMMIT=$old" \
    DEVVM_ENROL_SCRIPT=enrolment/enrol "DEVVM_ENROL_PARAMS=$TMP/params" >> "$TMP/home/.config/devvm/site.env"
(umask 077 && echo sk-ant-oat01-made-up-for-the-upgrade-trial > "$TMP/claude-token")
export HOME=$TMP/home GIT_TERMINAL_PROMPT=0

status_out=$("$devvm" -n "$vm" status 2>&1) || true
if [ "$status_out" != "No VM $vm (see: devvm ls)" ] && [ "$status_out" != "No VM $vm (see: devvm ls -a)" ]; then
    echo "A VM $vm exists, or devvm cannot say that none does ($status_out). Destroy it first:"
    echo "flock $lock $devvm -n $vm destroy -y"
    exit 1
fi

step "2. the agent machine, enrolled at OLD"
flock "$lock" "$devvm" -n "$vm" create --agent --from "$sandbox" --trust-unread-definition
made_vm=yes
"$devvm" -n "$vm" setup-dev --claude-token-file "$TMP/claude-token"

step "3. in the machine"
git -C "$TMP/upstream.git" bundle create -q "$TMP/upstream.bundle" --all
"$devvm" -n "$vm" ssh 'mkdir -p /var/tmp/upgrade-trial && cat > /var/tmp/upgrade-trial/upstream.bundle' < "$TMP/upstream.bundle"
"$devvm" -n "$vm" ssh 'cat > /var/tmp/upgrade-trial/in-machine.sh' < "$here/machine-upgrade-in-machine.sh"
rc=0
if [ -n "$setup_only" ]; then
    "$devvm" -n "$vm" ssh "bash /var/tmp/upgrade-trial/in-machine.sh --setup-only $remote $old $new $sideways" < /dev/null ||
        { echo "The setup FAILED. Log: $log"; exit 1; }
    made_vm='' keep=$TMP   # left for the hallway test; the cleanup line below removes both
    trap - EXIT
    echo
    echo "Set up for a hallway test. Log: $log"
    echo "Machine: $vm, enrolled at OLD $old; stable of its Werkstatt upstream is at NEW $new"
    echo "Reach it: HOME=$keep/home $devvm -n $vm ssh"
    echo "In it, werkstatt-upgrade is ~/.local/bin/werkstatt-upgrade: the placed /usr/local/bin/werkstatt-upgrade, its fetch pointed at /var/tmp/upgrade-trial/upstream.git"
    echo "Clean up: HOME=$keep/home flock $lock $devvm -n $vm destroy -y && rm -rf -- $keep"
    exit 0
fi
"$devvm" -n "$vm" ssh "bash /var/tmp/upgrade-trial/in-machine.sh $remote $old $new $sideways" < /dev/null || rc=$?
echo
if [ "$rc" = 0 ]; then echo "The trial PASSED. Log: $log"; else echo "The trial FAILED (status $rc). Log: $log"; fi
exit "$rc"
