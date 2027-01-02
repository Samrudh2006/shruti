#!/usr/bin/env python3
"""Write docs/build.json: which commit the site was built from, and every file it serves.

The site had no record at all. A served-files sweep could fetch `docs/index.html` and nothing else
could be checked against anything: a reader had a page and no way to ask which commit it came from,
and a guard had no byte to compare. This writes the record, and `check_build_stamp.py` reads it.

    python3 scripts/build_stamp.py            # write it
    python3 scripts/build_stamp.py --check    # what the guard runs

The map is walked from docs/, the Pages root, so it cannot drift from the directory that is
published, and the record leaves itself out: it cannot hash the bytes it is about to write. Keys are
relative to docs/ because that is the path a reader requests - a key carrying the repository path
would be wrong by one directory and the whole map uncheckable.

Raw bytes, not a line-ending-folded hash: the comparison is against what a server hands over, and
folding there would hide a file that really did change.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
OUT = os.path.join(DOCS, "build.json")
RECORD = "build.json"


def git(*args: str, root: str = "") -> str:
    result = subprocess.run(["git", "-C", root or ROOT] + list(args), capture_output=True,
                            text=True)
    return result.stdout.strip() if result.returncode == 0 else ""


def has_commit(sha: str, root: str = "") -> bool:
    """Is this a commit in this repository? Asked of the exit status, not of stdout.

    `git cat-file -e` prints nothing on success, so reading its output as the answer said every
    commit was a phantom - the check failed the clean tree it was written for, which is how this
    was found.
    """
    result = subprocess.run(["git", "-C", root or ROOT, "cat-file", "-e", sha + "^{commit}"],
                            capture_output=True)
    return result.returncode == 0


def files_map(docs: str = "") -> dict:
    """{path as served: sha256 of its bytes} for every published file, from git ls-files.

    Tracked files, not a directory walk: a walk records an untracked file as served, and a record
    that names something git never publishes cannot be true. The record leaves itself out, since it
    cannot hash the bytes it is about to write.
    """
    docs = docs or DOCS
    root = os.path.dirname(docs)
    listed = subprocess.run(["git", "-C", root, "ls-files", "--", os.path.basename(docs)],
                            capture_output=True, text=True)
    if listed.returncode != 0:
        return {}
    found = {}
    prefix = os.path.basename(docs) + "/"
    for path in sorted(listed.stdout.splitlines()):
        if not path.startswith(prefix):
            continue
        rel = path[len(prefix):]
        if rel == RECORD:
            continue
        # .nojekyll is a control file Pages consumes, not a file a reader can fetch: the site
        # answers 404 for it, so a record that lists it names a path no served-bytes check can
        # ever match. soc-suite's check_served_records called shruti out on exactly this.
        if rel == ".nojekyll":
            continue
        with open(os.path.join(docs, rel), "rb") as handle:
            found[rel] = hashlib.sha256(handle.read()).hexdigest()
    return dict(sorted(found.items()))


def wanted() -> dict:
    sha = git("rev-parse", "HEAD")
    remote = git("config", "--get", "remote.origin.url").rstrip("/")
    slug = remote.split("github.com/")[-1].removesuffix(".git") or "unknown/unknown"
    return {
        "sha": sha,
        "short": sha[:7],
        "commit": "https://github.com/%s/commit/%s" % (slug, sha),
        "branch": git("rev-parse", "--abbrev-ref", "HEAD") or "main",
        "written_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "files": files_map(),
    }


def write() -> int:
    doc = wanted()
    if not doc["sha"]:
        print("stamp: HEAD cannot be read", file=sys.stderr)
        return 1
    with open(OUT, "w", encoding="utf-8") as handle:
        json.dump(doc, handle, indent=2, sort_keys=True)
        handle.write("\n")
    print("stamped %s over %d served file(s)" % (doc["short"], len(doc["files"])))
    return 0


def check(path: str = OUT) -> int:
    """Does the record describe the bytes in this tree? Exit 0 yes, 1 no, 3 cannot decide."""
    try:
        with open(path, encoding="utf-8") as handle:
            doc = json.load(handle)
    except (OSError, ValueError) as exc:
        print("FAIL docs/build.json cannot be read: %s" % exc, file=sys.stderr)
        return 1
    docs = os.path.dirname(os.path.abspath(path))
    root = os.path.dirname(docs)
    if not git("rev-parse", "--git-dir", root=root):
        # A tree that is not a clone cannot answer, and a guard that guesses is worse than one that
        # refuses: this is the difference between "not a git checkout" and "the record is wrong".
        print("CANNOT DECIDE: %s is not a git checkout" % root, file=sys.stderr)
        return 3
    recorded = doc.get("files")
    if not isinstance(recorded, dict) or not recorded:
        print("FAIL docs/build.json carries no files map, so it proves nothing about the site",
              file=sys.stderr)
        return 1
    # The tree checked is the one the record lives in, not whichever tree was stamped last: a
    # check that reads a module global passes on the wrong tree, which its own self-test caught.
    now = files_map(docs)
    missing = sorted(set(now) - set(recorded))
    extra = sorted(set(recorded) - set(now))
    differs = sorted(path_ for path_ in set(now) & set(recorded) if now[path_] != recorded[path_])
    for path_ in missing:
        print("FAIL %s is served but the record does not name it" % path_, file=sys.stderr)
    for path_ in extra:
        print("FAIL the record names %s, which the site no longer serves" % path_, file=sys.stderr)
    for path_ in differs:
        print("FAIL %s is not the byte the record names" % path_, file=sys.stderr)
    if missing or extra or differs:
        return 1
    sha = str(doc.get("sha") or "")
    if sha and not has_commit(sha, root):
        print("FAIL the record names %s, which is not a commit in this repository" % sha[:7],
              file=sys.stderr)
        return 1
    print("ok   %d served file(s) match the record, which names %s" % (len(recorded), sha[:7]))
    return 0


def self_test() -> int:
    """Prove the check decides: one clean tree, and three faults it must reject."""
    import shutil
    import tempfile

    cases = []
    base = tempfile.mkdtemp()
    try:
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com",
                   GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com")
        root = os.path.join(base, "repo")
        os.makedirs(os.path.join(root, "docs"))
        subprocess.run(["git", "init", "-q", root], check=True, capture_output=True, env=env)
        with open(os.path.join(root, "docs", "index.html"), "w", encoding="utf-8") as handle:
            handle.write("<html>one</html>\n")
        subprocess.run(["git", "-C", root, "add", "-A"], check=True, capture_output=True, env=env)
        subprocess.run(["git", "-C", root, "commit", "-qm", "page"], check=True,
                       capture_output=True, env=env)

        def stamp(target: str) -> None:
            global ROOT, DOCS, OUT
            ROOT, DOCS, OUT = target, os.path.join(target, "docs"), os.path.join(target, "docs",
                                                                                "build.json")
            write()

        stamp(root)
        cases.append(("a record written from the tree passes", root, 0))

        # a served file edited after the record was written
        drifted = os.path.join(base, "drifted")
        shutil.copytree(root, drifted)
        stamp(drifted)
        with open(os.path.join(drifted, "docs", "index.html"), "a", encoding="utf-8") as handle:
            handle.write("<!-- changed after the stamp -->\n")
        cases.append(("a page changed after the record was written fails", drifted, 1))

        # a served file the record does not name at all
        added = os.path.join(base, "added")
        shutil.copytree(root, added)
        stamp(added)
        with open(os.path.join(added, "docs", "extra.css"), "w", encoding="utf-8") as handle:
            handle.write("body{}\n")
        # Tracked, not merely present: the record is built from git ls-files, so a file git does not
        # publish is not a served file and must not fail the check. The case committed nothing at
        # first and passed for that reason, which is the case being wrong rather than the guard.
        subprocess.run(["git", "-C", added, "add", "-A"], check=True, capture_output=True, env=env)
        subprocess.run(["git", "-C", added, "commit", "-qm", "a new served file"], check=True,
                       capture_output=True, env=env)
        cases.append(("a served file the record does not name fails", added, 1))

        # a record with the map stripped out
        bare = os.path.join(base, "bare")
        shutil.copytree(root, bare)
        stamp(bare)
        with open(os.path.join(bare, "docs", "build.json"), encoding="utf-8") as handle:
            doc = json.load(handle)
        doc.pop("files", None)
        with open(os.path.join(bare, "docs", "build.json"), "w", encoding="utf-8") as handle:
            json.dump(doc, handle)
        cases.append(("a record with no files map fails", bare, 1))

        failures = 0
        for what, target, expected in cases:
            got = check(os.path.join(target, "docs", "build.json"))
            ok = got == expected
            failures += 0 if ok else 1
            print("%s %s (expected exit %d, got %d)"
                  % ("ok  " if ok else "FAIL", what, expected, got))
        print("%d of %d case(s) prove the record check decides"
              % (len(cases) - failures, len(cases)))
        return 1 if failures else 0
    finally:
        shutil.rmtree(base, ignore_errors=True)


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if "--self-test" in args:
        return self_test()
    if "--check" in args:
        return check()
    return write()


if __name__ == "__main__":
    raise SystemExit(main())
