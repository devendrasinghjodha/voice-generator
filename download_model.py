from __future__ import annotations

"""One-time model download for full offline use.

Run:
  python download_model.py

This downloads XTTS v2 into ./models (set via TTS_HOME).
"""

from backend.paths import ensure_env_defaults
from backend.tts_engine import get_tts


def main() -> None:
    ensure_env_defaults()
    _ = get_tts()
    print("XTTS v2 is ready (cached locally).")


if __name__ == "__main__":
    main()
