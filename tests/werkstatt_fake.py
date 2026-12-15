"""Stand-ins for gh, devvm, git, curl, podman and docker in the tests of bin/werkstatt (tests/test_werkstatt.py).

Called as `python3 -I werkstatt_fake.py NAME ARGS...` from small wrappers named gh, devvm, git, curl,
podman and docker that the tests put first on PATH. The state of the stand-in GitHub, the VMs and the remotes is the
JSON file $FAKE_STATE; every call is appended to the JSON lines file $FAKE_RECORD with its
arguments, its whole environment and its standard input, so that a test can search them.

Nothing here talks to a network. The administrative token is the string in state["admin_token"],
written into hosts.yml by `gh auth login`; machine tokens are keys of state["tokens"].
"""

import json
import os
import re
import resource
import sys


def load():
    with open(os.environ["FAKE_STATE"]) as f:
        return json.load(f)


def save(state):
    tmp = os.environ["FAKE_STATE"] + ".new"
    with open(tmp, "w") as f:
        json.dump(state, f, indent=1)
    os.replace(tmp, os.environ["FAKE_STATE"])


def record(name, args, stdin):
    with open(os.environ["FAKE_RECORD"], "a") as f:
        f.write(
            json.dumps(
                {
                    "prog": name,
                    "args": args,
                    "env": dict(os.environ),
                    "stdin": stdin,
                    "cwd": os.getcwd(),
                    "core": resource.getrlimit(resource.RLIMIT_CORE),
                }
            )
            + "\n"
        )


# --- gh ---------------------------------------------------------------------------------------


def gh_identity(state):
    """The login gh acts as: by GH_TOKEN, else by the hosts.yml of GH_CONFIG_DIR, else the principal's
    own gh."""
    token = os.environ.get("GH_TOKEN")
    if token:
        return state["tokens"].get(token, {}).get("login"), token
    folder = os.environ.get("GH_CONFIG_DIR")
    if folder:
        try:
            with open(os.path.join(folder, "hosts.yml")) as f:
                text = f.read()
        except OSError:
            return None, None
        m = re.search(r"user: (\S+)", text)
        return (m.group(1) if m else None), None
    return state.get("principal_gh"), None


def user(state, login):
    return state["users"][login]


def repo_key(owner, name):
    return f"{owner}/{name}".lower()


def repo_view(state, r, viewer_token=None):
    view = {k: v for k, v in r.items() if k not in ("collaborators", "invitations", "labels", "limit")}
    view["owner"] = {"login": r["owner"], "id": user(state, r["owner"])["id"]}
    view["full_name"] = f"{r['owner']}/{r['name']}"
    if r.get("parent"):
        p = state["repos"][r["parent"].lower()]
        view["parent"] = {"id": p["id"], "full_name": f"{p['owner']}/{p['name']}"}
    if viewer_token:
        t = state["tokens"][viewer_token]
        view["permissions"] = {"push": view["full_name"].lower() in [x.lower() for x in t.get("repos", [])]}
    return view


class Answer(Exception):
    def __init__(self, status, body=None, headers=None):
        self.status, self.body, self.headers = status, body, headers or {}


# A fine-grained token (one without "scopes") has the permissions of its "perms", by default those that
# werkstatt's link fills in; a request that needs another answers as GitHub does without it.
LINK_PERMS = {
    "contents": "write",
    "issues": "write",
    "pull_requests": "write",
    "workflows": "write",
    "actions": "read",
    "metadata": "read",
}


def need(state, token, perm, level):
    t = state["tokens"].get(token) if token else None
    if t is None or "scopes" in t:  # your own gh, or a classic token: as the account's role allows
        return
    have = t.get("perms", LINK_PERMS).get(perm)
    if not (have == "write" or have == level):
        raise Answer(
            403,
            {"message": "Resource not accessible by personal access token"},
            {"X-Accepted-GitHub-Permissions": f"{perm}={level}"},
        )


