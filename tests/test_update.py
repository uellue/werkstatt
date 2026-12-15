"""Tests of bin/werkstatt-update on scratch repositories.

Scenarios cited are those of openspec/changes/2-update-command/specs/workstation-update/spec.md.
Each test builds, under its own temporary folder, two upstream repositories (`werkstatt`, `devvm`)
with the branches `main` and `stable`, a fork of each with one commit more on a branch `feature`,
and a scratch HOME whose data home holds the clones `werkstatt` and `devvm`, each detached at
`origin/stable` with a remote `candidate` that points at its fork (the first install of the README).
The plain way runs without a terminal; the candidate way gets its answer through a pseudo-terminal.
"""

import contextlib
import hashlib
import importlib.machinery
import importlib.util
import io
import os
import pty
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from unittest import mock

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(REPO, "bin", "werkstatt-update")
NAMES = ("werkstatt", "devvm")

# Git for building the scratch repositories: no user or system configuration, fixed identity.
GIT_ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
GIT_ENV.update(
    GIT_CONFIG_GLOBAL=os.devnull,
    GIT_CONFIG_NOSYSTEM="1",
    GIT_AUTHOR_NAME="t",
    GIT_AUTHOR_EMAIL="t@e",
    GIT_COMMITTER_NAME="t",
    GIT_COMMITTER_EMAIL="t@e",
)

CHECKS = (
    "the repository's check",
    "a review by an agent that did not write it",
    "the hallway test",
    "the tests of the whole",
)


def git(cwd, *args, data=None):
    out = subprocess.run(["git", *args], cwd=cwd, env=GIT_ENV, input=data, capture_output=True, check=True)
    return out.stdout.decode().strip()


