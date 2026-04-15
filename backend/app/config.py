"""환경변수 로드 및 설정"""
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Settings:
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")

    CLAUDE_MODEL: str = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-5")
    CLAUDE_MAX_TOKENS: int = int(os.getenv("CLAUDE_MAX_TOKENS", "8192"))

    TTS_MODEL: str = os.getenv("TTS_MODEL", "tts-1")
    TTS_VOICE: str = os.getenv("TTS_VOICE", "nova")

    BACKEND_HOST: str = os.getenv("BACKEND_HOST", "0.0.0.0")
    BACKEND_PORT: int = int(os.getenv("BACKEND_PORT", "9000"))
    FRONTEND_URL: str = os.getenv("FRONTEND_URL", "http://localhost:3002")

    CACHE_DB_PATH: str = os.getenv("CACHE_DB_PATH", str(BASE_DIR / "cache" / "translations.db"))
    AUDIO_CACHE_DIR: str = os.getenv("AUDIO_CACHE_DIR", str(BASE_DIR / "audio_cache"))


settings = Settings()

Path(settings.CACHE_DB_PATH).parent.mkdir(parents=True, exist_ok=True)
Path(settings.AUDIO_CACHE_DIR).mkdir(parents=True, exist_ok=True)