def public_user(state, login):
    """GitHub's answer for users/LOGIN: the login as GitHub spells it and the account number;
    state["public_answers"] replaces the answer for a login, to try odd ones."""
    if login in state.get("public_answers", {}):
        return Answer(200, state["public_answers"][login])
    for name, u in state["users"].items():
        if name.lower() == login.lower():
            return Answer(200, {"login": name, "id": u["id"]})
    return Answer(404, {"message": "Not Found"})


def api(state, login, token, method, path, fields):
    # A token that ended or was revoked: GitHub answers 401 to either
    if login is None or token and state["tokens"].get(token, {}).get("refused"):
        raise Answer(401, {"message": "Bad credentials"})
    if path in state.get(
        "rate_limited", ()
    ):  # GitHub's 403 for a rate limit ("Troubleshooting the REST API")
        raise Answer(403, {"message": "API rate limit exceeded for user ID 1."})
    m = re.fullmatch(r"repos/([^/]+)/([^/]+)(/.*)?", path)
    if path == "user" and method == "GET":
        u = user(state, login)
        headers = {}
        if token and state["tokens"][token].get("expires"):
            headers["github-authentication-token-expiration"] = state["tokens"][token]["expires"]
        if token and "scopes" in state["tokens"][token]:  # a classic token: GitHub names its scopes
            headers["X-Oauth-Scopes"] = state["tokens"][token]["scopes"]
        raise Answer(
            200, {"login": login, "id": u["id"], "name": u.get("name"), "email": u.get("email")}, headers
        )
    if path == "user/repository_invitations" and method == "GET":
        uid = user(state, login)["id"]
        out = []
        for r in state["repos"].values():
            for inv in r.get("invitations", []):
                if inv["invitee"] == login:
                    out.append(
                        {
                            "id": inv["id"],
                            "repository": {"id": r["id"], "full_name": f"{r['owner']}/{r['name']}"},
                            "invitee": {"login": login, "id": uid},
                        }
                    )
        raise Answer(200, out)
    im = re.fullmatch(r"user/repository_invitations/([0-9]+)", path)
    if im and method == "PATCH":
        for r in state["repos"].values():
            for inv in list(r.get("invitations", [])):
                if str(inv["id"]) == im.group(1) and inv["invitee"] == login:
                    r["invitations"].remove(inv)
                    r.setdefault("collaborators", []).append(login)
                    raise Answer(204)
        raise Answer(404, {"message": "Not Found"})
    um = re.fullmatch(r"users/([^/]+)", path)
    if um and method == "GET":
        raise public_user(state, um.group(1))
    if path in ("user/keys", "user/gpg_keys") and method == "GET":
        need(state, token, path.split("/")[1], "read")
        raise Answer(200, [])
    if not m:
        raise Answer(404, {"message": "Not Found"})
    owner, name, rest = m.group(1), m.group(2), m.group(3) or ""
    r = state["repos"].get(repo_key(owner, name))
    if r is not None and r.get("pending"):  # a fork GitHub has not finished making
        raise Answer(404, {"message": "Not Found"})
    if r is None or (r.get("private") and login != r["owner"] and not state.get("private_visible")):
        raise Answer(404, {"message": "Not Found"})
    if rest == "" and method == "GET":
        raise Answer(200, repo_view(state, r, token))
    if rest == "" and method == "PATCH":
        if login != r["owner"]:
            raise Answer(403, {"message": "Forbidden"})
        if "has_issues" in fields:
            r["has_issues"] = fields["has_issues"] in ("true", True)
        raise Answer(200, repo_view(state, r))
    if rest == "/forks" and method == "POST":
        key = repo_key(login, r["name"])
        if key not in state["repos"]:
            state["next_id"] += 1
            state["repos"][key] = {
                "id": state["next_id"],
                "owner": login,
                "name": r["name"],
                "fork": True,
                "parent": repo_key(r["owner"], r["name"]),
                "private": False,
                "has_issues": False,
                "description": r.get("description", ""),
                "pending": state.get("fork_delay", 0),
            }
        raise Answer(202, repo_view(state, state["repos"][key]))
    cm = re.fullmatch(r"/collaborators/([^/]+)", rest)
    if cm and method == "GET":
        # The principal accepts in the browser: after state["browser_accepts_after"] checks of an
        # invitee whose invitation is open, the invitation becomes a collaborator
        invited = [i for i in r.get("invitations", []) if i["invitee"] == cm.group(1)]
        if invited and state.get("browser_accepts_after") is not None:
            state["browser_accepts_after"] -= 1
            if state["browser_accepts_after"] <= 0:
                r["invitations"].remove(invited[0])
                r.setdefault("collaborators", []).append(cm.group(1))
        raise Answer(204 if cm.group(1) in r.get("collaborators", []) else 404)
    if cm and method == "PUT":
        if login != r["owner"]:
            raise Answer(403, {"message": "Forbidden"})
        invitee = cm.group(1)
        if invitee in r.get("collaborators", []):
            raise Answer(204)
        state["next_id"] += 1
        inv = {"id": state["next_id"], "invitee": invitee}
        r.setdefault("invitations", []).append(inv)
        raise Answer(201, {"id": inv["id"], "invitee": {"login": invitee, "id": user(state, invitee)["id"]}})
    if rest == "/invitations" and method == "GET":
        raise Answer(
            200,
            [
                {"id": i["id"], "invitee": {"login": i["invitee"], "id": user(state, i["invitee"])["id"]}}
                for i in r.get("invitations", [])
            ],
        )
    if rest == "/interaction-limits" and method == "GET":
        need(state, token, "administration", "read")
        raise Answer(200, r.get("limit") or {})
    if rest == "/actions/secrets" and method == "GET":
        need(state, token, "secrets", "read")
        raise Answer(200, {"total_count": 0, "secrets": []})
    if rest == "/hooks" and method == "GET":
        need(state, token, "repository_hooks", "read")
        raise Answer(200, [])
    if rest in ("/issues", "/pulls") and method == "POST":
        need(state, token, rest[1:].replace("pulls", "pull_requests"), "write")
        if rest == "/issues" and not r.get("has_issues"):
            raise Answer(410, {"message": "Issues are disabled for this repo"})
        if rest == "/issues" and fields.get("title") or rest == "/pulls" and fields.get("head"):
            raise Answer(500, {"message": "the stand-in makes no issue or pull request"})
        raise Answer(422, {"message": "Invalid request."})
    if rest == "/interaction-limits" and method == "PUT":
        if state.get("account_limit"):
            raise Answer(409, {"message": "Interaction limits are already set at the user level"})
        r["limit"] = {
            "limit": fields.get("limit"),
            "origin": "repository",
            "expires_at": state["limit_expires"],
        }
        raise Answer(200, r["limit"])
    if rest.split("?", 1)[0] == "/labels" and method == "GET":
        raise Answer(200, [{"name": n} for n in r.get("labels", [])])
    lm = re.fullmatch(r"/labels/([^/]+)", rest)
    if lm and method == "GET":
        if lm.group(1) in r.get("labels", []):
            raise Answer(200, {"name": lm.group(1)})
        raise Answer(404, {"message": "Not Found"})
    if rest == "/labels" and method == "POST":
        if fields.get("name") in r.get("labels", []):
            raise Answer(422, {"message": "Validation Failed"})
        r.setdefault("labels", []).append(fields.get("name"))
        raise Answer(201, {"name": fields.get("name")})
    raise Answer(404, {"message": "Not Found"})


