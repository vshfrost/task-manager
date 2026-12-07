#!/usr/bin/env python3
"""Наступний тег релізу: друкує `vX.Y.(Z+1)` від найбільшого тегу `vX.Y.Z` або нічого.

Нічого не друкує, якщо тегів `vX.Y.Z` ще нема (стартовий тег ставить Влад) або HEAD уже
має такий тег. Теги іншого формату (`v2`, `foo`, `v2.0.0-rc1`) ігноруються.
Запуск у git-репо (cwd): scripts/next_tag.py
"""
from __future__ import annotations

import re
import subprocess

_SEMVER = re.compile(r"v(\d+)\.(\d+)\.(\d+)")


def _semver_tags(*git_args: str) -> list[tuple[int, int, int]]:
    out = subprocess.run(["git", "tag", "--list", *git_args], check=True,
                         capture_output=True, text=True).stdout
    found = (_SEMVER.fullmatch(t) for t in out.split())
    return [tuple(map(int, m.groups())) for m in found if m]


def next_tag() -> str:
    tags = _semver_tags("v*")
    if not tags or _semver_tags("v*", "--points-at", "HEAD"):
        return ""
    major, minor, patch = max(tags)
    return f"v{major}.{minor}.{patch + 1}"


def main() -> int:
    print(next_tag())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
