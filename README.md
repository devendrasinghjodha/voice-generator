# AI Voice Studio (Offline XTTS v2 Desktop App)

Local ElevenLabs-style voice generator that runs **100% offline after one-time model download**.

## Folder layout

- `backend/` FastAPI server + XTTS loader
- `frontend/` UI (served locally by backend)
- `voices/` your voice samples (WAV/MP3/FLAC)
- `models/` cached XTTS model (auto-downloaded once)
- `outputs/` generated WAV + `history.json`

## 1) One-time setup (internet required once)

1. Install **Python 3.10+**.
2. Install base dependencies:

   `pip install -r requirements.txt`

3. Install Coqui TTS (XTTS v2)

   Windows note: if you see `Microsoft Visual C++ 14.0 or greater is required`, install **Microsoft C++ Build Tools**:
   - https://visualstudio.microsoft.com/visual-cpp-build-tools/

   Then:

   `pip install -r requirements-tts.txt`

4. Install PyTorch if needed (recommended):

   - CPU: https://pytorch.org/get-started/locally/
   - NVIDIA GPU: install the CUDA build from the same selector

5. Download the XTTS v2 model once:

   `python download_model.py`

After this, the app works offline forever.

## 2) Add voice samples

Put short samples here (5–30 seconds recommended):

- `voices/male/alex.wav`
- `voices/female/sara.wav`
- `voices/narrator/deep.wav`

## 3) Run (Desktop)

`python app.py`

## 4) Run (Backend only)

`python -m backend.server`

Then open: http://127.0.0.1:8000

## Build an EXE (Windows)

Packaging TTS + Torch is heavy; **onedir** builds are most reliable.

1. Install PyInstaller:

   `pip install pyinstaller`

2. Build:

   `pyinstaller --noconfirm --clean --onedir --name AI_Voice_Studio app.py --add-data "frontend;frontend" --add-data "voices;voices" --add-data "models;models" --add-data "outputs;outputs"`

The result will be in `dist/AI_Voice_Studio/AI_Voice_Studio.exe`.

## Safety

Use only voices you own or have permission to use. No impersonation.
