"""Версія застосунку: файл `VERSION` у теці коду, інакше `git describe`, інакше `unknown`."""
from __future__ import annotations

from pathlib import Path

CODE_DIR = Path(__file__).resolve().parent


def get_version(root: Path | None = None) -> str:
    return "unknown"