def gh(state, args):
    if args == ["--version"]:  # as gh prints it; Debian's package adds its own words in the brackets
        print(
            f"gh version {state.get('gh_version', '2.107.0 (2026-12-10)')}\nhttps://github.com/cli/cli/releases/latest"
        )
        return 0
    if args[:2] == ["auth", "login"] and "--with-token" not in args:
        folder = os.environ["GH_CONFIG_DIR"]
        login = state["browser_login"]
        with open(os.path.join(folder, "hosts.yml"), "w") as f:
            f.write(
                f"github.com:\n    user: {login}\n    oauth_token: {state['admin_token']}\n    git_protocol: https\n"
            )
        os.chmod(os.path.join(folder, "hosts.yml"), 0o600)
        print("! First copy your one-time code: ABCD-1234", file=sys.stderr)
        print(f"✓ Logged in as {login}", file=sys.stderr)
        return 0
    if args[:2] == ["auth", "logout"]:
        path = os.path.join(os.environ["GH_CONFIG_DIR"], "hosts.yml")
        if os.path.exists(path):
            os.unlink(path)
        return 0
    if args[:2] == ["auth", "status"]:
        login, _ = gh_identity(state)
        if not login:
            print("You are not logged into any GitHub hosts.", file=sys.stderr)
            return 1
        print(
            f"github.com\n  ✓ Logged in to github.com account {login} (hosts.yml)\n"
            f"  - Token: gho_************************************\n"
            f"  - Token scopes: 'gist', 'read:org', 'repo'"
        )
        return 0
    if args[:1] == ["api"]:
        rest = args[1:]
        include = method = None
        fields, path, hostname = {}, None, None
        i = 0
        while i < len(rest):
            a = rest[i]
            if a == "-i":
                include = True
            elif a in ("-X", "--method"):
                method = rest[i + 1]
                i += 1
            elif a in ("-f", "-F", "--raw-field", "--field"):
                k, _, v = rest[i + 1].partition("=")
                fields[k] = v
                i += 1
            elif a == "--hostname":
                hostname = rest[i + 1]
                i += 1
            elif a.startswith("-"):
                print(f"fake gh: unknown flag {a}", file=sys.stderr)
                return 2
            else:
                path = a
            i += 1
        if method is None:
            method = "POST" if fields else "GET"
        login, token = gh_identity(state)
        principal = not os.environ.get("GH_TOKEN") and not os.environ.get("GH_CONFIG_DIR")
        if principal and login is None:  # as gh 2.46.0 without a login: no answer, exit 4
            print("To get started with GitHub CLI, please run:  gh auth login", file=sys.stderr)
            return 4
        for r in state["repos"].values():
            if r.get("pending"):
                r["pending"] -= 1
        # The host, as gh 2.46.0 picks it: --hostname, else GH_HOST, else the one host a gh configuration
        # names (principal_gh_host, your own gh's), else github.com. Another host knows another account.
        host = (
            hostname
            or os.environ.get("GH_HOST")
            or (state.get("principal_gh_host") if not os.environ.get("GH_CONFIG_DIR") else None)
            or "github.com"
        )
        try:
            if host != "github.com":
                raise (
                    Answer(200, {"login": "someone-else", "id": 999})
                    if path == "user"
                    else Answer(404, {"message": "Not Found"})
                )
            if principal and state.get("principal_gh_status"):  # GitHub fails for your own gh
                raise Answer(state["principal_gh_status"], {"message": "Server Error"})
            api(state, login, token, method, path, fields)
        except Answer as a:
            save(state)
            body = "" if a.body is None else json.dumps(a.body)
            if include:
                head = f"HTTP/2.0 {a.status} X\r\n" + "".join(f"{k}: {v}\r\n" for k, v in a.headers.items())
                sys.stdout.write(head + "\r\n" + body)
            elif a.status < 300:
                sys.stdout.write(body)
            if a.status >= 300:
                if not include:
                    sys.stdout.write(body)
                print(f"gh: {(a.body or {}).get('message', 'error')} (HTTP {a.status})", file=sys.stderr)
                return 1
            return 0
    print(f"fake gh: not handled: {args}", file=sys.stderr)
    return 2


