from __future__ import annotations

import threading
from dataclasses import dataclass

from .paths import ensure_env_defaults


@dataclass(frozen=True)
class TTSConfig:
    model_name: str = "tts_models/multilingual/multi-dataset/xtts_v2"
    use_gpu: bool = False


_tts_instance = None
_tts_lock = threading.Lock()


def get_tts(config: TTSConfig | None = None):
    """Singleton XTTS loader.

    First call may download the model into ./models (internet required once).
    Subsequent runs are fully offline.
    """

    global _tts_instance
    if _tts_instance is not None:
        return _tts_instance

    with _tts_lock:
        if _tts_instance is not None:
            return _tts_instance

        ensure_env_defaults()
        cfg = config or TTSConfig()
        try:
            from TTS.api import TTS  # type: ignore
        except ModuleNotFoundError as e:
            raise ModuleNotFoundError(
                "Coqui TTS is not installed. Install it after installing Microsoft C++ Build Tools on Windows. "
                "See README.md for setup steps."
            ) from e

        # Coqui will cache under TTS_HOME.
        _tts_instance = TTS(model_name=cfg.model_name, gpu=cfg.use_gpu)
        return _tts_instance
