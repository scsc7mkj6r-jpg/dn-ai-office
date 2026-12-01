"""Settings loaded from the .env file (no extra dependencies)."""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUTPUT = DATA / "videos"
WORK = DATA / "work"
for _d in (DATA, OUTPUT, WORK):
    _d.mkdir(parents=True, exist_ok=True)


def _load_env() -> None:
    env = ROOT / ".env"
    if not env.exists():
        return
    for line in env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_env()


def get(key: str, default: str = "") -> str:
    return os.environ.get(key, default).strip()


def flag(key: str, default: bool = False) -> bool:
    value = get(key)
    if not value:
        return default
    return value.lower() in ("1", "true", "yes", "on", "иә")


# --- AI "brain" (any OpenAI-compatible endpoint) ---
LLM_PROVIDERS = []
for _i in ("", "_2", "_3"):
    _url = get(f"LLM_BASE_URL{_i}")
    _local = "localhost" in _url or "127.0.0.1" in _url
    if _url and (get(f"LLM_API_KEY{_i}") or _local):  # skip providers whose key is still empty
        LLM_PROVIDERS.append({
            "base_url": _url.rstrip("/"),
            "api_key": get(f"LLM_API_KEY{_i}"),
            "model": get(f"LLM_MODEL{_i}"),
        })

# --- Media ---
PEXELS_API_KEY = get("PEXELS_API_KEY")
TRENDS_GEO = get("TRENDS_GEO", "KZ")
FFMPEG = get("FFMPEG_PATH", "ffmpeg")
FFPROBE = get("FFPROBE_PATH", "ffprobe")

# --- Publishing ---
TELEGRAM_BOT_TOKEN = get("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = get("TELEGRAM_CHAT_ID")
YOUTUBE_CLIENT_SECRET_FILE = ROOT / get("YOUTUBE_CLIENT_SECRET_FILE", "client_secret.json")
YOUTUBE_TOKEN_FILE = DATA / "youtube_token.json"
YOUTUBE_PRIVACY = get("YOUTUBE_PRIVACY", "private")

# --- Behaviour ---
AUTO_PUBLISH = flag("AUTO_PUBLISH", False)
COMMENT_AUTO_REPLY = flag("COMMENT_AUTO_REPLY", False)
AUTOPILOT_INTERVAL_MIN = int(get("AUTOPILOT_INTERVAL_MIN", "180") or 180)
PORT = int(get("PORT", "8765") or 8765)


def status() -> dict:
    """Which services are configured (shown in the office UI)."""
    return {
        "llm": bool(LLM_PROVIDERS),
        "pexels": bool(PEXELS_API_KEY),
        "telegram": bool(TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID),
        "youtube": YOUTUBE_TOKEN_FILE.exists(),
        "youtube_secret": YOUTUBE_CLIENT_SECRET_FILE.exists(),
        "tiktok": False,
        "instagram": False,
        "auto_publish": AUTO_PUBLISH,
        "comment_auto_reply": COMMENT_AUTO_REPLY,
    }