# --- devvm and git ------------------------------------------------------------------------------


def devvm(state, args, stdin):
    if args == ["ls", "-a"]:  # devvm checks its own prerequisites first; state["devvm_missing"]: its hints
        if state.get("devvm_missing"):
            for line in state["devvm_missing"]:
                print(line, file=sys.stderr)
            return 1
        if state.get("devvm_without_backends"):  # a devvm before Werkstatt's change containers
            print("  VM                           STATE      IP               USED  SNAPSHOTS")
        else:
            print("  VM                           BACKEND  STATE      IP               USED  SNAPSHOTS")
        for name in sorted(state.get("vms", {})):  # one row per machine, as devvm prints them
            print(f"  {name:<28} libvirt  {state['vms'][name].get('state', 'running'):<10} 192.0.2.9  1G")
        if state.get("devvm_ls_notes"):  # ls's notes below the table go to stdout
            for line in state["devvm_ls_notes"]:
                print(line)
        if (
            "devvm_ls_fails" in state
        ):  # a backend that did not answer: the table, then its words (if any), exit 1
            for line in state["devvm_ls_fails"]:
                print(line, file=sys.stderr)
            return 1
        return 0
    if args[:1] == ["images"] and len(args) == 2:  # devvm's check of a SPEC (change distros), as it answers
        if args[1] in ("debian:13", "ubuntu:24.04", "rocky:9") or "://" in args[1]:
            print(f"{args[1]}: family x, https://example.org/x.qcow2, sha256 {'0' * 64}")
            return 0
        print(
            f"Unknown image {args[1]}; the short names are: debian:13 ubuntu:24.04 rocky:9", file=sys.stderr
        )
        print(
            "or name a cloud image by URL: https://…qcow2#sha256=HEX&family=debian|ubuntu|el[&osinfo=ID]",
            file=sys.stderr,
        )
        return 1
    if args[:1] != ["-n"] or len(args) < 3:
        print(f"fake devvm: not handled: {args}", file=sys.stderr)
        return 2
    vm, cmd, rest = args[1], args[2], args[3:]
    vms = state.setdefault("vms", {})
    if cmd == "status":
        if vm not in vms:
            print(f"No VM {vm}", file=sys.stderr)
            return 1
        print(
            f"VM:         {vm}\nState:      running\nWorkspace:  ~/x, cloned in the VM from {vms[vm]['remote']}"
        )
        for url in vms[vm].get("added", []):  # as devvm's add-work lists them (w2, D4)
            name = re.split(r"[/:]", url)[-1].removesuffix(".git")
            print(f"Added:      ~/{name}, cloned in the VM from {url}")
        print(
            f"Definition: .devvm/ of {vms[vm]['remote']} at commit {'0' * 40}\n"
            f"            stored in /pool/{vm}.definition"
        )
        e = vms[vm].get("enrolment")
        if e:
            print(
                f"Enrolment:  {e['script']} of {e['remote']} at commit {e['commit']}\n"
                f"            parameters {e['params']}, used by setup-dev without options"
            )
        return 0
    if cmd == "create":
        if state.get("devvm_create_status"):
            return state["devvm_create_status"]
        vms[vm] = {"remote": rest[rest.index("--from") + 1], "create_args": rest}
        save(state)
        print(f"{vm} is ready")
        return 0
    if cmd == "add-work":
        if state.get("add_work_status"):
            return state["add_work_status"]
        vms[vm].setdefault("added", []).append(rest[0])
        save(state)
        print(f"Cloned {rest[0]}")
        return 0
    if cmd == "setup-dev":
        swap = state.get(
            "swap_token_file"
        )  # [path, "file" or a link's target]: put there during the enrolment
        if swap:
            new = swap[0] + ".new"  # made while the old file exists, so that it gets another inode
            if swap[1] == "file":
                with open(new, "w") as f:
                    f.write("another file\n")
            else:
                os.symlink(swap[1], new)
            os.replace(new, swap[0])
        vms[vm]["enrolled"] = rest
        e = vms[vm].setdefault("enrolment", {})
        for key in ("remote", "commit", "script", "params"):
            if f"--enrol-{key}" in rest:
                e[key] = rest[rest.index(f"--enrol-{key}") + 1]
        params = e.get("params")
        if params:  # what reached the enrolment
            with open(params) as f:
                vms[vm]["params_text"] = f.read()
        save(state)
        print("enrolment ran")
        return state.get("enrol_status", 0)
    if cmd == "destroy":
        if vm not in vms:
            print(f"No VM {vm}, see: devvm ls", file=sys.stderr)
            return 1
        del vms[vm]
        save(state)
        print(f"Removed {vm}")
        return 0
    if cmd == "ssh":
        command = " ".join(rest)
        if vms.get(vm, {}).get("state") == "shut off":  # as devvm's require_ip says it
            print(f"{vm} is shut off, see /var/log/libvirt/qemu/{vm}.log", file=sys.stderr)
            return 1
        if command == "gh api --hostname github.com -i user":  # the machine's gh, with its token
            token = vms[vm].get("gh_token")
            if not token:  # as gh without a login: no answer, exit 4
                print("To get started with GitHub CLI, please run:  gh auth login", file=sys.stderr)
                return 4
            try:
                api(state, state["tokens"].get(token, {}).get("login"), token, "GET", "user", {})
            except Answer as a:
                head = f"HTTP/2.0 {a.status} X\r\n" + "".join(f"{k}: {v}\r\n" for k, v in a.headers.items())
                sys.stdout.write(head + "\r\n" + json.dumps(a.body))
                return 0 if a.status < 300 else 1
        if "gh auth login" in command:
            vms[vm]["gh_token"] = stdin.strip()
            save(state)
            sys.stdout.write(state.get("token_in_output", ""))
            return 0
        m = re.fullmatch(r"gh api repos/([^ ]+) --jq \.permissions\.push", command)
        if m:  # the machine's answer about its token, as data
            if state.get("machine_says"):
                print(state["machine_says"])
                return 0
            reach = state["tokens"].get(vms[vm].get("gh_token"), {}).get("repos", [])
            print("true" if m.group(1).lower() in [r.lower() for r in reach] else "false")
            return 0
        if command == "werkstatt-done":
            for line in state.get(
                "done_lines",
                ["passed  a push to upstream is refused", "passed  a push to the fork is allowed"],
            ):
                print(line)
            return state.get("done_status", 0)
    print(f"fake devvm: not handled: {args}", file=sys.stderr)
    return 2


