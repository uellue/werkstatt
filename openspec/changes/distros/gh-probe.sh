#!/bin/bash
# Probe the gh calls Werkstatt makes, with one gh binary: probe.sh GH_BINARY
# Uses a copy of this machine's gh configuration (removed at the end); prints no token.
set -u
GH="$1"
W=$(mktemp -d "${TMPDIR:-/tmp}/ghprobe.XXXXXX")
trap 'rm -rf -- "${W:?}"' EXIT
mkdir -p "$W/cfg" "$W/empty" "$W/home"
chmod 700 "$W"
cp -a ~/.config/gh/. "$W/cfg/"
echo "== $("$GH" --version | head -1)"

# T1 init/gh_api: gh api --hostname github.com -i -X GET user, with a stored login
out=$(GH_CONFIG_DIR="$W/cfg" GH_PROMPT_DISABLED=1 "$GH" api --hostname github.com -i -X GET user 2>"$W/err"); rc=$?
first=$(printf '%s\n' "$out" | head -1 | tr -d '\r')
login=$(printf '%s\n' "$out" | tr -d '\r' | sed '1,/^$/d' | python3 -I -c 'import json,sys; print(json.load(sys.stdin).get("login"))' 2>/dev/null)
echo "T1 api -i user: rc=$rc first='$first' login=$login $(head -c 200 "$W/err")"

# T2 gh_api without a login: Werkstatt takes exit status 4 as "no login"
GH_CONFIG_DIR="$W/empty" GH_PROMPT_DISABLED=1 "$GH" api --hostname github.com -i -X GET user >/dev/null 2>"$W/err"; rc=$?
echo "T2 api without login: rc=$rc (want 4) $(head -c 160 "$W/err" | tr '\n' ' ')"

# T3, T4 the instruction text's change lists (no titles)
for kind in issues prs; do
  out=$(GH_CONFIG_DIR="$W/cfg" "$GH" search "$kind" -R uellue-bot/werkstatt -R uellue-bot/devvm --updated '>=2026-12-10T00:00:00Z' \
        --sort updated --limit 100 --json repository,number,author,updatedAt \
        --jq '.[] | "\(.repository.nameWithOwner)#\(.number) \(.updatedAt) \(.author.login)"' 2>"$W/err"); rc=$?
  echo "T-search $kind: rc=$rc lines=$(printf '%s' "$out" | grep -c .) $(head -c 160 "$W/err" | tr '\n' ' ')"
done

# T5 enrolment: gh auth setup-git --hostname github.com (in a scratch HOME)
HOME="$W/home" GH_CONFIG_DIR="$W/cfg" "$GH" auth setup-git --hostname github.com 2>"$W/err"; rc=$?
echo "T5 setup-git: rc=$rc helper=$(git config -f "$W/home/.gitconfig" --get-all 'credential.https://github.com.helper' 2>/dev/null | tr '\n' '|') $(head -c 160 "$W/err")"

# T6 the repository check of werkstatt create: gh api repos/OWNER/REPO --jq .permissions.push
out=$(GH_CONFIG_DIR="$W/cfg" "$GH" api repos/uellue-bot/werkstatt --jq .permissions.push 2>"$W/err"); rc=$?
echo "T6 api --jq: rc=$rc out=$out $(head -c 160 "$W/err")"
