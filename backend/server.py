from __future__ import annotations

import os
import uuid
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .history import HistoryItem, append_history, history_to_json, read_history, utc_now_iso
from .paths import app_root, ensure_env_defaults
from .tts_engine import get_tts


env_defaults_loaded = False


def _init_env_once() -> None:
    global env_defaults_loaded
    if env_defaults_loaded:
        return
    ensure_env_defaults()
    env_defaults_loaded = True


class GenerateRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    category: str
    voice: str
    language: str = "en"


app = FastAPI(title="AI Voice Studio", version="0.1.0")

# Allow the local pywebview and file:// dev cases.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"] ,
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/api/voices")
def list_voices():
    root = app_root()
    voice_dir = root / "voices"

    if not voice_dir.exists():
        return {}

    data: dict[str, list[str]] = {}
    for folder in sorted([p for p in voice_dir.iterdir() if p.is_dir()]):
        voices = sorted([p.name for p in folder.iterdir() if p.is_file() and p.suffix.lower() in {".wav", ".mp3", ".flac"}])
        data[folder.name] = voices
    return data


def _safe_voice_path(category: str, voice: str) -> Path:
    root = app_root()
    voice_dir = (root / "voices" / category).resolve()
    candidate = (voice_dir / voice).resolve()

    if not str(candidate).startswith(str(voice_dir)):
        raise HTTPException(status_code=400, detail="Invalid voice path")

    if not candidate.exists():
        raise HTTPException(status_code=404, detail="Voice file not found")

    return candidate


def _outputs_dir_for_today() -> Path:
    root = app_root()
    today = datetime.now()
    out_dir = root / "outputs" / str(today.year) / today.strftime("%b").lower()
    out_dir.mkdir(parents=True, exist_ok=True)
    return out_dir


@app.get("/api/history")
def get_history(limit: int = 50):
    root = app_root()
    history_path = root / "outputs" / "history.json"
    items = read_history(history_path)
    return {"items": history_to_json(items[: max(1, min(limit, 200))])}


@app.post("/api/generate")
def generate(req: GenerateRequest):
    _init_env_once()

    speaker = _safe_voice_path(req.category, req.voice)

    # Lazily load model (first run may download)
    try:
        tts = get_tts()
    except ModuleNotFoundError as e:
        raise HTTPException(
            status_code=503,
            detail=str(e),
        )

    file_id = str(uuid.uuid4())
    out_dir = _outputs_dir_for_today()
    output_path = out_dir / f"{file_id}.wav"

    try:
        tts.tts_to_file(
            text=req.text,
            speaker_wav=str(speaker),
            file_path=str(output_path),
            language=req.language,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"TTS generation failed: {e}")

    history_path = app_root() / "outputs" / "history.json"
    append_history(
        history_path,
        HistoryItem(
            id=file_id,
            created_at=utc_now_iso(),
            text=req.text,
            category=req.category,
            voice=req.voice,
            language=req.language,
            output_path=str(output_path.relative_to(app_root())).replace("\\", "/"),
        ),
    )

    return {
        "id": file_id,
        "file": str(output_path.relative_to(app_root())).replace("\\", "/"),
        "download_url": f"/api/download/{file_id}",
        "stream_url": f"/api/audio/{file_id}",
    }


def _find_output_by_id(file_id: str) -> Path:
    root = app_root()
    base = root / "outputs"
    if not base.exists():
        raise HTTPException(status_code=404, detail="No outputs")

    # Search shallow (year/month) for {id}.wav
    target_name = f"{file_id}.wav"
    matches = list(base.rglob(target_name))
    if not matches:
        raise HTTPException(status_code=404, detail="File not found")

    # Prefer the most recently modified match.
    matches.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return matches[0]


@app.get("/api/audio/{file_id}")
def stream_audio(file_id: str):
    path = _find_output_by_id(file_id)
    return FileResponse(path, media_type="audio/wav", filename=path.name)


@app.get("/api/download/{file_id}")
def download_audio(file_id: str):
    path = _find_output_by_id(file_id)
    return FileResponse(path, media_type="application/octet-stream", filename=path.name)


@app.get("/")
def index():
    # Serve the bundled frontend as a file response.
    root = app_root()
    index_path = root / "frontend" / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="Frontend not found")
    return FileResponse(index_path)


@app.get("/style.css")
def style():
    root = app_root()
    p = root / "frontend" / "style.css"
    if not p.exists():
        raise HTTPException(status_code=404, detail="style.css not found")
    return FileResponse(p)


@app.get("/app.js")
def app_js():
    root = app_root()
    p = root / "frontend" / "app.js"
    if not p.exists():
        raise HTTPException(status_code=404, detail="app.js not found")
    return FileResponse(p)


# Helpful for local dev: `python -m backend.server`
if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("AIVS_PORT", "8000"))
    uvicorn.run("backend.server:app", host="127.0.0.1", port=port, reload=False)