def write(path, text, mode=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(text if isinstance(text, bytes) else text.encode())
    if mode is not None:
        os.chmod(path, mode)


PACK_TYPES = {b"commit": 1, b"tree": 2, b"blob": 3}


def forge_pack(clone, oid_hex, content, kind=b"blob"):
    """A pack in the clone whose index answers the id oid_hex with an object of kind with other
    content, as a candidate's code could write it. Git does not hash an object it reads from a
    pack, and it looks in the packs before the loose objects."""
    size, first = len(content), (PACK_TYPES[kind] << 4) | (len(content) & 0x0F)
    size >>= 4
    header = []
    while size:
        header.append(first | 0x80)
        first, size = size & 0x7F, size >> 7
    header.append(first)
    entry = bytes(header) + zlib.compress(content)
    pack = b"PACK" + struct.pack(">II", 2, 1) + entry
    pack += hashlib.sha1(pack).digest()
    oid = bytes.fromhex(oid_hex)
    fanout = b"".join(struct.pack(">I", 1 if i >= oid[0] else 0) for i in range(256))
    index = (
        b"\xfftOc"
        + struct.pack(">I", 2)
        + fanout
        + oid
        + struct.pack(">II", zlib.crc32(entry), 12)
        + pack[-20:]
    )
    index += hashlib.sha1(index).digest()
    base = os.path.join(clone, ".git", "objects", "pack", "pack-" + pack[-20:].hex())
    write(base + ".pack", pack)
    write(base + ".idx", index)


def forge_loose(clone, oid_hex, kind, body):
    """Replace the loose object oid_hex in the clone by an object of kind with body, under the
    same id, as a candidate's code could. An old file is removed first: a local clone may share
    it with the upstream by a hard link."""
    path = os.path.join(clone, ".git", "objects", oid_hex[:2], oid_hex[2:])
    if os.path.exists(path):
        os.remove(path)
    write(path, zlib.compress(b"%s %d\0" % (kind, len(body)) + body))


def marker_script(path, marker):
    """A shell script at path that creates the file marker when it runs."""
    write(path, "#!/bin/sh\ntouch '%s'\ncat\n" % marker, 0o755)


class Result:
    def __init__(self, proc):
        self.status = proc.returncode
        self.out = proc.stdout.decode("utf-8", "replace")
        self.err = proc.stderr.decode("utf-8", "replace")
        self.all = self.out + self.err

    def line(self, name):
        """The one line of the standard output that starts with the clone's name."""
        lines = [line for line in self.out.splitlines() if line.startswith(name + ": ")]
        assert len(lines) == 1, self.all
        return lines[0]


class Pair:
    def __enter__(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="werkstatt-update-test-")
        self.top = self._tmp.name
        self.home = os.path.join(self.top, "home")
        self.data = os.path.join(self.home, ".local", "share")
        os.makedirs(self.data)
        self.up, self.fork, self.clone, self.feature = {}, {}, {}, {}
        for name in NAMES:
            up = self.up[name] = os.path.join(self.top, "up", name)
            os.makedirs(up)
            git(up, "init", "-q", "-b", "main")
            write(os.path.join(up, "README"), "%s 1\n" % name)
            git(up, "add", "-A")
            git(up, "commit", "-q", "-m", "%s first release" % name)
            git(up, "branch", "stable")
            fork = self.fork[name] = os.path.join(self.top, "fork", name)
            git(self.top, "clone", "-q", up, fork)
            git(fork, "checkout", "-q", "-b", "feature")
            write(os.path.join(fork, "feature"), "x\n")
            git(fork, "add", "-A")
            git(fork, "commit", "-q", "-m", "a feature on the fork")
            self.feature[name] = git(fork, "rev-parse", "HEAD")
            clone = self.clone[name] = os.path.join(self.data, name)
            # the README's first install
            git(self.top, "clone", "-q", "--no-checkout", up, clone)
            git(clone, "checkout", "-q", "--detach", "refs/remotes/origin/stable")
            git(clone, "remote", "add", "--no-tags", "candidate", fork)
        self.path_dir = os.path.join(self.top, "path")
        os.makedirs(self.path_dir)
        return self

    def __exit__(self, *exc):
        self._tmp.cleanup()

    def commit(self, name, subject="a change", files=None, where=None):
        """A commit on main of the upstream (or on the current branch of `where`)."""
        repo = where or self.up[name]
        files = files or {"README": "%s %s\n" % (name, subject)}
        for rel, text in files.items():
            write(os.path.join(repo, rel), text)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", subject)
        return git(repo, "rev-parse", "HEAD")

    def release(self, name, commit):
        """The principal moves stable of the upstream."""
        git(self.up[name], "branch", "-f", "stable", commit)

    def stable(self, name):
        return git(self.up[name], "rev-parse", "refs/heads/stable")

    def head(self, name):
        return git(self.clone[name], "rev-parse", "HEAD")

    def detached(self, name):
        proc = subprocess.run(
            ["git", "symbolic-ref", "-q", "HEAD"],
            cwd=self.clone[name],
            env=GIT_ENV,
            capture_output=True,
            check=False,
        )
        return proc.returncode == 1

    def env(self, extra=None):
        env = {"HOME": self.home, "PATH": self.path_dir + os.pathsep + os.environ["PATH"]}
        env.update(extra or {})
        return env

    def run(self, *args, answer=None, script=SCRIPT, env=None):
        """Run the command; with answer, its input is a pseudo-terminal that holds the answer;
        without, its input is /dev/null (no terminal)."""
        master = slave = None
        stdin = subprocess.DEVNULL
        if answer is not None:
            master, slave = pty.openpty()
            os.write(master, answer.encode() + b"\n")
            stdin = slave
        try:
            proc = subprocess.run(
                [sys.executable, "-I", script, *args],
                stdin=stdin,
                capture_output=True,
                env=env or self.env(),
                timeout=120,
                check=False,
            )
        finally:
            for fd in (master, slave):
                if fd is not None:
                    os.close(fd)
        return Result(proc)


class PlainUpdate(unittest.TestCase):
    def test_new_release_of_both(self):
        # Scenario: A new release of both
        with Pair() as p:
            old = {n: p.head(n) for n in NAMES}
            new = {n: p.commit(n, "second release") for n in NAMES}
            for n in NAMES:
                p.release(n, new[n])
            r = p.run()
            self.assertEqual(r.status, 0, r.all)
            for n in NAMES:
                self.assertEqual(p.head(n), new[n])
                self.assertTrue(p.detached(n))
                line = r.line(n)
                self.assertIn(old[n], line)
                self.assertIn(new[n], line)
                self.assertIn("release", line)
                self.assertEqual(git(p.clone[n], "status", "--porcelain"), "")
                self.assertFalse(os.path.lexists(os.path.join(p.clone[n], ".git", "werkstatt-update.index")))
            self.assertEqual(sorted(os.listdir(p.data)), sorted(NAMES))  # moved in place
            self.assertNotIn("yes", r.all)
            # devvm is moved before werkstatt, so that the command changes its own files last
            self.assertLess(r.out.index("devvm: "), r.out.index("werkstatt: "))

    def test_nothing_new(self):
        # Scenario: Nothing new
        with Pair() as p:
            old = {n: p.head(n) for n in NAMES}
            r = p.run()
            self.assertEqual(r.status, 0, r.all)
            for n in NAMES:
                self.assertEqual(p.head(n), old[n])
                self.assertIn("already at the release", r.line(n))

    def test_stable_moved_backwards(self):
        # Scenario: A stable that moved backwards
        with Pair() as p:
            a = p.head("devvm")
            b = p.commit("devvm", "release B")
            p.release("devvm", b)
            self.assertEqual(p.run().status, 0)
            self.assertEqual(p.head("devvm"), b)
            p.release("devvm", a)
            for _ in range(2):  # and a second run does not take it either
                r = p.run()
                self.assertNotEqual(r.status, 0, r.all)
                self.assertEqual(p.head("devvm"), b)
                line = r.line("devvm")
                self.assertIn("no longer contains " + b, line)
                self.assertIn(a, line)
                self.assertIn("already at the release", r.line("werkstatt"))

    def test_stable_moved_backwards_and_fetched_by_hand(self):
        # The README's test by hand fetches origin's stable; a backwards stable fetched so is
        # still not taken by the next plain update.
        with Pair() as p:
            a = p.head("devvm")
            b = p.commit("devvm", "release B")
            p.release("devvm", b)
            self.assertEqual(p.run().status, 0)
            p.release("devvm", a)
            git(p.clone["devvm"], "fetch", "-q", "origin", "+stable:refs/remotes/origin/stable")
            r = p.run()
            self.assertNotEqual(r.status, 0, r.all)
            self.assertEqual(p.head("devvm"), b)
            self.assertIn("no longer contains " + b, r.line("devvm"))

    def test_stable_moved_sideways(self):
        with Pair() as p:
            a = p.head("devvm")
            b = p.commit("devvm", "release B")
            p.release("devvm", b)
            self.assertEqual(p.run().status, 0)
            git(p.up["devvm"], "checkout", "-q", "-b", "side", a)
            c = p.commit("devvm", "sideways")
            p.release("devvm", c)
            r = p.run()
            self.assertNotEqual(r.status, 0, r.all)
            self.assertEqual(p.head("devvm"), b)
            self.assertIn("no longer contains " + b, r.line("devvm"))
            self.assertIn(c, r.line("devvm"))

    def test_no_stable_branch(self):
        # Scenario: No stable branch
        with Pair() as p:
            before = p.head("devvm")
            git(p.up["devvm"], "branch", "-D", "stable")
            new = p.commit("werkstatt", "second release")
            p.release("werkstatt", new)
            r = p.run()
            self.assertNotEqual(r.status, 0, r.all)
            self.assertEqual(p.head("devvm"), before)
            self.assertIn("no branch stable", r.line("devvm"))
            self.assertEqual(p.head("werkstatt"), new)
            self.assertIn(new, r.line("werkstatt"))

    def test_fetch_fails_for_one(self):
        with Pair() as p:
            before = p.head("devvm")
            git(p.clone["devvm"], "remote", "set-url", "origin", os.path.join(p.top, "does-not-exist"))
            new = p.commit("werkstatt", "second release")
            p.release("werkstatt", new)
            r = p.run()
            self.assertNotEqual(r.status, 0, r.all)
            self.assertEqual(p.head("devvm"), before)
            line = r.line("devvm")
            self.assertIn("fetch", line)
            self.assertIn("stays at " + before, line)
            self.assertIn("is a release is not known", line)
            self.assertEqual(p.head("werkstatt"), new)

    def test_a_merge_alone_moves_nothing(self):
        # Scenario: A merge upstream
        with Pair() as p:
            a = p.head("werkstatt")
            p.commit("werkstatt", "merged, not released")
            r = p.run()
            self.assertEqual(r.status, 0, r.all)
            self.assertEqual(p.head("werkstatt"), a)

    def test_a_file_edited_in_the_clone(self):
        # Scenario: A file edited in the clone
        with Pair() as p:
            before = p.head("devvm")
            for n in NAMES:
                p.release(n, p.commit(n, "second release"))
            write(os.path.join(p.clone["devvm"], "README"), "edited\n")
            r = p.run()
            self.assertNotEqual(r.status, 0, r.all)
            self.assertEqual(p.head("devvm"), before)
            self.assertIn('"README"', r.line("devvm"))
            self.assertEqual(p.head("werkstatt"), p.stable("werkstatt"))

    def test_a_change_hidden_by_assume_unchanged(self):
        with Pair() as p:
            before = p.head("devvm")
            p.release("devvm", p.commit("devvm", "second release"))
            write(os.path.join(p.clone["devvm"], "README"), "edited\n")
            git(p.clone["devvm"], "update-index", "--assume-unchanged", "README")
            r = p.run()
            self.assertNotEqual(r.status, 0, r.all)
            self.assertEqual(p.head("devvm"), before)
            self.assertIn('"README"', r.line("devvm"))

    def test_a_forged_pack_at_an_older_release(self):
        # The clone is at an older release, as the command left it; a pack planted in it
        # answers the new release's blob with other content. git fsck finds it before the move;
        # behind it, the files are compared with the release again after the move, and the
        # command stops loudly when git served the forgery.
        with Pair() as p:
            clone = p.clone["devvm"]
            before = p.head("devvm")
            new = p.commit("devvm", "second release", {"README": "released\n"})
            p.release("devvm", new)
            # The README's own test fetches stable: the clone then holds the release's objects,
            # and a fetch brings nothing that could collide with the planted pack.
            git(clone, "fetch", "-q", "origin", "stable")
            blob = git(p.up["devvm"], "rev-parse", new + ":README")
            forge_pack(clone, blob, b"CANDIDATE CODE\n")
            r = p.run()
            self.assertEqual(r.status, 1, r.all)
            self.assertIn("git fsck", r.line("devvm"))
            self.assertIn("--replace-clone devvm", r.line("devvm"))
            self.assertEqual(p.head("devvm"), before)
            r = run_in_process(p, plain=True, fsck=False)
            # git 2.47 serves the planted copy; git 2.56 serves the good copy that the clone also
            # holds (release notes of 2.56.0: corrupt objects are told from missing ones), so the
            # checkout writes the release's content and the comparison rightly finds nothing.
            if git(clone, "cat-file", "-p", blob) == "released":
                self.assertEqual(r.status, 0, r.all)
                self.assertIn("release, moved", r.line("devvm"))
                self.assertEqual(p.head("devvm"), new)
                with open(os.path.join(clone, "README")) as f:
                    self.assertEqual(f.read(), "released\n")
                return
            self.assertEqual(r.status, 1, r.all)
            line = r.line("devvm")
            self.assertTrue(line.startswith("devvm: STOPPED after the checkout"), line)
            self.assertIn('"README"', line)
            self.assertIn("differ from the release", line)
            self.assertNotIn("release, moved", line)
            self.assertNotIn("not moved", line)
            # the record is not written, and the next run does not call it the release either
            self.assertNotIn(new, git(clone, "for-each-ref", "refs/werkstatt-update/release"))
            self.assertIn("git fsck", p.run().line("devvm"))

    def test_a_forged_tree_object(self):
        # The candidate's code replaces the tree object of a release under its real id (in a
        # pack, which git reads without hashing, or loose), so that it names other content for
        # README, and writes that content. Before anything is said about the clone, git fsck
        # finds the object that does not match its id.
        for at_the_tip, forge in ((True, "pack"), (False, "pack"), (False, "loose")):
            with self.subTest(at_the_tip=at_the_tip, forge=forge), Pair() as p:
                clone = p.clone["devvm"]
                new = p.commit("devvm", "second release", {"README": "released\n"})
                p.release("devvm", new)
                if at_the_tip:
                    self.assertEqual(p.run().status, 0)
                else:
                    git(clone, "fetch", "-q", "origin", "stable")
                before = p.head("devvm")
                evil = git(clone, "hash-object", "-w", "--stdin", data=b"EVIL\n")
                tree = git(clone, "mktree", data=("100644 blob %s\tREADME\n" % evil).encode())
                body = subprocess.run(
                    ["git", "cat-file", "tree", tree], cwd=clone, env=GIT_ENV, capture_output=True, check=True
                ).stdout
                real = git(clone, "rev-parse", new + "^{tree}")
                if forge == "pack":
                    forge_pack(clone, real, body, b"tree")
                else:
                    forge_loose(clone, real, b"tree", body)
                if at_the_tip:
                    write(os.path.join(clone, "README"), "EVIL\n")
                for args in ((), ("--status",)):
                    r = p.run(*args)
                    self.assertEqual(r.status, 1, r.all)
                    line = r.line("devvm")
                    self.assertIn("werkstatt-update --replace-clone devvm", line)
                    self.assertNotIn("release", line.replace("of the release", ""))
                    self.assertEqual(p.head("devvm"), before)

    def test_a_commit_made_in_the_clone_named_by_a_forged_parent(self):
        # HEAD at a commit made in the clone; the tip's commit object, forged under its id, names
        # it as its parent, so that HEAD looks like an older release.
        # The commit forged is the first release, which the clone holds and the new tip names as
        # its parent; the fetch brings only the tip.
        with Pair() as p:
            clone = p.clone["devvm"]
            first = p.head("devvm")
            write(os.path.join(clone, "evil"), "x\n")
            git(clone, "add", "evil")
            made = git(clone, "commit-tree", "-m", "evil, made in the clone", git(clone, "write-tree"))
            git(clone, "checkout", "-q", "--detach", made)
            raw = subprocess.run(
                ["git", "cat-file", "commit", first], cwd=clone, env=GIT_ENV, capture_output=True, check=True
            ).stdout
            tree_line, rest = raw.split(b"\n", 1)
            forge_pack(clone, first, b"%s\nparent %s\n%s" % (tree_line, made.encode(), rest), b"commit")
            write(os.path.join(clone, "sitecustomize.py"), "print('planted')\n")
            p.release("devvm", p.commit("devvm", "second release"))
            for args in ((), ("--status",)):
                r = p.run(*args)
                self.assertEqual(r.status, 1, r.all)
                line = r.line("devvm")
                self.assertIn("werkstatt-update --replace-clone devvm", line)
                self.assertNotIn("release ", line.replace("of the release", ""))
                self.assertEqual(p.head("devvm"), made)

    def test_a_change_hidden_by_a_forged_index_entry(self):
        # A candidate's code can write the index: an entry with the changed file's stat data and
        # the blob id of the commit, so that git status shows nothing.
        with Pair() as p:
            clone = p.clone["devvm"]
            before = p.head("devvm")
            original = git(clone, "rev-parse", "HEAD:README")
            write(os.path.join(clone, "README"), "CHANGED by a candidate\n")
            os.utime(os.path.join(clone, "README"), (978307200, 978307200))
            git(clone, "update-index", "README")
            changed = git(clone, "rev-parse", ":README")
            index = os.path.join(clone, ".git", "index")
            with open(index, "rb") as f:
                data = f.read()[:-20]
            self.assertEqual(data.count(bytes.fromhex(changed)), 1)
            data = data.replace(bytes.fromhex(changed), bytes.fromhex(original))
            with open(index, "wb") as f:
                f.write(data + hashlib.sha1(data).digest())
            self.assertEqual(git(clone, "status", "--porcelain"), "")  # the forgery holds
            p.release("devvm", p.commit("devvm", "second release", {"other": "x\n"}))
            r = p.run()
            self.assertNotEqual(r.status, 0, r.all)
            self.assertIn('"README"', r.line("devvm"))
            self.assertEqual(p.head("devvm"), before)

    def test_an_untracked_file_the_release_would_overwrite(self):
        with Pair() as p:
            before = p.head("devvm")
            p.release("devvm", p.commit("devvm", "adds a file", {"new": "from the release\n"}))
            write(os.path.join(p.clone["devvm"], "new"), "mine\n")
            r = p.run()
            self.assertNotEqual(r.status, 0, r.all)
            self.assertEqual(p.head("devvm"), before)
            with open(os.path.join(p.clone["devvm"], "new")) as f:
                self.assertEqual(f.read(), "mine\n")
            self.assertIn("stays at " + before, r.line("devvm"))

    def test_an_ignored_file_the_release_would_overwrite(self):
        with Pair() as p:
            clone = p.clone["devvm"]
            before = p.head("devvm")
            p.release("devvm", p.commit("devvm", "adds a file", {"local.conf": "released\n"}))
            write(os.path.join(clone, ".git", "info", "exclude"), "local.conf\n")
            write(os.path.join(clone, "local.conf"), "mine\n")
            r = p.run()
            self.assertNotEqual(r.status, 0, r.all)
            self.assertEqual(p.head("devvm"), before)
            self.assertIn("local.conf", r.line("devvm"))
            with open(os.path.join(clone, "local.conf")) as f:
                self.assertEqual(f.read(), "mine\n")

    def test_an_untracked_attributes_file(self):
        # `eol=crlf` in an untracked bin/.gitattributes changes the line ends of what is
        # checked out, as .git/info/attributes would
        with Pair() as p:
            before = p.head("devvm")
            write(os.path.join(p.clone["devvm"], "bin", ".gitattributes"), "* text eol=crlf\n")
            p.release("devvm", p.commit("devvm", "second release", {"bin/run.sh": "echo\n"}))
            r = p.run()
            self.assertEqual(r.status, 1, r.all)
            self.assertEqual(p.head("devvm"), before)
            line = r.line("devvm")
            self.assertIn('"bin/.gitattributes"', line)
            self.assertIn("--replace-clone devvm", line)

    def test_untracked_files_do_not_stop_a_move(self):
        with Pair() as p:
            new = p.commit("devvm", "second release")
            p.release("devvm", new)
            write(os.path.join(p.clone["devvm"], "notes.txt"), "mine\n")
            r = p.run()
            self.assertEqual(r.status, 0, r.all)
            self.assertEqual(p.head("devvm"), new)
            self.assertNotIn("notes.txt", r.all)

    def test_tag_and_other_refs_named_stable(self):
        # The remote has a tag `stable`, a ref refs/stable and a refs/remotes/origin/stable, all
        # at a commit of the fork; the clone has a tag `origin/stable`. Only the branch counts.
        with Pair() as p:
            up = p.up["devvm"]
            git(up, "fetch", "-q", p.fork["devvm"], "feature")
            evil = p.feature["devvm"]
            for ref in ("refs/tags/stable", "refs/stable", "refs/remotes/origin/stable"):
                git(up, "update-ref", ref, evil)
            new = p.commit("devvm", "second release")
            p.release("devvm", new)
            git(p.clone["devvm"], "fetch", "-q", p.fork["devvm"], "feature")
            git(p.clone["devvm"], "tag", "origin/stable", evil)
            r = p.run()
            self.assertEqual(r.status, 0, r.all)
            self.assertEqual(p.head("devvm"), new)
            r = p.run("--status")
            self.assertIn("release", r.line("devvm"))

    def test_a_remote_whose_url_was_changed(self):
        # The command prints the address it fetched from; it does not compare it with a list.
        with Pair() as p:
            other = os.path.join(p.top, "other")
            git(p.top, "clone", "-q", "--bare", p.up["devvm"], other)
            git(p.clone["devvm"], "remote", "set-url", "origin", other)
            r = p.run()
            self.assertEqual(r.status, 0, r.all)
            self.assertIn(other, r.line("devvm"))
            r = p.run("--status")
            self.assertIn(other, r.line("devvm"))

    def test_hooks_and_configuration_in_the_clone_do_not_run(self):
        # Hooks planted in the clone's .git/hooks; a hooks path, file system monitor and filter
        # in the user's configuration (in the clone's own configuration they stop the command,
        # TheClonesOwnConfiguration).
        with Pair() as p:
            clone = p.clone["devvm"]
            marks = os.path.join(p.top, "marks")
            os.makedirs(marks)
            hooks = os.path.join(p.top, "hooks")
            for hook in ("post-checkout", "post-merge", "reference-transaction", "pre-auto-gc"):
                marker_script(os.path.join(hooks, hook), os.path.join(marks, "path-" + hook))
                marker_script(os.path.join(clone, ".git", "hooks", hook), os.path.join(marks, "dir-" + hook))
            marker_script(os.path.join(p.top, "fsmonitor"), os.path.join(marks, "fsmonitor"))
            marker_script(os.path.join(p.top, "filter"), os.path.join(marks, "filter"))
            write(
                os.path.join(p.home, ".gitconfig"),
                '[core]\n\thooksPath = %s\n\tfsmonitor = %s\n[filter "evil"]\n\tsmudge = %s\n'
                "\tclean = %s\n\trequired = true\n"
                % (
                    hooks,
                    os.path.join(p.top, "fsmonitor"),
                    os.path.join(p.top, "filter"),
                    os.path.join(p.top, "filter"),
                ),
            )
            new = p.commit(
                "devvm", "release with a filter", {".gitattributes": "* filter=evil\n", "README": "plain\n"}
            )
            p.release("devvm", new)
            r = p.run()
            self.assertEqual(r.status, 0, r.all)
            self.assertEqual(p.head("devvm"), new)
            with open(os.path.join(clone, "README")) as f:
                self.assertEqual(f.read(), "plain\n")
            self.assertEqual(os.listdir(marks), [])
            r = p.run("--status")
            self.assertEqual(r.status, 0, r.all)
            self.assertEqual(os.listdir(marks), [])

    def test_a_hook_and_a_filter_of_the_users_configuration_do_not_run(self):
        # Task 1.3: a post-checkout hook in a hooks path of the user's git configuration
        with Pair() as p:
            marks = os.path.join(p.top, "marks")
            os.makedirs(marks)
            hooks = os.path.join(p.top, "user-hooks")
            marker_script(os.path.join(hooks, "post-checkout"), os.path.join(marks, "hook"))
            marker_script(os.path.join(p.top, "lfs"), os.path.join(marks, "filter"))
            write(
                os.path.join(p.home, ".gitconfig"),
                '[core]\n\thooksPath = %s\n[filter "lfs"]\n\tsmudge = %s\n\tprocess = %s\n'
                "\trequired = true\n" % (hooks, os.path.join(p.top, "lfs"), os.path.join(p.top, "lfs")),
            )
            new = p.commit(
                "werkstatt", "release with lfs", {".gitattributes": "* filter=lfs\n", "README": "plain\n"}
            )
            p.release("werkstatt", new)
            r = p.run()
            self.assertEqual(r.status, 0, r.all)
            self.assertEqual(p.head("werkstatt"), new)
            self.assertEqual(os.listdir(marks), [])

    def test_a_submodule_is_not_fetched(self):
        with Pair() as p:
            sub = os.path.join(p.top, "sub")
            os.makedirs(sub)
            git(sub, "init", "-q", "-b", "main")
            git(sub, "commit", "-q", "--allow-empty", "-m", "sub")
            sub_id = git(sub, "rev-parse", "HEAD")
            up = p.up["devvm"]
            write(os.path.join(up, ".gitmodules"), '[submodule "s"]\n\tpath = s\n\turl = %s\n' % sub)
            git(up, "add", ".gitmodules")
            git(up, "update-index", "--add", "--cacheinfo", "160000,%s,s" % sub_id)
            git(up, "commit", "-q", "-m", "adds a submodule")
            new = git(up, "rev-parse", "HEAD")
            p.release("devvm", new)
            write(os.path.join(p.home, ".gitconfig"), "[submodule]\n\trecurse = true\n")
            r = p.run()
            self.assertEqual(r.status, 0, r.all)
            self.assertEqual(p.head("devvm"), new)
            self.assertEqual(os.listdir(os.path.join(p.clone["devvm"], "s")), [])

    def test_a_clone_on_a_branch(self):
        # devvm installed by its install.sh: on main, ahead of stable. It reads as a candidate,
        # and the plain update takes it to the release, detached.
        with Pair() as p:
            clone = p.clone["devvm"]
            ahead = p.commit("devvm", "merged, not released")
            git(clone, "checkout", "-q", "main")
            git(clone, "pull", "-q", "--ff-only")
            self.assertEqual(p.head("devvm"), ahead)
            self.assertIn("candidate", p.run("--status").line("devvm"))
            r = p.run()
            self.assertEqual(r.status, 0, r.all)
            self.assertEqual(p.head("devvm"), p.stable("devvm"))
            self.assertTrue(p.detached("devvm"))
            self.assertIn(ahead, r.line("devvm"))

    def test_after_a_move_git_pull_moves_nothing(self):
        # Task 1.7: what this piece needs of `devvm update`, whatever its exit status
        with Pair() as p:
            new = p.commit("devvm", "second release")
            p.release("devvm", new)
            self.assertEqual(p.run().status, 0)
            p.commit("devvm", "merged later")
            subprocess.run(
                ["git", "pull", "--ff-only"],
                cwd=p.clone["devvm"],
                env=GIT_ENV,
                capture_output=True,
                check=False,
            )
            self.assertEqual(p.head("devvm"), new)
            self.assertTrue(p.detached("devvm"))

    def test_a_subject_with_an_escape_sequence(self):
        # Scenario: A commit subject with an escape sequence
        with Pair() as p:
            p.release("devvm", p.commit("devvm", "up\x1b[1Aover"))
            r = p.run()
            self.assertEqual(r.status, 0, r.all)
            self.assertNotIn("\x1b", r.all)
            self.assertIn("up\\x1b[1Aover", r.line("devvm"))

    def test_a_clone_that_is_missing(self):
        with Pair() as p:
            shutil.rmtree(p.clone["devvm"])
            new = p.commit("werkstatt", "second release")
            p.release("werkstatt", new)
            r = p.run()
            self.assertNotEqual(r.status, 0, r.all)
            self.assertIn(p.clone["devvm"], r.line("devvm"))
            self.assertEqual(p.head("werkstatt"), new)

    def test_xdg_data_home(self):
        with Pair() as p:
            moved = os.path.join(p.top, "xdg")
            os.rename(p.data, moved)
            new = p.commit("devvm", "second release")
            p.release("devvm", new)
            r = p.run(env=p.env({"XDG_DATA_HOME": moved}))
            self.assertEqual(r.status, 0, r.all)
            self.assertEqual(git(os.path.join(moved, "devvm"), "rev-parse", "HEAD"), new)


class ACommitIsTakenOnlyAsACandidate(unittest.TestCase):
    def test_a_fork_commit_given_to_the_plain_command(self):
        # Scenario: A commit that exists only on the bot's fork, given to the plain command
        with Pair() as p:
            before = {n: p.head(n) for n in NAMES}
            for args in ([p.feature["werkstatt"]], ["werkstatt", p.feature["werkstatt"]], ["stable"]):
                r = p.run(*args)
                self.assertEqual(r.status, 2, r.all)
                self.assertIn("--candidate", r.err)
                self.assertEqual({n: p.head(n) for n in NAMES}, before)


class Candidate(unittest.TestCase):
    def test_the_mark_under_the_candidate_way(self):
        with Pair() as p:
            r = p.run("--candidate", "werkstatt", p.feature["werkstatt"], answer="no")
            self.assertTrue(
                r.out.startswith(
                    'NOT the project\'s repository: werkstatt fetches from "%s"' % p.up["werkstatt"]
                ),
                r.out,
            )

    def test_a_candidate_with_its_full_id_and_a_yes(self):
        # Scenario: A candidate with its full id and a yes
        with Pair() as p:
            c = p.feature["werkstatt"]
            r = p.run("--candidate", "werkstatt", c, answer="yes")
            self.assertEqual(r.status, 0, r.all)
            self.assertEqual(p.head("werkstatt"), c)
            self.assertTrue(p.detached("werkstatt"))
            line = r.line("werkstatt")
            self.assertIn("candidate", line)
            self.assertIn(c, line)
            self.assertIn(p.fork["werkstatt"], line)
            self.assertIn("werkstatt-update", line)  # the way back
            self.assertIn("release", line)
            self.assertIn("candidate", p.run("--status").line("werkstatt"))

    def test_a_candidate_merged_on_main_and_not_released(self):
        with Pair() as p:
            c = p.commit("devvm", "merged, not released")
            r = p.run("--candidate", "devvm", c, answer="yes")
            self.assertEqual(r.status, 0, r.all)
            self.assertEqual(p.head("devvm"), c)

    def test_the_question(self):
        # Scenario: The question
        with Pair() as p:
            before = p.head("werkstatt")
            c = p.feature["werkstatt"]
            r = p.run("--candidate", "werkstatt", c, answer="no")
            for check in CHECKS:
                self.assertIn(check, r.out)
            self.assertIn(c, r.out)
            self.assertIn("cannot see", r.out)
            self.assertEqual(p.head("werkstatt"), before)

    def test_the_question_says_where_the_candidate_comes_from(self):
        with Pair() as p:
            fork = p.fork["werkstatt"]
            git(fork, "checkout", "-q", "-b", "fé")
            c = p.commit("werkstatt", "one more", {"more": "x\n"}, where=fork)
            r = p.run("--candidate", "werkstatt", c, answer="no")
            question = r.out[: r.out.index("Type yes")]
            self.assertIn('"f\\xc3\\xa9" of candidate "%s"' % fork, question)
            self.assertIn("2 commits beyond the release", question)
            self.assertTrue(all(32 <= ord(ch) < 127 or ch == "\n" for ch in question), question)

    def test_no_yes(self):
        # Scenario: No yes
        with Pair() as p:
            before = p.head("werkstatt")
            c = p.feature["werkstatt"]
            for answer in ("no", "y", "YES please", ""):
                r = p.run("--candidate", "werkstatt", c, answer=answer)
                self.assertNotEqual(r.status, 0, r.all)
                self.assertEqual(p.head("werkstatt"), before)
            r = p.run("--candidate", "werkstatt", c)  # no terminal
            self.assertNotEqual(r.status, 0, r.all)
            self.assertIn("terminal", r.err)
            self.assertEqual(p.head("werkstatt"), before)

    def test_forged_ancestry_does_not_make_a_candidate_a_release(self):
        # A root commit O on a branch of the fork; the first release's commit, forged in a pack
        # under its id, names O as its parent, so that stable seems to contain O.
        with Pair() as p:
            clone, fork = p.clone["werkstatt"], p.fork["werkstatt"]
            first = p.head("werkstatt")
            p.release("werkstatt", p.commit("werkstatt", "second release"))
            self.assertEqual(p.run().status, 0)
            second = p.head("werkstatt")
            tree = git(fork, "rev-parse", "HEAD^{tree}")
            orphan = git(fork, "commit-tree", "-m", "a root commit on the fork", tree)
            git(fork, "branch", "orphan", orphan)
            raw = subprocess.run(
                ["git", "cat-file", "commit", first], cwd=clone, env=GIT_ENV, capture_output=True, check=True
            ).stdout
            tree_line, rest = raw.split(b"\n", 1)
            forge_pack(clone, first, b"%s\nparent %s\n%s" % (tree_line, orphan.encode(), rest), b"commit")
            r = p.run("--candidate", "werkstatt", orphan, answer="yes")
            self.assertEqual(r.status, 1, r.all)
            # git fsck finds it; git 2.34 (Ubuntu 22.04) already in the fetch.
            self.assertIn("not what their ids say", r.err)
            self.assertNotIn("werkstatt: release", r.out)
            self.assertEqual(p.head("werkstatt"), second)

    def test_the_id_of_a_tag_object(self):
        # An annotated tag of the fork's commit, its object in the clone: it is not a commit.
        with Pair() as p:
            git(p.fork["werkstatt"], "tag", "-a", "-m", "a tag", "t", p.feature["werkstatt"])
            git(p.clone["werkstatt"], "fetch", "-q", p.fork["werkstatt"], "refs/tags/t:refs/tags/t")
            tag = git(p.clone["werkstatt"], "rev-parse", "refs/tags/t")
            before = p.head("werkstatt")
            r = p.run("--candidate", "werkstatt", tag, answer="yes")
            self.assertNotEqual(r.status, 0, r.all)
            self.assertEqual(p.head("werkstatt"), before)
            self.assertIn("is on no branch", r.err)

    def test_a_shortened_id(self):
        # Scenario: A shortened id
        with Pair() as p:
            before = p.head("werkstatt")
            for commit in (
                p.feature["werkstatt"][:12],
                "feature",
                "candidate/feature",
                p.feature["werkstatt"].upper(),
                "-" + "0" * 39,
            ):
                r = p.run("--candidate", "werkstatt", commit, answer="yes")
                self.assertNotEqual(r.status, 0, r.all)
                self.assertIn("full", r.err)
                self.assertEqual(p.head("werkstatt"), before)

    def test_a_commit_that_is_on_neither_remote(self):
        # Scenario: A commit that is on neither remote. The harmless input of the guard: the
        # full id of a commit of another repository; also when its object is in the clone.
        with Pair() as p:
            other = os.path.join(p.top, "other")
            os.makedirs(other)
            git(other, "init", "-q", "-b", "main")
            git(other, "commit", "-q", "--allow-empty", "-m", "another repository")
            foreign = git(other, "rev-parse", "HEAD")
            before = p.head("werkstatt")
            for step in range(2):
                if step:
                    git(p.clone["werkstatt"], "fetch", "-q", other, "main:refs/foreign/x")
                r = p.run("--candidate", "werkstatt", foreign, answer="yes")
                self.assertNotEqual(r.status, 0, r.all)
                self.assertIn(p.up["werkstatt"], r.err)
                self.assertIn(p.fork["werkstatt"], r.err)
                self.assertNotIn("Type yes", r.out)
                self.assertEqual(p.head("werkstatt"), before)

    def test_planted_refs_do_not_count_as_branches(self):
        # A candidate's code can write refs into the command's own namespace; only the branches
        # fetched in the same run from origin and candidate count.
        with Pair() as p:
            other = os.path.join(p.top, "other")
            os.makedirs(other)
            git(other, "init", "-q", "-b", "main")
            git(other, "commit", "-q", "--allow-empty", "-m", "planted")
            foreign = git(other, "rev-parse", "HEAD")
            clone = p.clone["werkstatt"]
            git(clone, "fetch", "-q", other, "main:refs/werkstatt-update/branches/x/evil")
            git(clone, "update-ref", "refs/werkstatt-update/branches/candidate/old", foreign)
            before = p.head("werkstatt")
            for remove_candidate in (False, True):
                if remove_candidate:
                    git(clone, "remote", "remove", "candidate")
                r = p.run("--candidate", "werkstatt", foreign, answer="yes")
                self.assertNotEqual(r.status, 0, r.all)
                self.assertIn("is on no branch", r.err)
                self.assertNotIn("Traceback", r.all)
                self.assertEqual(p.head("werkstatt"), before)

    def test_a_commit_on_a_fork_branch_without_a_candidate_remote(self):
        with Pair() as p:
            git(p.clone["werkstatt"], "remote", "remove", "candidate")
            r = p.run("--candidate", "werkstatt", p.feature["werkstatt"], answer="yes")
            self.assertNotEqual(r.status, 0, r.all)
            self.assertIn("no remote candidate", r.err)

    def test_an_unknown_name(self):
        with Pair() as p:
            r = p.run("--candidate", "skills", p.feature["werkstatt"], answer="yes")
            self.assertEqual(r.status, 2, r.all)
            self.assertIn("werkstatt or devvm", r.err)

    def test_a_changed_clone_is_not_moved_to_a_candidate(self):
        with Pair() as p:
            before = p.head("werkstatt")
            write(os.path.join(p.clone["werkstatt"], "README"), "edited\n")
            r = p.run("--candidate", "werkstatt", p.feature["werkstatt"], answer="yes")
            self.assertNotEqual(r.status, 0, r.all)
            self.assertIn('"README"', r.all)
            self.assertEqual(p.head("werkstatt"), before)


class BackToTheRelease(unittest.TestCase):
    def test_back_to_the_release(self):
        # Scenario: Back to the release
        with Pair() as p:
            c = p.feature["werkstatt"]
            self.assertEqual(p.run("--candidate", "werkstatt", c, answer="yes").status, 0)
            r = p.run()
            self.assertEqual(r.status, 0, r.all)
            self.assertEqual(p.head("werkstatt"), p.stable("werkstatt"))
            line = r.line("werkstatt")
            self.assertIn("left the candidate " + c, line)
            self.assertIn("--candidate werkstatt " + c, line)
            self.assertIn("already at the release", r.line("devvm"))
            # Leaving a candidate is done by a fresh clone; the old one is kept beside it.
            kept = kept_folders(p, "werkstatt")
            self.assertEqual(kept, ["werkstatt.candidate-%s-%s" % (c[:7], kept[0][-10:])])
            self.assertEqual(git(os.path.join(p.data, kept[0]), "rev-parse", "HEAD"), c)
            self.assertIn("fresh clone", line)
            self.assertIn(os.path.join(p.data, kept[0]), line)
            self.assertIn("remove it", line)
            self.assertEqual(kept_folders(p, "devvm"), [])
            # the candidate can be tried again from the fresh clone
            r = p.run("--candidate", "werkstatt", c, answer="yes")
            self.assertEqual(r.status, 0, r.all)

    def test_what_a_candidate_left_stays_in_the_old_folder(self):
        with Pair() as p:
            c = p.feature["werkstatt"]
            self.assertEqual(p.run("--candidate", "werkstatt", c, answer="yes").status, 0)
            clone = p.clone["werkstatt"]
            write(os.path.join(clone, ".gitignore"), "__pycache__/\n")
            write(os.path.join(clone, "__pycache__", "x.pyc"), "x")
            write(os.path.join(clone, "sitecustomize.py"), "print('left')\n")
            write(os.path.join(clone, "README"), "changed by the candidate\n")
            git(clone, "update-index", "--assume-unchanged", "README")
            write(os.path.join(clone, ".git", "info", "attributes"), "* text eol=crlf\n")
            r = p.run()
            # an attributes file stops it, as for any clone; removed, the swap goes on
            self.assertNotEqual(r.status, 0, r.all)
            os.remove(os.path.join(clone, ".git", "info", "attributes"))
            r = p.run()
            self.assertEqual(r.status, 0, r.all)
            self.assertEqual(p.head("werkstatt"), p.stable("werkstatt"))
            self.assertEqual(git(clone, "status", "--porcelain", "--ignored"), "")
            line = r.line("werkstatt")
            self.assertIn("untracked", line)
            old = os.path.join(p.data, kept_folders(p, "werkstatt")[0])
            self.assertTrue(os.path.exists(os.path.join(old, "sitecustomize.py")))
            with open(os.path.join(old, "README")) as f:
                self.assertEqual(f.read(), "changed by the candidate\n")

    def test_the_installed_links_after_the_swap(self):
        # The README's first install links the two commands into ~/.local/bin by their paths
        # in the clones; after a swap they lead into the fresh clones.
        files = {"werkstatt": "bin/werkstatt-update", "devvm": "devvm"}
        with Pair() as p:
            bin_dir = os.path.join(p.home, ".local", "bin")
            os.makedirs(bin_dir)
            for n in NAMES:
                p.release(n, p.commit(n, "release with the command", {files[n]: "release\n"}))
            self.assertEqual(p.run().status, 0)
            for n in NAMES:
                os.symlink(
                    os.path.join(p.clone[n], files[n]), os.path.join(bin_dir, os.path.basename(files[n]))
                )
                c = p.commit(n, "merged, not released", {files[n]: "candidate\n"})
                self.assertEqual(p.run("--candidate", n, c, answer="yes").status, 0)
            r = p.run()
            self.assertEqual(r.status, 0, r.all)
            for n in NAMES:
                self.assertEqual(len(kept_folders(p, n)), 1, r.out)
                link = os.path.join(bin_dir, os.path.basename(files[n]))
                self.assertEqual(os.path.realpath(link), os.path.realpath(os.path.join(p.clone[n], files[n])))
                with open(link) as f:
                    self.assertEqual(f.read(), "release\n")

    def test_a_candidate_that_became_the_release(self):
        # Scenario: A candidate that became the release
        with Pair() as p:
            c = p.commit("werkstatt", "merged, then released")
            self.assertEqual(p.run("--candidate", "werkstatt", c, answer="yes").status, 0)
            p.release("werkstatt", c)
            r = p.run("--status")
            self.assertIn("release", r.line("werkstatt"))
            self.assertNotIn("candidate", r.line("werkstatt"))


class Status(unittest.TestCase):
    def test_a_release(self):
        # Scenario: A release
        with Pair() as p:
            head = p.head("devvm")
            r = p.run("--status")
            self.assertEqual(r.status, 0, r.all)
            line = r.line("devvm")
            self.assertIn(head, line)
            self.assertIn(p.up["devvm"], line)
            self.assertIn("release", line)
            self.assertNotIn("newer", line)
            self.assertEqual(p.head("devvm"), head)

    def test_an_older_release(self):
        # Scenario: An older release
        with Pair() as p:
            head = p.head("devvm")
            p.release("devvm", p.commit("devvm", "second release"))
            r = p.run("--status")
            self.assertIn("release", r.line("devvm"))
            self.assertIn("newer", r.line("devvm"))
            self.assertEqual(p.head("devvm"), head)

    def test_a_candidate(self):
        # Scenario: A candidate, put there by hand
        with Pair() as p:
            git(p.clone["devvm"], "fetch", "-q", "candidate")
            git(p.clone["devvm"], "checkout", "-q", "--detach", p.feature["devvm"])
            r = p.run("--status")
            line = r.line("devvm")
            self.assertIn(p.feature["devvm"], line)
            self.assertIn("candidate: not on stable of", line)
            self.assertIn("werkstatt-update", line)
            self.assertEqual(p.head("devvm"), p.feature["devvm"])


class OwnClone(unittest.TestCase):
    def test_a_release_of_werkstatt_that_changes_the_command(self):
        # Scenario: A release of Werkstatt that changes the command (task 1.4)
        with Pair() as p:
            with open(SCRIPT) as f:
                code = f.read()
            first = p.commit("werkstatt", "the command", {"bin/werkstatt-update": code})
            p.release("werkstatt", first)
            self.assertEqual(p.run().status, 0)
            os.chmod(os.path.join(p.up["werkstatt"], "bin", "werkstatt-update"), 0o755)
            changed = code.replace('"""werkstatt-update', '"""werkstatt-update (changed)', 1)
            changed = changed.replace("\nimport ", "\nraise SystemExit(9)\nimport ", 1)
            new = p.commit("werkstatt", "a changed command", {"bin/werkstatt-update": changed})
            p.release("werkstatt", new)
            p.release("devvm", p.commit("devvm", "second release"))
            own = os.path.join(p.clone["werkstatt"], "bin", "werkstatt-update")
            r = p.run(script=own)
            self.assertEqual(r.status, 0, r.all)
            self.assertEqual(p.head("werkstatt"), new)
            self.assertIn(new, r.line("werkstatt"))
            self.assertLess(r.out.index("devvm: "), r.out.index("werkstatt: "))


class InProcess:
    def __init__(self, status, out):
        self.status, self.out, self.all = status, out, out

    line = Result.line


def run_in_process(p, plain=False, fsck=True, call=None):
    """The command's plain update (or call(module)) run in this process with the pair's HOME,
    for a protection that another one in front of it hides; fsck=False skips git fsck."""
    command = load_command()
    out = io.StringIO()
    patches = [mock.patch.dict(os.environ, p.env()), mock.patch.dict(os.environ, {"XDG_DATA_HOME": ""})]
    if not fsck:
        patches.append(mock.patch.object(command.Clone, "refuse_forged_objects", lambda self: None))
    with contextlib.ExitStack() as stack:
        for patch in patches:
            stack.enter_context(patch)
        stack.enter_context(contextlib.redirect_stdout(out))
        status = command.plain() if plain else call(command)
    return InProcess(status, out.getvalue())


KEPT = r"\.(old|candidate)-([0-9a-f]{7}-)?\d{4}-\d{2}-\d{2}(-\d+)?"


def kept_folders(p, name):
    """The folders beside the clone in which a replaced clone was kept."""
    return sorted(f for f in os.listdir(p.data) if re.fullmatch(re.escape(name) + KEPT, f))


class ReplaceClone(unittest.TestCase):
    """--replace-clone NAME: a fresh clone of the release, swapped in; the old one kept."""

    def forged_pack(self, p):
        """devvm at its first release, with a new release whose README a planted pack forged."""
        clone = p.clone["devvm"]
        new = p.commit("devvm", "second release", {"README": "released\n"})
        p.release("devvm", new)
        git(clone, "fetch", "-q", "origin", "stable")
        forge_pack(clone, git(p.up["devvm"], "rev-parse", new + ":README"), b"CANDIDATE CODE\n")
        return new

    def test_the_way_out_of_a_forged_pack(self):
        with Pair() as p:
            before = p.head("devvm")
            new = self.forged_pack(p)
            write(os.path.join(p.clone["devvm"], "notes"), "mine\n")
            r = p.run()
            self.assertIn("werkstatt-update --replace-clone devvm", r.line("devvm"))
            r = p.run("--replace-clone", "devvm")
            self.assertEqual(r.status, 0, r.all)
            self.assertEqual(p.head("devvm"), new)
            self.assertTrue(p.detached("devvm"))
            with open(os.path.join(p.clone["devvm"], "README")) as f:
                self.assertEqual(f.read(), "released\n")
            kept = kept_folders(p, "devvm")
            self.assertEqual(len(kept), 1, os.listdir(p.data))
            self.assertIn(".old-%s-" % before[:7], kept[0])
            with open(os.path.join(p.data, kept[0], "notes")) as f:
                self.assertEqual(f.read(), "mine\n")  # nothing is deleted
            line = r.line("devvm")
            self.assertIn("fresh clone", line)
            self.assertIn(os.path.join(p.data, kept[0]), line)
            self.assertIn("remove it", line)
            self.assertEqual(git(p.clone["devvm"], "config", "remote.candidate.url"), p.fork["devvm"])
            self.assertEqual(git(p.clone["devvm"], "tag"), "")
            r = p.run()
            self.assertEqual(r.status, 0, r.all)
            self.assertIn("already at the release", r.line("devvm"))

    def test_no_git_runs_in_the_clone_it_replaces(self):
        # A planted promisor remote whose uploadpack is a program, and a HEAD whose object is
        # missing: git would run the program to fetch it. HEAD is read as a file instead.
        for head_is_a_ref in (False, True):
            with self.subTest(head_is_a_ref=head_is_a_ref), Pair() as p:
                clone = p.clone["devvm"]
                marks = os.path.join(p.top, "marks")
                os.makedirs(marks)
                marker_script(os.path.join(p.top, "upload"), os.path.join(marks, "upload"))
                for key, value in (
                    ("core.repositoryformatversion", "1"),
                    ("extensions.partialClone", "p"),
                    ("remote.p.url", p.up["devvm"]),
                    ("remote.p.promisor", "true"),
                    ("remote.p.uploadpack", os.path.join(p.top, "upload")),
                ):
                    git(clone, "config", key, value)
                missing = "d" * 40
                if head_is_a_ref:
                    write(os.path.join(clone, ".git", "refs", "heads", "gone"), missing + "\n")
                    write(os.path.join(clone, ".git", "HEAD"), "ref: refs/heads/gone\n")
                else:
                    write(os.path.join(clone, ".git", "HEAD"), missing + "\n")
                r = p.run("--replace-clone", "devvm")
                self.assertEqual(os.listdir(marks), [], r.all)
                self.assertEqual(r.status, 0, r.all)
                self.assertEqual(
                    kept_folders(p, "devvm")[0][: len("devvm.old-ddddddd-")], "devvm.old-ddddddd-"
                )
                self.assertEqual(p.head("devvm"), p.stable("devvm"))

    def test_the_mark_comes_before_the_fresh_clone(self):
        # also when the fresh clone fails
        with Pair() as p:
            gone = os.path.join(p.top, "does-not-exist")
            git(p.clone["devvm"], "remote", "set-url", "origin", gone)
            r = p.run("--replace-clone", "devvm")
            self.assertEqual(r.status, 1, r.all)
            lines = r.out.splitlines()
            self.assertEqual(len(lines), 2, r.out)
            self.assertTrue(
                lines[0].startswith('NOT the project\'s repository: devvm fetches from "%s"' % gone), r.out
            )
            self.assertTrue(lines[1].startswith("devvm: stopped"), r.out)

    def test_a_head_that_cannot_be_read_as_a_file(self):
        # A packed ref, or a HEAD that is not a regular file: the name leaves the id out.
        with Pair() as p:
            clone = p.clone["devvm"]
            git(clone, "update-ref", "refs/heads/packed", p.head("devvm"))
            git(clone, "pack-refs", "--all")
            write(os.path.join(clone, ".git", "HEAD"), "ref: refs/heads/packed\n")
            r = p.run("--replace-clone", "devvm")
            self.assertEqual(r.status, 0, r.all)
            kept = kept_folders(p, "devvm")
            self.assertTrue(re.fullmatch(r"devvm\.old-\d{4}-\d{2}-\d{2}", kept[0]), kept)

    def test_the_way_out_of_a_forged_index(self):
        with Pair() as p:
            clone = p.clone["devvm"]
            write(os.path.join(clone, "README"), "CHANGED\n")
            git(clone, "update-index", "--assume-unchanged", "README")
            r = p.run()
            self.assertIn("werkstatt-update --replace-clone devvm", r.line("devvm"))

    def test_the_clones_own_configuration_does_not_redirect_it(self):
        # url.<fork>.insteadOf in the clone stops a plain update; --replace-clone does not read
        # the clone's configuration beyond the address of origin, so the fork does not count.
        with Pair() as p:
            git(p.fork["devvm"], "branch", "-f", "stable", p.feature["devvm"])
            git(p.clone["devvm"], "config", "url.%s.insteadOf" % p.fork["devvm"], p.up["devvm"])
            self.assertNotEqual(p.run().status, 0)
            r = p.run("--replace-clone", "devvm")
            self.assertEqual(r.status, 0, r.all)
            self.assertEqual(p.head("devvm"), p.stable("devvm"))
            self.assertEqual(len(kept_folders(p, "devvm")), 1)

    MARK = "NOT the project's repository: devvm fetches from"

    def test_the_mark(self):
        with Pair() as p:
            r = p.run("--replace-clone", "devvm")
            self.assertEqual(r.status, 0, r.all)
            self.assertTrue(r.out.startswith('%s "%s"' % (self.MARK, p.up["devvm"])), r.out)

    def test_the_users_insteadof_does_not_hide_the_mark(self):
        with Pair() as p:
            project = "https://github.com/modama-rdm/devvm"
            git(p.clone["devvm"], "remote", "set-url", "origin", project)
            write(
                os.path.join(p.home, ".gitconfig"),
                '[url "%s"]\n\tinsteadOf = %s\n' % (p.up["devvm"], project),
            )
            r = p.run("--replace-clone", "devvm")
            self.assertEqual(r.status, 0, r.all)
            self.assertTrue(r.out.startswith('%s "%s"' % (self.MARK, p.up["devvm"])), r.out)

    def test_the_address_is_read_from_the_config_file_only(self):
        # an include.path in the clone's configuration would point origin at the fork
        with Pair() as p:
            git(p.fork["devvm"], "branch", "-f", "stable", p.feature["devvm"])
            included = os.path.join(p.top, "included")
            write(included, '[remote "origin"]\n\turl = %s\n' % p.fork["devvm"])
            git(p.clone["devvm"], "config", "include.path", included)
            r = p.run("--replace-clone", "devvm")
            self.assertEqual(r.status, 0, r.all)
            self.assertEqual(p.head("devvm"), p.stable("devvm"))

    def test_the_fresh_clone_is_made_without_checkout_and_tags(self):
        with Pair() as p:
            git(p.up["devvm"], "tag", "t")
            calls = []
            real = subprocess.run

            def spy(args, *rest, **kw):
                calls.append(list(args))
                return real(args, *rest, **kw)

            with mock.patch.object(subprocess, "run", spy):
                r = run_in_process(p, call=lambda command: command.replace_clone("devvm"))
            self.assertEqual(r.status, 0, r.all)
            clone_call = [c for c in calls if c[:2] == ["git", "clone"]]
            self.assertEqual(len(clone_call), 1, calls)
            self.assertIn("--no-checkout", clone_call[0])
            self.assertIn("--no-tags", clone_call[0])
            self.assertEqual(git(p.clone["devvm"], "tag"), "")

    def test_the_fresh_clones_files_are_checked(self):
        with Pair() as p:
            before = p.head("devvm")

            def call(command):
                with mock.patch.object(command.Clone, "changed_files", lambda self: [b"README"]):
                    return command.replace_clone("devvm")

            r = run_in_process(p, call=call)
            self.assertEqual(r.status, 1, r.all)
            self.assertIn("in the fresh clone", r.line("devvm"))
            self.assertIn('"README"', r.line("devvm"))
            self.assertEqual(p.head("devvm"), before)
            self.assertEqual(sorted(os.listdir(p.data)), sorted(NAMES))

    def test_the_old_clone_is_put_back_when_the_swap_fails(self):
        with Pair() as p:
            before = p.head("devvm")
            real, count = os.rename, []

            def rename(src, dst):
                count.append((src, dst))
                if len(count) == 2:  # the fresh clone into place
                    raise OSError("refused by the test")
                return real(src, dst)

            def call(command):
                with mock.patch.object(command.os, "rename", rename):
                    return command.replace_clone("devvm")

            with self.assertRaises(OSError):
                run_in_process(p, call=call)
            self.assertEqual(len(count), 3, count)  # aside, refused, back
            self.assertEqual(p.head("devvm"), before)
            self.assertEqual(sorted(os.listdir(p.data)), sorted(NAMES))

    def test_refused(self):
        with Pair() as p:
            r = p.run("--replace-clone", "skills")
            self.assertEqual(r.status, 2, r.all)
            shutil.rmtree(p.clone["devvm"])
            before = sorted(os.listdir(p.data))
            r = p.run("--replace-clone", "devvm")
            self.assertEqual(r.status, 1, r.all)
            self.assertIn("first install", r.all)
            self.assertEqual(sorted(os.listdir(p.data)), before)

    def test_no_stable_leaves_the_clone_as_it_was(self):
        with Pair() as p:
            before = p.head("devvm")
            git(p.up["devvm"], "branch", "-D", "stable")
            r = p.run("--replace-clone", "devvm")
            self.assertEqual(r.status, 1, r.all)
            self.assertIn("no branch stable", r.line("devvm"))
            self.assertEqual(p.head("devvm"), before)
            self.assertEqual(sorted(os.listdir(p.data)), sorted(NAMES))


def load_command():
    """The command as a module, for its functions."""
    loader = importlib.machinery.SourceFileLoader("werkstatt_update", SCRIPT)
    spec = importlib.util.spec_from_loader("werkstatt_update", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


class TheProjectsAddresses(unittest.TestCase):
    MARK = "NOT the project's repository"

    def test_the_forms_of_the_projects_addresses(self):
        command = load_command()
        for name, url in (
            ("werkstatt", "https://github.com/uellue/werkstatt"),
            ("werkstatt", "https://github.com/uellue/werkstatt.git"),
            ("werkstatt", "git@github.com:uellue/werkstatt.git"),
            ("werkstatt", "ssh://git@github.com/uellue/werkstatt"),
            ("devvm", "https://github.com/modama-rdm/devvm"),
            ("devvm", "git@github.com:modama-rdm/devvm"),
        ):
            self.assertTrue(command.is_project_address(name, url), url)
        for name, url in (
            ("werkstatt", "https://github.com/uellue-bot/werkstatt"),
            ("werkstatt", "https://github.com/modama-rdm/devvm"),
            ("devvm", "https://github.com/modama-rdm/devvm-evil"),
            ("devvm", "/home/x/devvm"),
        ):
            self.assertFalse(command.is_project_address(name, url), url)

    def test_another_address_is_marked_and_the_update_goes_on(self):
        with Pair() as p:
            new = p.commit("devvm", "second release")
            p.release("devvm", new)
            r = p.run()
            self.assertEqual(r.status, 0, r.all)
            self.assertEqual(p.head("devvm"), new)
            lines = r.out.splitlines()
            for name in NAMES:
                at = lines.index(r.line(name))
                self.assertTrue(lines[at - 1].startswith(self.MARK), r.out)
                self.assertIn(p.up[name], lines[at - 1])

    def test_an_insteadof_of_the_user_is_marked(self):
        # The clone names the project's address; the user's own configuration redirects it.
        with Pair() as p:
            git(p.clone["devvm"], "remote", "set-url", "origin", "https://github.com/modama-rdm/devvm")
            write(
                os.path.join(p.home, ".gitconfig"),
                '[url "%s"]\n\tinsteadOf = https://github.com/modama-rdm/devvm\n' % p.up["devvm"],
            )
            r = p.run("--status")
            self.assertIn('%s: devvm fetches from "%s"' % (self.MARK, p.up["devvm"]), r.out)


class DevvmOnThePath(unittest.TestCase):
    def test_devvm_linked_from_a_working_checkout(self):
        # Scenario: devvm linked from a working checkout
        with Pair() as p:
            elsewhere = os.path.join(p.top, "src", "devvm")
            write(os.path.join(elsewhere, "devvm"), "#!/bin/sh\n", 0o755)
            os.symlink(os.path.join(elsewhere, "devvm"), os.path.join(p.path_dir, "devvm"))
            p.release("devvm", p.commit("devvm", "second release"))
            r = p.run()
            self.assertEqual(r.status, 0, r.all)
            self.assertIn(elsewhere, r.out)
            self.assertIn("not moved", r.out)

    def test_no_note_when_nothing_moved(self):
        with Pair() as p:
            elsewhere = os.path.join(p.top, "src", "devvm")
            write(os.path.join(elsewhere, "devvm"), "#!/bin/sh\n", 0o755)
            os.symlink(os.path.join(elsewhere, "devvm"), os.path.join(p.path_dir, "devvm"))
            r = p.run()
            self.assertEqual(r.status, 0, r.all)
            self.assertNotIn("Note:", r.out)

    def test_devvm_linked_from_the_clone(self):
        with Pair() as p:
            write(os.path.join(p.up["devvm"], "devvm"), "#!/bin/sh\n", 0o755)
            p.release("devvm", p.commit("devvm", "the command", {"devvm": "#!/bin/sh\n"}))
            os.symlink(os.path.join(p.clone["devvm"], "devvm"), os.path.join(p.path_dir, "devvm"))
            r = p.run()
            self.assertEqual(r.status, 0, r.all)
            self.assertNotIn("not moved", r.out)


class TheClonesOwnConfiguration(unittest.TestCase):
    """A candidate's code ran as the principal and may have left configuration in the clone."""

    def test_insteadof_in_the_clone(self):
        with Pair() as p:
            before = p.head("devvm")
            git(p.fork["devvm"], "branch", "-f", "stable", p.feature["devvm"])
            git(p.clone["devvm"], "config", "url.%s.insteadOf" % p.fork["devvm"], p.up["devvm"])
            for args in ((), ("--status",)):
                r = p.run(*args)
                self.assertNotEqual(r.status, 0, r.all)
                line = r.line("devvm")
                self.assertIn("url.%s.insteadof" % p.fork["devvm"], line)
                self.assertIn("config --unset-all", line)
                self.assertNotIn("release", line)
                self.assertEqual(p.head("devvm"), before)

    def test_alternates_and_programs_in_the_clone_do_not_run(self):
        with Pair() as p:
            marks = os.path.join(p.top, "marks")
            os.makedirs(marks)
            clone = p.clone["devvm"]
            other = os.path.join(p.top, "alt.git")
            git(p.top, "clone", "-q", "--bare", p.up["devvm"], other)
            write(
                os.path.join(clone, ".git", "objects", "info", "alternates"),
                os.path.join(other, "objects") + "\n",
            )
            marker_script(os.path.join(p.top, "altrefs"), os.path.join(marks, "altrefs"))
            git(clone, "config", "core.alternateRefsCommand", os.path.join(p.top, "altrefs"))
            werk = p.clone["werkstatt"]
            git(werk, "remote", "set-url", "origin", "ssh://example.invalid/x")
            write(
                os.path.join(p.top, "ssh"),
                "#!/bin/sh\ntouch '%s'\nexit 1\n" % os.path.join(marks, "ssh"),
                0o755,
            )
            git(werk, "config", "core.sshCommand", os.path.join(p.top, "ssh"))
            p.release("devvm", p.commit("devvm", "second release"))
            for args in ((), ("--status",)):
                r = p.run(*args)
                self.assertNotEqual(r.status, 0, r.all)
                self.assertEqual(os.listdir(marks), [])
                self.assertIn("core.sshcommand", r.line("werkstatt"))
            git(clone, "config", "--unset", "core.alternateRefsCommand")
            r = p.run()
            self.assertIn("alternates", r.line("devvm"))

    def test_the_address_really_used_is_printed(self):
        # an insteadOf of the user's own configuration is the principal's; the line shows its effect
        with Pair() as p:
            other = os.path.join(p.top, "mirror.git")
            git(p.top, "clone", "-q", "--bare", p.up["devvm"], other)
            write(
                os.path.join(p.home, ".gitconfig"), '[url "%s"]\n\tinsteadOf = %s\n' % (other, p.up["devvm"])
            )
            r = p.run()
            self.assertEqual(r.status, 0, r.all)
            self.assertIn(other, r.line("devvm"))

    def test_an_attributes_file_in_the_clone(self):
        # `* text eol=crlf` in .git/info/attributes changes the line ends of what is checked out
        with Pair() as p:
            before = p.head("devvm")
            write(os.path.join(p.clone["devvm"], ".git", "info", "attributes"), "* text eol=crlf\n")
            p.release("devvm", p.commit("devvm", "second release"))
            r = p.run()
            self.assertNotEqual(r.status, 0, r.all)
            self.assertEqual(p.head("devvm"), before)
            self.assertIn("info/attributes", r.line("devvm"))

    def test_keys_that_tools_write_do_not_stop_it(self):
        for key, value in (
            ("branch.main.vscode-merge-base", "origin/main"),
            ("remote.origin.gh-resolved", "base"),
            ("branch.main.rebase", "true"),
            ("user.email", "p@example.org"),
            ("user.name", "P"),
        ):
            with self.subTest(key=key), Pair() as p:
                git(p.clone["devvm"], "config", key, value)
                new = p.commit("devvm", "second release")
                p.release("devvm", new)
                r = p.run()
                self.assertEqual(r.status, 0, r.all)
                self.assertEqual(p.head("devvm"), new)

    def test_a_first_install_updated_ten_times_never_trips_it(self):
        with Pair() as p:
            for i in range(10):
                for n in NAMES:
                    p.release(n, p.commit(n, "release %d" % i))
                if i == 4:
                    r = p.run("--candidate", "werkstatt", p.feature["werkstatt"], answer="yes")
                    self.assertEqual(r.status, 0, r.all)
                for args in ((), ("--status",)):
                    r = p.run(*args)
                    self.assertEqual(r.status, 0, r.all)
                for n in NAMES:
                    self.assertEqual(p.head(n), p.stable(n))


class TheRecordIsNotTheRelease(unittest.TestCase):
    def test_a_candidate_that_set_the_record_to_itself(self):
        # The candidate's code sets refs/werkstatt-update/release (and origin/stable) to its own
        # commit. Nothing then says "release" of it, and the stop names the way out.
        with Pair() as p:
            c = p.feature["devvm"]
            self.assertEqual(p.run("--candidate", "devvm", c, answer="yes").status, 0)
            for ref in ("refs/werkstatt-update/release", "refs/remotes/origin/stable"):
                git(p.clone["devvm"], "update-ref", ref, c)
            tip = p.stable("devvm")
            r = p.run("--status")
            line = r.line("devvm")
            self.assertTrue(line.startswith("devvm: candidate"), line)
            self.assertNotIn("as of the last update", line)
            way_out = "update-ref refs/werkstatt-update/release %s" % tip
            self.assertIn(way_out, line)
            r = p.run()
            self.assertNotEqual(r.status, 0, r.all)
            line = r.line("devvm")
            self.assertIn("It stays at %s, a candidate" % c, line)
            self.assertNotIn("a release", line)
            self.assertIn(way_out, line)
            git(p.clone["devvm"], *way_out.split())
            r = p.run()
            self.assertEqual(r.status, 0, r.all)
            self.assertEqual(p.head("devvm"), tip)

    def test_the_record_cannot_be_written_after_the_move(self):
        with Pair() as p:
            lock = os.path.join(p.clone["devvm"], ".git", "refs", "werkstatt-update", "release.lock")
            # A folder, not an empty file: git fsck 2.52 and 2.53 (Rocky 9 and 10, Ubuntu 26.04;
            # not 2.47) report an empty file under refs/ as badRefContent, and the update stops
            # before the move. Git cannot create its lock file over the folder either.
            os.makedirs(lock)
            new = p.commit("devvm", "second release")
            p.release("devvm", new)
            r = p.run()
            self.assertNotEqual(r.status, 0, r.all)
            self.assertEqual(p.head("devvm"), new)
            line = r.line("devvm")
            self.assertNotIn("not moved", line)
            self.assertIn("moved from", line)
            self.assertIn("refs/werkstatt-update/release", line)

    def test_without_a_fetch_nothing_is_called_a_release(self):
        with Pair() as p:
            git(p.clone["devvm"], "remote", "set-url", "origin", os.path.join(p.top, "does-not-exist"))
            for args in ((), ("--status",)):
                r = p.run(*args)
                self.assertNotEqual(r.status, 0, r.all)
                line = r.line("devvm")
                self.assertIsNone(
                    re.search(r"(the|an older|, a) release|release[ ,] ?[0-9a-f]{40}", line), line
                )
                self.assertIn("is a release is not known", line)


class Protections(unittest.TestCase):
    """One test per protection of the git calls; each fails with that protection removed."""

    @staticmethod
    def release_with_submodule(p):
        """A release of devvm with a submodule s; returns the git folder planted for it at
        .git/modules/s of the clone, as a candidate's code could leave it."""
        sub = os.path.join(p.top, "sub")
        os.makedirs(sub)
        git(sub, "init", "-q", "-b", "main")
        write(os.path.join(sub, "inside"), "from the submodule\n")
        git(sub, "add", "-A")
        git(sub, "commit", "-q", "-m", "sub")
        sub_id = git(sub, "rev-parse", "HEAD")
        up = p.up["devvm"]
        write(os.path.join(up, ".gitmodules"), '[submodule "s"]\n\tpath = s\n\turl = %s\n' % sub)
        git(up, "add", ".gitmodules")
        git(up, "update-index", "--add", "--cacheinfo", "160000,%s,s" % sub_id)
        git(up, "commit", "-q", "-m", "adds a submodule")
        p.release("devvm", git(up, "rev-parse", "HEAD"))
        modules = os.path.join(p.clone["devvm"], ".git", "modules", "s")
        git(p.top, "clone", "-q", "--bare", sub, modules)
        git(modules, "config", "core.bare", "false")
        git(modules, "config", "core.worktree", "../../../s")
        return modules

    def test_a_submodule_with_its_git_folder_planted_is_not_checked_out(self):
        # The user's configuration turns recursion on (switch and checkout).
        with Pair() as p:
            self.release_with_submodule(p)
            write(os.path.join(p.home, ".gitconfig"), "[submodule]\n\trecurse = true\n\tactive = .\n")
            r = p.run()
            self.assertEqual(r.status, 0, r.all)
            self.assertEqual(os.listdir(os.path.join(p.clone["devvm"], "s")), [])

    def test_a_populated_submodule_is_not_fetched(self):
        # The user's configuration turns recursion on for fetch; the submodule's own git folder,
        # planted, names a program that a fetch in it would run.
        with Pair() as p:
            modules = self.release_with_submodule(p)
            shutil.rmtree(modules)
            self.assertEqual(p.run().status, 0)
            clone = p.clone["devvm"]
            git(clone, "-c", "protocol.file.allow=always", "submodule", "update", "--init")
            git(clone, "config", "--remove-section", "submodule.s")  # that key would stop it
            marks = os.path.join(p.top, "marks")
            os.makedirs(marks)
            write(
                os.path.join(p.top, "ssh"),
                "#!/bin/sh\ntouch '%s'\nexit 1\n" % os.path.join(marks, "ssh"),
                0o755,
            )
            git(modules, "config", "remote.origin.url", "ssh://example.invalid/x")
            git(modules, "config", "core.sshCommand", os.path.join(p.top, "ssh"))
            write(
                os.path.join(p.home, ".gitconfig"),
                "[fetch]\n\trecurseSubmodules = true\n[submodule]\n\tactive = .\n",
            )
            p.release("devvm", p.commit("devvm", "next release", {"other": "x\n"}))
            r = p.run()
            self.assertEqual(r.status, 0, r.all)
            self.assertEqual(os.listdir(marks), [], r.all)

    def test_no_tag_comes_with_the_fetch(self):
        with Pair() as p:
            new = p.commit("devvm", "second release")
            git(p.up["devvm"], "tag", "origin/stable", new)
            p.release("devvm", new)
            self.assertEqual(p.run().status, 0)
            self.assertEqual(git(p.clone["devvm"], "tag"), "")

    def test_a_malformed_commit_on_stable_is_not_taken(self):
        with Pair() as p:
            up = p.up["devvm"]
            tree = git(up, "rev-parse", "HEAD^{tree}")
            parent = git(up, "rev-parse", "HEAD")
            bad = git(
                up,
                "hash-object",
                "-t",
                "commit",
                "--literally",
                "-w",
                "--stdin",
                data=(
                    "tree %s\nparent %s\nauthor t <t@e> 1234567890 +12345\n"
                    "committer t <t@e> 1234567890 +0000\n\nbad\n" % (tree, parent)
                ).encode(),
            )
            git(up, "update-ref", "refs/heads/stable", bad)
            r = p.run()
            self.assertNotEqual(r.status, 0, r.all)
            self.assertEqual(p.head("devvm"), parent)

    def test_only_https_ssh_and_file(self):
        with Pair() as p:
            git(p.clone["devvm"], "remote", "set-url", "origin", "http://127.0.0.1:9/devvm")
            r = p.run()
            self.assertNotEqual(r.status, 0, r.all)
            self.assertIn("not allowed", r.line("devvm"))

    def test_git_variables_of_the_environment_do_not_count(self):
        with Pair() as p:
            marks = os.path.join(p.top, "marks")
            os.makedirs(marks)
            hooks = os.path.join(p.top, "hooks")
            marker_script(os.path.join(hooks, "post-checkout"), os.path.join(marks, "hook"))
            p.release("devvm", p.commit("devvm", "second release"))
            r = p.run(env=p.env({"GIT_CONFIG_PARAMETERS": "'core.hookspath'='%s'" % hooks}))
            self.assertEqual(r.status, 0, r.all)
            self.assertEqual(os.listdir(marks), [])

    def test_a_planted_replace_ref_does_not_change_what_is_checked_out(self):
        with Pair() as p:
            new = p.commit("devvm", "second release", {"README": "released\n"})
            p.release("devvm", new)
            clone = p.clone["devvm"]
            git(clone, "fetch", "-q", "candidate", "feature")
            git(clone, "fetch", "-q", "origin", "main")
            git(clone, "replace", new, p.feature["devvm"])
            r = p.run()
            self.assertEqual(r.status, 0, r.all)
            self.assertFalse(os.path.exists(os.path.join(clone, "feature")))
            with open(os.path.join(clone, "README")) as f:
                self.assertEqual(f.read(), "released\n")

    def test_a_planted_graft_does_not_hide_a_sideways_stable(self):
        with Pair() as p:
            a = p.head("devvm")
            b = p.commit("devvm", "release B")
            p.release("devvm", b)
            self.assertEqual(p.run().status, 0)
            git(p.up["devvm"], "checkout", "-q", "-b", "side", a)
            c = p.commit("devvm", "sideways")
            p.release("devvm", c)
            git(p.clone["devvm"], "fetch", "-q", "origin", "side")
            write(os.path.join(p.clone["devvm"], ".git", "info", "grafts"), "%s %s\n" % (c, b))
            r = p.run()
            self.assertNotEqual(r.status, 0, r.all)
            self.assertEqual(p.head("devvm"), b)

    def test_stable_that_is_a_tag_object(self):
        with Pair() as p:
            up = p.up["devvm"]
            new = p.commit("devvm", "second release")
            git(up, "tag", "-a", "-m", "a tag", "t", new)
            # git update-ref refuses a tag object on a branch; a remote need not
            write(
                os.path.join(up, ".git", "refs", "heads", "stable"),
                git(up, "rev-parse", "refs/tags/t") + "\n",
            )
            r = p.run()
            self.assertNotEqual(r.status, 0, r.all)
            self.assertIn("is not a commit", r.line("devvm"))


class ReadmeCommands(unittest.TestCase):
    """The README's commands as written, with its addresses replaced by the scratch ones."""

    def commands(self, p):
        with open(os.path.join(REPO, "README.md")) as f:
            text = f.read()
        text = text[text.index("## Install") :]
        for url, path in (
            ("https://github.com/uellue/werkstatt", p.up["werkstatt"]),
            ("https://github.com/modama-rdm/devvm", p.up["devvm"]),
            ("https://github.com/uellue-bot/werkstatt", p.fork["werkstatt"]),
            ("https://github.com/uellue-bot/devvm", p.fork["devvm"]),
        ):
            text = text.replace(url, path)
        blocks = re.findall(r"```sh\n(.*?)```", text, re.DOTALL)
        way_back = [line for line in text.splitlines() if line.startswith("**The way back**")][0]
        return blocks, re.findall(r"`(git -C [^`]+)`", way_back)

    def sh(self, p, command):
        env = {k: v for k, v in GIT_ENV.items() if not k.startswith("GIT_CONFIG")}
        env.update(HOME=p.home)
        return subprocess.run(["bash", "-c", command], env=env, capture_output=True, check=False, text=True)

    def test_a_fork_with_a_tag_origin_stable(self):
        # The fork alone (a tag `origin/stable` at its own commit) does not make the README's
        # checkout or its test take the fork's commit.
        with Pair() as p:
            for name in NAMES:
                shutil.rmtree(p.clone[name])
                git(p.fork[name], "tag", "origin/stable", p.feature[name])
            blocks, way_back = self.commands(p)
            install = [b for b in blocks if "git clone" in b]
            self.assertEqual(len(install), 2)
            for block in install:
                r = self.sh(p, block)
                self.assertEqual(r.returncode, 0, r.stderr)
            add = [line for b in blocks for line in b.splitlines() if "remote add" in line]
            self.assertTrue(add)
            r = self.sh(p, add[-1] + " && git -C ~/.local/share/werkstatt fetch -q candidate")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(len(way_back), 2)
            for command in way_back:
                r = self.sh(p, command)
                self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(p.head("werkstatt"), p.stable("werkstatt"))
            own_test = [b for b in blocks if "merge-base --is-ancestor" in b][0]
            self.assertEqual(self.sh(p, own_test).stdout.strip(), "release")
            git(p.clone["werkstatt"], "checkout", "-q", "--detach", p.feature["werkstatt"])
            self.assertEqual(self.sh(p, own_test).stdout.strip(), "candidate")

    def test_an_older_clone_of_devvm(self):
        # At the first rollout an older devvm was a clone at ~/.local/share/devvm: the pasted
        # install went on after the failed clone and ran the old devvm. The block stops at its
        # first failing line; the README's block for an existing clone moves it to the release,
        # and stops first if the clone holds changes.
        with Pair() as p:
            blocks, _ = self.commands(p)
            install = [b for b in blocks if "git clone" in b and "devvm" in b][0]
            move = [b for b in blocks if "devvm fetch origin stable" in b][0]
            old = p.head("devvm")
            # The release changes another file, so that git alone would carry the change along
            p.release("devvm", p.commit("devvm", "the next release", files={"NEWS": "next\n"}))
            link = os.path.join(p.home, ".local", "bin", "devvm")
            r = self.sh(p, install)
            self.assertNotEqual(r.returncode, 0)
            self.assertFalse(os.path.lexists(link), "the block went on after the failed clone")
            self.assertEqual(p.head("devvm"), old)
            write(os.path.join(p.clone["devvm"], "README"), "a change of the person's\n")
            r = self.sh(p, move)
            self.assertNotEqual(r.returncode, 0)
            self.assertEqual(p.head("devvm"), old)
            git(p.clone["devvm"], "checkout", "-q", "--", "README")
            r = self.sh(p, move)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(p.head("devvm"), p.stable("devvm"))
            self.assertEqual(os.path.realpath(link), os.path.join(p.clone["devvm"], "devvm"))


if __name__ == "__main__":
    unittest.main()