def git(state, args):
    while args[:1] == ["-c"]:
        args = args[2:]
    if args == ["--version"]:
        print(f"git version {state.get('git_version', '2.47.3')}")
        return 0
    if args[:1] == ["ls-remote"]:
        pats = [a for a in args[1:] if a.startswith("refs/")]
        url = next(a for a in args[1:] if a.startswith("https://"))
        if url not in state.get("remotes", {}):  # as git 2.47 for a repository GitHub does not serve
            print(
                "fatal: could not read Username for 'https://github.com': terminal prompts disabled",
                file=sys.stderr,
            )
            return 128
        for ref, oid in state["remotes"][url].items():
            if not pats or ref in pats:
                print(f"{oid}\t{ref}")
        return 0
    print(f"fake git: not handled: {args}", file=sys.stderr)
    return 2


def curl(state, args):
    """GitHub's public answer for https://api.github.com/users/LOGIN, as werkstatt asks curl for it: the
    body, a newline and the status (-w). state["curl_status"] makes curl fail as without a network."""
    if state.get("curl_status"):
        print("curl: (6) Could not resolve host: api.github.com", file=sys.stderr)
        return state["curl_status"]
    m = re.fullmatch(r"https://api\.github\.com/users/([^/?#]+)", args[-1])
    if not m or args[:1] != ["-q"]:
        print(f"fake curl: not handled: {args}", file=sys.stderr)
        return 2
    a = public_user(state, m.group(1))
    sys.stdout.write(json.dumps(a.body) + f"\n{a.status}")
    return 0


