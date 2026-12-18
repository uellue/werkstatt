#!/bin/bash
# In the agent machine of tests/vm/machine-upgrade-trial.sh, as the machine's user: werkstatt-upgrade
# from OLD to NEW of the scratch upstream, its refusals, a second run at the same time, an
# interrupted move resumed, and the checks of what is placed afterwards. Each check prints PASSED or
# FAILED; the run goes on after a failure and ends with status 1 if any failed.
# Usage, in the machine: machine-upgrade-in-machine.sh [--setup-only] REMOTE OLD NEW SIDEWAYS
#   --setup-only  only move stable to NEW and put werkstatt-upgrade, standing in for the placed
#                 command, in ~/.local/bin; check that a shell finds it, and end
set -uo pipefail
setup_only=''
if [ "${1:-}" = --setup-only ]; then setup_only=yes; shift; fi
remote=$1 old=$2 new=$3 sideways=$4
dir=/var/tmp/upgrade-trial
up=$dir/upstream.git
failed=0
step() { echo; echo "=== $*"; }
ok() { if [ "$1" = 0 ]; then echo "PASSED: $2"; else echo "FAILED: $2"; failed=$((failed + 1)); fi; }
expect() {  # expect STATUS PATTERN DESCRIPTION -- COMMAND...: the status, and PATTERN in its output
    local want=$1 pattern=$2 what=$3 rc=0
    shift 4
    "$@" > "$dir/out" 2>&1 || rc=$?
    sed 's/^/    | /' "$dir/out"
    [ "$rc" = "$want" ] && grep -q -- "$pattern" "$dir/out"
    ok $? "$what (status $rc)"
}

git clone -q --mirror "$dir/upstream.bundle" "$up"
# The placed command, with its fetch pointed at the copy of the upstream (the one stand-in)
cat > "$dir/run.py" << EOF
import importlib.machinery, importlib.util, sys
loader = importlib.machinery.SourceFileLoader("upgrade", "/usr/local/bin/werkstatt-upgrade")
spec = importlib.util.spec_from_loader("upgrade", loader)
m = importlib.util.module_from_spec(spec)
loader.exec_module(m)
m.PROTOCOLS = ["-c", "protocol.allow=never", "-c", "protocol.file.allow=always"]
m.fetch_url = lambda r: "$up" if r == "$remote" else r
sys.exit(m.main(sys.argv[1:]))
EOF
upgrade() { python3 -I "$dir/run.py" "$@"; }
stable() { git -C "$up" update-ref refs/heads/stable "$1"; }
absent() { sudo test ! -e "$1"; }
lacks() { ! grep -q -- "$1" "$2"; }

if [ -n "$setup_only" ]; then
    stable "$new"
    mkdir -p ~/.local/bin
    printf '#!/bin/sh\n# The trial'"'"'s stand-in: the placed command, its fetch pointed at %s\nexec python3 -I %s/run.py "$@"\n' \
        "$up" "$dir" > ~/.local/bin/werkstatt-upgrade
    chmod 755 ~/.local/bin/werkstatt-upgrade
    # An interactive shell, as the tester's devvm ssh, finds the stand-in first and it answers
    # shellcheck disable=SC2016  # $HOME is the inner shell's
    expect 0 "a newer release exists, $new" "an interactive shell's werkstatt-upgrade is the stand-in" -- \
        bash -ic 'command -v werkstatt-upgrade | grep -qx "$HOME/.local/bin/werkstatt-upgrade" && werkstatt-upgrade --check'
    exit "$failed"
fi

