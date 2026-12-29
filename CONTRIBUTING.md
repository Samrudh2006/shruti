# Working on this repository

Three rules, each one learned by losing something to not having it.

## Commit through `scripts/land.py`

    python3 scripts/land.py -m "subject" -m "body paragraph"

It stages, runs the staging guard, runs `scripts/check_all.py` with the return code read in Python,
commits through `.githooks` (which checks the identity), and pushes. If any step fails it stops
before anything is committed.

The reason it exists rather than a line in a shell history: `python3 scripts/check_all.py | grep FAIL`
reports `grep`'s exit status, not the gate's, so a failing gate looks like a success and the commit
lands red. A rule you have to remember is not a guarantee; a script that refuses is.

## If a push fails with an unpack or header error, clone fresh

    fatal: loose object <sha> is corrupt
    fatal: unpack-objects failed

The working tree is fine when this happens; the object store is not. Do not try to repair it in
place - not with `git fsck --lost-found`, not with a repack, not by deleting the object. Clone into a
new directory, copy any uncommitted work across, re-run `scripts/check_all.py` there, and push from
the fresh clone. Repairing in place costs an hour and usually loses the commit you were trying to
push; a fresh clone costs a minute.

## Every commit is his

Author and committer are `Venkata Satya Samrudh Dwivedula <samrudhdwivedula12@gmail.com>`. No agent
name, no bot address, on any commit in any branch. `scripts/check_commit_identity.py` reads the whole
history and the pre-commit hook checks the identity a commit is about to use, so this is enforced
rather than remembered.

## Every number on the page comes from a committed run

`scripts/check_all.py` is the sweep: 29 guards, a test suite, and the renderers' `--check` modes. A
number that no file owns cannot be checked by anything, so it does not go on the page. When a guard
is added, its count is raised in `scripts/check_all.json` so a deleted guard turns the run red
instead of making the list shorter.
