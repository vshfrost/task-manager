"""Скрипт наступного тегу релізу (scripts/next_tag.py): `vX.Y.(Z+1)` від найбільшого semver-тегу.

Запуск: uv run python -m unittest tests.test_next_tag -v
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "next_tag.py"
_ENV = {
    **os.environ,
    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com",
    "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull,
}


class TagRepoCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.repo = Path(self._tmp.name)
        self.git("init", "-q")
        self.commit()

    def git(self, *args: str) -> str:
        return subprocess.run(["git", *args], cwd=self.repo, env=_ENV, check=True,
                              capture_output=True, text=True).stdout

    def commit(self) -> None:
        self.git("commit", "-q", "--allow-empty", "-m", "c")

    def tag(self, *names: str) -> None:
        for n in names:
            self.git("tag", n)

    def next_tag(self) -> str:
        res = subprocess.run([sys.executable, str(SCRIPT)], cwd=self.repo, env=_ENV,
                             capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stderr)
        return res.stdout.strip()


class NextTagTests(TagRepoCase):
    def test_no_tags_no_new_tag(self):
        self.assertEqual(self.next_tag(), "")

    def test_latest_v2_0_0_gives_v2_0_1(self):
        self.tag("v2.0.0")
        self.commit()
        self.assertEqual(self.next_tag(), "v2.0.1")

    def test_highest_semver_wins_over_older_branch_line(self):
        self.tag("v2.1.0", "v2.0.5")
        self.commit()
        self.assertEqual(self.next_tag(), "v2.1.1")

    def test_semver_order_is_numeric_not_alphabetical(self):
        self.tag("v2.0.9", "v2.0.10")
        self.commit()
        self.assertEqual(self.next_tag(), "v2.0.11")

    def test_head_already_tagged_no_new_tag(self):
        self.tag("v2.0.0")
        self.commit()
        self.tag("v2.0.1")
        self.assertEqual(self.next_tag(), "")

    def test_non_semver_tags_ignored(self):
        self.tag("v2.0.0", "v2", "foo", "v2.0.0-rc1", "v3.0.0-rc1", "v3.0")
        self.commit()
        self.assertEqual(self.next_tag(), "v2.0.1")

    def test_only_non_semver_tags_no_new_tag(self):
        self.tag("v2", "foo", "v2.0.0-rc1")
        self.commit()
        self.assertEqual(self.next_tag(), "")

    def test_non_semver_tag_on_head_does_not_block_release(self):
        self.tag("v2.0.0")
        self.commit()
        self.tag("v2.0.1-rc1")
        self.assertEqual(self.next_tag(), "v2.0.1")


if __name__ == "__main__":
    unittest.main()
