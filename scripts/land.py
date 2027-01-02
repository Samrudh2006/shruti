#!/usr/bin/env python3
"""Land a commit only if the guards pass, so a piped log cannot turn a red into a green.

The habit this replaces: running `python3 scripts/check_all.py | grep ... | head` and reading the
lines. The exit status of that pipeline is head's, so a failing gate looks like a success and the
commit goes through. A rule you have to remember is not a guarantee; this is.

    python3 scripts/land.py -m "subject" -m "body paragraph" [--no-push]

Order, and nothing is staged or committed until every step passes:

  1. git add -A, then check_staged.py --intends-all, so a file git failed to stage is caught
  2. check_all.py, run as a subprocess with its return code read in Python
  3. git commit with his identity pinned on the command, through .githooks, whose identity
     guard then has nothing to refuse
  4. optionally git push, using the askpass file named by SHRUTI_ASKPASS

Every step prints its own line and the exit code is non-zero if any of them fails.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# The identity is pinned on the commit itself, not left to this clone's config. The hook is a
# second line, not the only one: it refuses a wrong identity, but a clone with core.hooksPath
# unset, or a commit run with --no-verify, never reaches it. Every other repository here pins
# it in the command for the same reason.
NAME = "Venkata Satya Samrudh Dwivedula"
EMAIL = "samrudhdwivedula12@gmail.com"


def run(cmd: list[str], **kw) -> int:
    print("$ " + " ".join(cmd), flush=True)
    result = subprocess.run(cmd, cwd=ROOT, **kw)
    print("  exit %d" % result.returncode, flush=True)
    return result.returncode



def pin_staged() -> int:
    """Pin the index to the bytes on disk for every tracked path that differs from it.

    `git add -A` is not enough on these boxes. git decides a file is unmodified from its stat data,
    and a file rewritten to the same size in the same second keeps the stat data the index already
    remembers: git calls it unchanged, the old blob stays in the index, and check_staged then refuses
    a tree that is staged correctly - identically on every retry, because the retry does not change
    the stat data either. Measured 2027-01-02 in PhishScope's land.py, the same shape here.

    Written as a comparison rather than a touch. A touch fixes the symptom for one file and leaves
    the next; this asks git what it has and what the disk holds, and writes the difference into the
    index. Nothing that already matches is touched, and a path gone from the disk is left alone -
    `git add -A` records that deletion, and re-pinning it would be a resurrection.
    """
    listed = subprocess.run(["git", "-c", "core.quotePath=false", "ls-files", "-z"],
                            cwd=ROOT, capture_output=True)
    if listed.returncode != 0:
        print("land: git ls-files failed; nothing committed", file=sys.stderr)
        return 1
    pinned = 0
    for path in listed.stdout.decode("utf-8", "surrogateescape").split("\0"):
        if not path or not os.path.isfile(os.path.join(ROOT, path)):
            continue
        index = subprocess.run(["git", "-c", "core.quotePath=false", "ls-files", "-s", "--", path],
                               cwd=ROOT, capture_output=True, text=True)
        fields = index.stdout.split()
        if index.returncode != 0 or len(fields) < 2:
            print("land: could not read the index entry for %s: %s"
                  % (path, (index.stderr or "").strip()), file=sys.stderr)
            return 1
        disk = subprocess.run(["git", "hash-object", "--", path], cwd=ROOT,
                              capture_output=True, text=True)
        if disk.returncode != 0:
            print("land: could not hash %s: %s" % (path, (disk.stderr or "").strip()),
                  file=sys.stderr)
            return 1
        if disk.stdout.strip() == fields[1]:
            continue
        written = subprocess.run(["git", "hash-object", "-w", "--", path], cwd=ROOT,
                                 capture_output=True, text=True)
        if written.returncode != 0:
            print("land: could not write the blob for %s: %s"
                  % (path, (written.stderr or "").strip()), file=sys.stderr)
            return 1
        pinned_now = subprocess.run(["git", "-c", "core.quotePath=false", "update-index",
                                     "--cacheinfo", "%s,%s,%s" % (fields[0], written.stdout.strip(), path)],
                                    cwd=ROOT, capture_output=True, text=True)
        if pinned_now.returncode != 0:
            print("land: could not pin %s: %s" % (path, (pinned_now.stderr or "").strip()),
                  file=sys.stderr)
            return 1
        pinned += 1
    print("land: pinned %d path(s) whose stat data made git skip them" % pinned)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("-m", "--message", action="append", required=True,
                    help="commit subject, then body paragraphs")
    ap.add_argument("--no-push", action="store_true", help="commit without pushing")
    args = ap.parse_args(argv)

    if run(["git", "add", "-A"]) != 0:
        print("land: git add failed; nothing committed", file=sys.stderr)
        return 1
    if pin_staged() != 0:
        print("land: the staged bytes could not be pinned; nothing committed", file=sys.stderr)
        return 1
    if run([sys.executable, "scripts/check_staged.py", "--intends-all"]) != 0:
        print("land: the staging guard failed; nothing committed", file=sys.stderr)
        return 1
    if run([sys.executable, "scripts/check_all.py"]) != 0:
        print("land: the guards failed; nothing committed", file=sys.stderr)
        return 1
    message = "\n\n".join(args.message)
    commit_env = dict(os.environ)
    commit_env.update(GIT_AUTHOR_NAME=NAME, GIT_AUTHOR_EMAIL=EMAIL,
                      GIT_COMMITTER_NAME=NAME, GIT_COMMITTER_EMAIL=EMAIL)
    if run(["git", "-c", "core.hooksPath=.githooks",
            "-c", "user.name=" + NAME, "-c", "user.email=" + EMAIL,
            "commit", "-m", message], env=commit_env) != 0:
        print("land: the commit failed", file=sys.stderr)
        return 1
    if not args.no_push:
        env = dict(os.environ)
        askpass = env.get("SHRUTI_ASKPASS")
        if not askpass:
            print("land: SHRUTI_ASKPASS is not set, so the commit is local and not pushed",
                  file=sys.stderr)
            return 0
        env["GIT_ASKPASS"] = askpass
        env["GIT_TERMINAL_PROMPT"] = "0"
        if run(["git", "fetch", "origin"], env=env) != 0:
            return 1
        if run(["git", "rebase", "origin/main"], env=env) != 0:
            return 1
        if run(["git", "push", "origin", "main"], env=env) != 0:
            return 1
    print("land: done", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