step "0. enrolled at OLD; a session's files planted"
grep -q "^commit=$old$" /etc/werkstatt/enrolment; ok $? "the record names OLD"
grep -q "^werkstatt_remote=$remote$" /etc/werkstatt/enrolment; ok $? "the record names the remote"
ls /usr/local/bin/werkstatt-trial-gone > /dev/null; ok $? "OLD placed werkstatt-trial-gone"
lacks werkstatt-upgrade /etc/claude-code/CLAUDE.md; ok $? "OLD's instruction text has no werkstatt-upgrade line"
scratch=/tmp/claude-$(id -u)/trial
mem=~/.claude/projects/-opt-werkstatt-claude-home/memory
mkdir -p "$mem" ~/.local/state/werkstatt "$scratch/scratchpad"
echo "- a memory of the trial" > "$mem/MEMORY.md"
echo kept > ~/.local/state/werkstatt/trial-state
echo kept > "$scratch/scratchpad/note"
git -C ~/sandbox worktree add -q -b trial-topic ~/sandbox/.worktrees/trial-topic
echo work > ~/sandbox/.worktrees/trial-topic/uncommitted
planted=("$mem/MEMORY.md" ~/.local/state/werkstatt/trial-state "$scratch/scratchpad/note"
         ~/sandbox/.worktrees/trial-topic/uncommitted)
sha256sum "${planted[@]}" > "$dir/planted.sha"

step "1. --check at the release"
expect 0 "at the release" "--check with stable at OLD" -- upgrade --check

step "2. stable moved to NEW"
stable "$new"
expect 0 "a newer release exists, $new" "--check names NEW" -- upgrade --check
expect 0 "werkstatt-upgrade --to $new" "werkstatt-upgrade shows, without a terminal" -- upgrade
grep -q "Removed, because the new commit no longer places them:" "$dir/out" &&
    grep -q "/usr/local/bin/werkstatt-trial-gone" "$dir/out"
ok $? "what is shown names werkstatt-trial-gone for removal"
grep -q "^  +## The kaizen plugin's standing instructions (https://github.com/uellue/skills at adb1598" "$dir/out"
ok $? "what is shown holds the instruction text built from each tree, the kaizen part at each pin"
grep -q "^  M	enrolment/place.d/10-machine$" "$dir/out"; ok $? "what is shown names every other changed file"

step "3. refusals"
expect 2 "takes no remote" "an argument naming a remote" -- upgrade https://github.com/uellue/werkstatt
expect 2 "takes the full id" "--to with a remote" -- upgrade --to https://github.com/uellue/werkstatt
expect 1 "is not the tip" "--to OLD, not the tip" -- upgrade --to "$old"

step "4. a second run while the first moves; the first interrupted"
setsid python3 -I "$dir/run.py" --to "$new" > "$dir/first" 2>&1 < /dev/null &
first=$!
for _ in $(seq 120); do grep -q "Running the enrolment" "$dir/first" && break; sleep 1; done
expect 1 "Another werkstatt-upgrade is running" "a second run at the same time" -- upgrade --to "$new"
for _ in $(seq 300); do grep -q "^commit=$new$" /etc/werkstatt/enrolment && break; sleep 1; done
sleep 3
if kill -0 "$first" 2> /dev/null; then
    kill -TERM "$first"   # to the command alone: it passes the signal on and waits for the step
    wait "$first"
    rc=$?
    echo "The first run interrupted (SIGTERM to the command alone) after the record named NEW: status $rc."
    ok "$((rc != 143))" "the interrupted run ends with 128 + 15"
    steps=$(pgrep -af 'enrolment/(enrol|place\.d)' || true)
    ok "${#steps}" "no step of the enrolment runs on after it${steps:+: $steps}"
    expect 0 "was not finished" "--check while the move is pending" -- upgrade --check
    ok "$(($(wc -l < "$dir/out") != 1))" "--check while the move is pending says it in one line"
    interrupted=yes
else
    wait "$first"
    echo "The first run ended before it could be interrupted (status $?): the resume is not tried."
    interrupted=no
fi
sed 's/^/    | /' "$dir/first" | tail -n 15
sudo cat /var/lib/devvm/enrolment/upgrade-pending
left=$(find /tmp -maxdepth 1 -name 'werkstatt-upgrade-*')
ok "${#left}" "the interrupted run left no scratch repository${left:+: $left}"

