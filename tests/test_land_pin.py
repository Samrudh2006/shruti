"""The landing path has to pin the bytes git's stat cache made it skip.

land.py runs `git add -A` and then check_staged.py. On these boxes git decides a file is unmodified
from its stat data, so a file rewritten to the same size in the same second keeps the stat data the
index remembers, `git add` skips it, and check_staged refuses a tree that is staged correctly - on
every retry, because the retry does not change the stat data either.

The cases here build the state the stat cache leaves rather than trying to race a real one: a
committed file, the disk holding different bytes of the same length, and the index still holding the
old blob. That is exactly what `git add` skipped produces, and unlike a race it is the same state
every run.

The control cases matter as much: an unchanged file must not be re-pinned, and a file deleted from
the disk must be left to `git add -A` rather than resurrected into the index.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import land  # noqa: E402

NAME = "Venkata Satya Samrudh Dwivedula"
EMAIL = "samrudhdwivedula12@gmail.com"


def git(repo: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-c", "core.quotePath=false"] + list(args), cwd=repo,
                          capture_output=True, text=True,
                          env=dict(os.environ, GIT_AUTHOR_NAME=NAME, GIT_AUTHOR_EMAIL=EMAIL,
                                   GIT_COMMITTER_NAME=NAME, GIT_COMMITTER_EMAIL=EMAIL))


def index_blob(repo: str, path: str) -> str:
    out = git(repo, "ls-files", "-s", "--", path).stdout.split()
    return out[1] if len(out) > 1 else ""


class ThePinRepairsWhatTheStatCacheSkipped(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = self.tmp.name
        git(self.repo, "init", "-q")
        self.path = os.path.join(self.repo, "page.html")
        with open(self.path, "w", encoding="utf-8") as handle:
            handle.write("value = 111\n")
        git(self.repo, "add", "page.html")
        git(self.repo, "commit", "-q", "-m", "first")
        self.old_blob = index_blob(self.repo, "page.html")
        self.saved_root = land.ROOT
        land.ROOT = self.repo

    def tearDown(self):
        land.ROOT = self.saved_root
        self.tmp.cleanup()

    def leave_the_skip(self):
        """The state `git add` leaves when the stat cache says the file is unchanged."""
        with open(self.path, "w", encoding="utf-8") as handle:
            handle.write("value = 222\n")  # same length, the case that gets skipped
        git(self.repo, "update-index", "--cacheinfo", "100644,%s,page.html" % self.old_blob)

    def test_a_skipped_same_size_rewrite_is_pinned_to_the_bytes_on_disk(self):
        self.leave_the_skip()
        self.assertEqual(index_blob(self.repo, "page.html"), self.old_blob,
                         "the case did not reproduce the skip: the index already holds the new bytes")
        self.assertEqual(land.pin_staged(), 0)
        self.assertNotEqual(index_blob(self.repo, "page.html"), self.old_blob,
                            "the index still holds the blob git skipped, so check_staged will refuse")
        self.assertIn("value = 222", git(self.repo, "show", ":page.html").stdout)

    def test_after_the_pin_the_commit_carries_the_new_bytes(self):
        """The commit's own view: before the pin the change is invisible, after it is staged."""
        self.leave_the_skip()
        before = git(self.repo, "diff", "--cached", "--name-only").stdout
        self.assertNotIn("page.html", before,
                         "the case did not reproduce the skip: git already sees the change")
        self.assertEqual(land.pin_staged(), 0)
        after = git(self.repo, "diff", "--cached", "--name-only").stdout
        self.assertIn("page.html", after,
                      "the commit would ship without the change: the index still holds the old blob")
        self.assertIn("value = 222", git(self.repo, "show", ":page.html").stdout)

    def test_an_unchanged_file_is_not_pinned(self):
        self.assertEqual(land.pin_staged(), 0)
        self.assertEqual(index_blob(self.repo, "page.html"), self.old_blob)

    def test_a_file_deleted_from_the_disk_is_not_resurrected(self):
        os.remove(self.path)
        git(self.repo, "add", "-A")
        self.assertEqual(land.pin_staged(), 0)
        self.assertEqual(index_blob(self.repo, "page.html"), "",
                         "a deleted file was put back in the index")

    def test_an_untracked_file_is_left_to_git_add(self):
        extra = os.path.join(self.repo, "new.html")
        with open(extra, "w", encoding="utf-8") as handle:
            handle.write("new\n")
        git(self.repo, "add", "-A")
        self.assertEqual(land.pin_staged(), 0)
        self.assertNotEqual(index_blob(self.repo, "new.html"), "",
                            "git add had already staged it and the pin dropped it")


if __name__ == "__main__":
    unittest.main()
