"""Версія застосунку: `VERSION` → `git describe` → `unknown`; тул `version` і `serverInfo.version`.

Запуск: uv run python -m unittest tests.test_version -v
"""
from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))

import app_version  # noqa: E402
from _support import ServerCase  # noqa: E402
from mcp.client import Client  # noqa: E402

_GIT_ENV = {
    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com",
    "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull,
}


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=repo, env={**os.environ, **_GIT_ENV}, check=True,
                          capture_output=True, text=True).stdout


def tagged_repo(root: Path, tag: str = "v2.0.3") -> Path:
    git(root, "init", "-q")
    git(root, "commit", "-q", "--allow-empty", "-m", "c")
    git(root, "tag", tag)
    return root


class TmpDirCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)


class VersionSourceTests(TmpDirCase):
    def test_version_file_wins(self):
        (self.dir / "VERSION").write_text("v2.0.3\n", encoding="utf-8")
        self.assertEqual(app_version.get_version(self.dir), "v2.0.3")

    def test_version_file_wins_over_git_tag(self):
        tagged_repo(self.dir, "v9.9.9")
        (self.dir / "VERSION").write_text("v2.0.3\n", encoding="utf-8")
        self.assertEqual(app_version.get_version(self.dir), "v2.0.3")

    def test_without_version_file_uses_git_describe(self):
        tagged_repo(self.dir, "v2.0.3")
        self.assertEqual(app_version.get_version(self.dir), "v2.0.3")

    def test_untagged_commits_after_tag_show_describe_suffix(self):
        tagged_repo(self.dir, "v2.0.3")
        git(self.dir, "commit", "-q", "--allow-empty", "-m", "next")
        sha = git(self.dir, "rev-parse", "--short", "HEAD").strip()
        self.assertEqual(app_version.get_version(self.dir), f"v2.0.3-1-g{sha}")

    def test_dubious_ownership_repo_still_gives_tag(self):
        tagged_repo(self.dir, "v2.0.3")
        # git вважає теку чужою (так само, як чекаут юзера vlad під сервісним юзером).
        with patch.dict(os.environ, {"GIT_TEST_ASSUME_DIFFERENT_OWNER": "1", **_GIT_ENV}):
            plain = subprocess.run(["git", "describe", "--tags", "--always"], cwd=self.dir,
                                   capture_output=True, text=True)
            self.assertNotEqual(plain.returncode, 0, "передумова: без safe.directory git відмовляє")
            self.assertIn("dubious ownership", plain.stderr)
            self.assertEqual(app_version.get_version(self.dir), "v2.0.3")

    def test_no_version_file_and_no_git_repo_is_unknown(self):
        self.assertEqual(app_version.get_version(self.dir), "unknown")

    def test_no_version_file_and_no_git_binary_is_unknown(self):
        tagged_repo(self.dir)
        with patch.dict(os.environ, {"PATH": str(self.dir / "nobin")}):
            self.assertEqual(app_version.get_version(self.dir), "unknown")

    def test_empty_version_file_falls_back_to_git(self):
        tagged_repo(self.dir, "v2.0.3")
        (self.dir / "VERSION").write_text("\n", encoding="utf-8")
        self.assertEqual(app_version.get_version(self.dir), "v2.0.3")


class VersionServerCase(ServerCase):
    """Сервер, імпортований із підміненою текою коду: `VERSION` = v2.0.3 (або без нього)."""

    VERSION_FILE: str | None = "v2.0.3"
    EXPECTED = "v2.0.3"

    @classmethod
    def setUpClass(cls):
        cls._code = tempfile.TemporaryDirectory()
        if cls.VERSION_FILE is not None:
            (Path(cls._code.name) / "VERSION").write_text(cls.VERSION_FILE + "\n", encoding="utf-8")
        cls._code_patch = patch.object(app_version, "CODE_DIR", Path(cls._code.name))
        cls._code_patch.start()
        try:
            super().setUpClass()
        except BaseException:
            cls._code_patch.stop()
            cls._code.cleanup()
            raise

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls._code_patch.stop()
        cls._code.cleanup()

    def server_info(self):
        async def run():
            async with Client(self.tm.mcp, mode="legacy") as client:
                return client.server_info

        return asyncio.run(run())


class VersionServerTests:
    """Спільні перевірки для обох інстансів (mixin: окремі класи нижче задають ENV)."""

    def test_version_tool_returns_name_and_version(self):
        self.assertEqual(json.loads(self.call("version")),
                         {"name": "task-manager", "version": self.EXPECTED})

    def test_initialize_reports_the_same_version(self):
        info = self.server_info()
        self.assertEqual((info.name, info.version), ("task-manager", self.EXPECTED))

    def test_version_tool_is_read_only(self):
        tools = {t.name: t for t in asyncio.run(self.tm.mcp.list_tools())}
        self.assertIn("version", tools)
        self.assertIs(tools["version"].annotations.read_only_hint, True)


class BearerInstanceTests(VersionServerTests, VersionServerCase):
    pass


class OAuthInstanceTests(VersionServerTests, VersionServerCase):
    ENV = {"TASKS_TRANSPORT": "oauth", "TASKS_ISSUER_URL": "https://tasks.example/tasks",
           "TASKS_CLIENT": "phone"}


class NoVersionSourceTests(VersionServerTests, VersionServerCase):
    """Ні `VERSION`, ні git у теці коду: сервер стартує, версія `unknown`."""

    VERSION_FILE = None
    EXPECTED = "unknown"


if __name__ == "__main__":
    unittest.main()