step "5. run again: resumes"
if [ "$interrupted" = yes ]; then
    expect 0 "is taken up again" "the run after the interruption resumes from OLD" -- upgrade --to "$new"
    grep -q "moved from Werkstatt $old to $new" "$dir/out"; ok $? "it says it moved from OLD to NEW"
fi

step "6. what is placed now"
grep -q "^commit=$new$" /etc/werkstatt/enrolment; ok $? "the record names NEW"
tree=/var/lib/devvm/enrolment/$new
grep -q "werkstatt-upgrade --check" /etc/claude-code/CLAUDE.md; ok $? "the instruction text holds NEW's lines on werkstatt-upgrade"
grep -q "$new" /etc/claude-code/CLAUDE.md; ok $? "the instruction text names NEW"
grep -q '"ListAgents"' /etc/claude-code/managed-settings.json; ok $? "the managed settings are NEW's (ListAgents denied)"
cmp /etc/claude-code/managed-settings.json "$tree/enrolment/claudes-home/managed-settings.json"
ok $? "the managed settings equal NEW's file"
absent /usr/local/bin/werkstatt-trial-gone; ok $? "werkstatt-trial-gone, placed only by OLD, is gone"
pin=$(sed -n 's/^commit=//p' "$tree/enrolment/kaizen.pin")
python3 -c 'import json, os; d = json.load(open(os.path.expanduser("~/.claude/plugins/installed_plugins.json"))); print({k: v[0]["gitCommitSha"] for k, v in d["plugins"].items()})' | tee "$dir/plugins"
grep -q "'kaizen@uellue': '$pin'" "$dir/plugins"; ok $? "the kaizen plugin is at NEW's pin $pin"
bad=0
while read -r path; do
    case $path in ''|\#*) continue ;; esac
    if [ ! -e "$path" ]; then echo "    missing: $path"; bad=1; continue; fi
    case $path in
        /usr/local/bin/*|/opt/werkstatt/bin/*)
            src=$(find "$tree/enrolment" -type f -name "$(basename "$path")" | head -n 1)
            if [ -z "$src" ] || ! sudo cmp -s "$path" "$src"; then echo "    differs from NEW's tree: $path"; bad=1; fi ;;
    esac
done < "$tree/enrolment/placed"
ok "$bad" "every file of NEW's enrolment/placed exists; its commands equal NEW's"
extra=$( { sudo find /etc/claude-code /etc/werkstatt /opt/werkstatt/bin -type f; ls -d /usr/local/bin/werkstatt-*; } |
        sort | grep -vxF -f <(grep -v '^#' "$tree/enrolment/placed") || true)
ok "${#extra}" "nothing is placed that NEW's enrolment/placed does not list${extra:+: $extra}"
absent /var/lib/devvm/enrolment/upgrade-pending; ok $? "no move is pending"
sha256sum -c --quiet "$dir/planted.sha"; ok $? "memory, state, scratch and the worktree's file are untouched"
git -C ~/sandbox worktree list | grep -q trial-topic; ok $? "the worktree is still listed"
expect 0 "at the release" "--check at NEW" -- upgrade --check
# No session can run here (a made-up Claude token): without an id it lists the recorded lists, none
expect 2 "none (nothing in" "werkstatt-loaded, no session id: no list recorded" -- werkstatt-loaded
expect 0 "a memory of the trial" "werkstatt-loaded --memory" -- werkstatt-loaded --memory

step "7. stable moved sideways"
stable "$sideways"
expect 0 "does not contain mu-trial's commit $new" "--check, sideways" -- upgrade --check
expect 1 "does not contain mu-trial's commit $new" "werkstatt-upgrade, sideways" -- upgrade
expect 1 "does not contain mu-trial's commit $new" "--to SIDEWAYS" -- upgrade --to "$sideways"
grep -q "^commit=$new$" /etc/werkstatt/enrolment; ok $? "the record still names NEW"

echo
echo "In the machine: $failed check(s) failed."
[ "$failed" = 0 ]
