from __future__ import annotations

import os
import sys
from pathlib import Path


def app_root() -> Path:
    """Return the root folder containing app data (voices/models/outputs).

    Works in normal Python runs and when packaged via PyInstaller.
    """

    # When bundled, files live under sys._MEIPASS, but we want writable data
    # to sit next to the executable.
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent

    # Development: repo root is parent of this backend folder
    return Path(__file__).resolve().parents[1]


def ensure_env_defaults() -> None:
    """Pin Coqui cache/model dirs into our local ./models folder."""

    root = app_root()
    models_dir = root / "models"
    models_dir.mkdir(parents=True, exist_ok=True)

    # Coqui TTS respects TTS_HOME.
    os.environ.setdefault("TTS_HOME", str(models_dir))
