"""Версія застосунку: файл `VERSION` у теці коду, інакше `git describe`, інакше `unknown`."""
from __future__ import annotations

import subprocess
from pathlib import Path

CODE_DIR = Path(__file__).resolve().parent


def get_version(root: Path | None = None) -> str:
    root = (root or CODE_DIR).resolve()
    try:
        from_file = (root / "VERSION").read_text(encoding="utf-8").strip()
    except OSError:
        from_file = ""
    if from_file:
        return from_file
    # Прод працює під іншим юзером, ніж власник чекауту: без safe.directory git
    # відмовляє («dubious ownership»). Параметр -c діє лише для цього виклику.
    cmd = ["git", "-c", f"safe.directory={root}", "describe", "--tags", "--always"]
    try:
        res = subprocess.run(cmd, cwd=root, capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return "unknown"
    return res.stdout.strip() if res.returncode == 0 and res.stdout.strip() else "unknown"
