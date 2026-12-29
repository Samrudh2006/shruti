#!/usr/bin/env python3
"""Land a commit only if the guards pass, so a piped log cannot turn a red into a green.

The habit this replaces: running `python3 scripts/check_all.py | grep ... | head` and reading the
lines. The exit status of that pipeline is head's, so a failing gate looks like a success and the
commit goes through. A rule you have to remember is not a guarantee; this is.

    python3 scripts/land.py -m "subject" -m "body paragraph" [--no-push]

Order, and nothing is staged or committed until every step passes:

  1. git add -A, then check_staged.py --intends-all, so a file git failed to stage is caught
  2. check_all.py, run as a subprocess with its return code read in Python
  3. git commit through .githooks, which runs the identity guard
  4. optionally git push, using the askpass file named by SHRUTI_ASKPASS

Every step prints its own line and the exit code is non-zero if any of them fails.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(cmd: list[str], **kw) -> int:
    print("$ " + " ".join(cmd), flush=True)
    result = subprocess.run(cmd, cwd=ROOT, **kw)
    print("  exit %d" % result.returncode, flush=True)
    return result.returncode


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("-m", "--message", action="append", required=True,
                    help="commit subject, then body paragraphs")
    ap.add_argument("--no-push", action="store_true", help="commit without pushing")
    args = ap.parse_args(argv)

    if run(["git", "add", "-A"]) != 0:
        print("land: git add failed; nothing committed", file=sys.stderr)
        return 1
    if run([sys.executable, "scripts/check_staged.py", "--intends-all"]) != 0:
        print("land: the staging guard failed; nothing committed", file=sys.stderr)
        return 1
    if run([sys.executable, "scripts/check_all.py"]) != 0:
        print("land: the guards failed; nothing committed", file=sys.stderr)
        return 1
    message = "\n\n".join(args.message)
    if run(["git", "-c", "core.hooksPath=.githooks", "commit", "-m", message]) != 0:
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