def podman(state, args):
    """The container tool of werkstatt disponent: state["podman"] holds whether the Disponent's container
    runs and what its status report says; state["podman_build_status"] and ["podman_run_status"] make a
    build or a run fail."""
    if args == ["ps", "-q"]:  # werkstatt create's check of --backend podman
        return container_tool(state, "podman")
    p = state.setdefault("podman", {})
    name = "werkstatt-disponent"
    if args[:1] == ["build"]:
        if state.get("podman_build_status"):
            print("Error: building at STEP 3: exit status 1", file=sys.stderr)
            return state["podman_build_status"]
        p["built"] = p.get("built", 0) + 1
        save(state)
        print("Successfully tagged localhost/werkstatt-disponent:latest")
        return 0
    if args[:1] == ["ps"]:
        if p.get("running"):
            print(name)
        return 0
    if args[:1] == ["run"] and "--entrypoint" in args:  # the start log read from the volume
        for line in p.get("start_log", []):
            print(line)
        return 0
    if args[:1] == ["run"]:
        if p.get("running"):
            print(f'Error: the container name "{name}" is already in use', file=sys.stderr)
            return 125
        if state.get("podman_run_status"):
            print("Error: crun: cannot start", file=sys.stderr)
            return state["podman_run_status"]
        p["running"] = not p.get("stops_at_once")
        save(state)
        print("0123456789abcdef" * 4)
        return 0
    if args[:1] == ["stop"]:
        if not p.get("running"):
            print(f'Error: no container with name or ID "{name}" found', file=sys.stderr)
            return 125
        p["running"] = False
        save(state)
        print(name)
        return 0
    if args[:1] == ["exec"]:
        if not p.get("running"):
            print(f'Error: no container with name or ID "{name}" found', file=sys.stderr)
            return 125
        if args[-1] == "--screen":  # one answer per call; the last one stays
            screens = p.get("screen", ["Session screen: at its prompt, no error seen."])
            print(screens.pop(0) if len(screens) > 1 else screens[0])
            p["screen"] = screens
            save(state)
            return 0
        if args[-1] == "--status":
            for line in p.get(
                "status_lines",
                [
                    "Claude credential: the Claude token",
                    "Full login: none (no /home/disponent/.claude/.credentials.json)",
                ],
            ):
                print(line)
            return 0
        if args[-5:] == ["-f", "/dev/null", "attach", "-t", "disponent"]:
            print("[detached (from session disponent)]")
            return 0
    print(f"fake podman: not handled: {args}", file=sys.stderr)
    return 2


def container_tool(state, tool):
    """podman or docker ps -q: state["tool_fails"][tool] = [status, words] makes it fail with those."""
    fails = state.get("tool_fails", {}).get(tool)
    if fails:
        print(fails[1], file=sys.stderr)
        return fails[0]
    return 0


def docker(state, args):
    if args == ["ps", "-q"]:
        return container_tool(state, "docker")
    print(f"fake docker: not handled: {args}", file=sys.stderr)
    return 2


def main():
    name, args = sys.argv[1], sys.argv[2:]
    # Standard input is read only where the command takes it: the token sent into a machine
    stdin = sys.stdin.read() if name == "devvm" and args[2:3] == ["ssh"] else ""
    record(name, args, stdin)
    state = load()
    status = {
        "gh": lambda: gh(state, args),
        "devvm": lambda: devvm(state, args, stdin),
        "git": lambda: git(state, args),
        "curl": lambda: curl(state, args),
        "podman": lambda: podman(state, args),
        "docker": lambda: docker(state, args),
    }[name]()
    sys.exit(status)


if __name__ == "__main__":
    main()
