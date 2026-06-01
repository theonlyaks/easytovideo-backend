# EasyToVideo Backend

FastAPI / Flask backend powering [EasyToVideo](https://easytovideo.com) — the AI service layer that takes raw user inputs (audio, images, prompts) and produces edited, captioned, dubbed short-form video. Orchestrates OpenAI Assistants, Whisper transcription, ElevenLabs voice synthesis, Stable Diffusion image generation, and the in-house [etv-video-editor](../etv-video-editor) rendering engine.

## What it does

- **Effect & segment AI** (`app/services/assistant_service.py`, `app/core/effects_ai.py`, `app/services/global_theme_analyzer.py`) — OpenAI Assistants choose per-segment effects and analyze segment intent.
- **Whisper transcription** (`app/core/whisper_transcribe.py`, `app/services/whisper_service.py`) — speech-to-text with word-level timestamps for caption rendering.
- **Subtitle pipeline** (`app/core/subtitle_ai.py`, `app/services/subtitle_processor.py`) — styled, animated captions burned onto video.
- **Audio AI** (`app/core/audio_ai.py`, `app/services/audio_ai_service.py`, `app/services/audio_service.py`) — music selection, ducking, voiceover mixing.
- **Voice synthesis** (`app/services/elvenlab_scribe_service.py`) — ElevenLabs voiceovers and dubbing.
- **Translation** (`app/services/translation_service.py`) — multilingual captions and dubs.
- **Video engine** (`app/services/video_engine.py`, `app/services/video_processor_service.py`) — composes the final render via `etv-video-editor`.
- **Recommendation** (`app/services/video_recommender.py`) — suggests templates and effects based on input.
- **Billing & subscriptions** (`app/services/credit_service.py`, `app/services/subscription_service.py`) — credit accounting and tier management.
- **Firebase / Storage** (`app/services/firebase_service.py`, `app/services/storage_service.py`) — Firestore state, Cloud Storage for media, signed URL delivery.
- **Serverless adapter** (`serverless.py`) — Beam.cloud deployment entrypoint.

## Tech stack

FastAPI · Flask · OpenAI (Chat Completions + Assistants) · Whisper · ElevenLabs · Stable Diffusion · MoviePy · OpenCV · Firebase Admin · Google Cloud Storage · Pydantic v2 · Beam

## Getting started

```bash
# 1. Install
pip install -r requirements.txt
# system deps: ffmpeg

# 2. Configure
cp .env.example .env
# Fill in OPENAI_API_KEY, OPENAI_ASSISTANT_*, ELEVEN_LABS_API_KEY,
# STABLE_DIFFUSION_API_KEY
# Place serviceAccountKey.json at app/credentials/serviceAccountKey.json

# 3. Run
python run.py
```

The server starts on `http://localhost:5000`.

## Project layout

```
easytovideo-backend/
├── run.py                  # Local FastAPI/uvicorn entry
├── serverless.py           # Beam serverless entry
├── app/
│   ├── api/                # Routers
│   ├── core/               # AI primitives (effects, subtitles, whisper, audio)
│   ├── services/           # Business services per domain
│   ├── db/                 # Firestore access
│   ├── models/             # Pydantic models
│   └── utils/              # Config, logger, helpers
├── assets/                 # Fonts and rendering assets
├── requirements.txt
└── .env.example
```

## Notes

- All secrets load from `.env` (gitignored). `.env.example` documents required keys.
- `app/credentials/` (Firebase service account) is gitignored.
- `etv-video-editor` is imported as a dependency; install it editable or from your registry of choice.
- Runtime artifacts (`output/`, `downloads/`, `temp/`, `logs/`) are gitignored.
