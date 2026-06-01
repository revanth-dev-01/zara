"""Load config from ~/zara/config.toml and .env, create data dirs on first run."""
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

# Load .env from backend dir
load_dotenv(Path(__file__).parent / ".env")

# Use tomllib (Python 3.11+) or fall back to tomli
if sys.version_info >= (3, 11):
    import tomllib
else:
    try:
        import tomllib  # type: ignore
    except ImportError:
        tomllib = None  # type: ignore


ZARA_ROOT = Path.home() / "zara"


def _load_toml() -> dict:
    cfg_path = ZARA_ROOT / "config.toml"
    if cfg_path.exists() and tomllib:
        with open(cfg_path, "rb") as f:
            return tomllib.load(f)
    return {}


def _write_default_toml():
    cfg_path = ZARA_ROOT / "config.toml"
    if cfg_path.exists():
        return
    cfg_path.write_text(
        '[api_keys]\nopenai = ""\npicovoice = ""\n\n'
        '[voice]\nwake_word_path = ""\n\n'
        '[llm]\ndefault_model = "gpt-4.1-mini"\n\n'
        '[preferences]\nuser_name = ""\nfollow_up_timeout_seconds = 4\nmorning_briefing_enabled = true\nstartup_with_os = true\n'
    )


def _ensure_dirs():
    for subdir in ("tasks", "logs", "briefings"):
        (ZARA_ROOT / subdir).mkdir(parents=True, exist_ok=True)


@dataclass
class Settings:
    # API keys (env vars take precedence over config.toml)
    openai_api_key: str = ""
    picovoice_access_key: str = ""

    # LLM
    default_model: str = ""  # empty = use DEFAULT_MODEL from llm.py

    # Voice
    wake_word_path: str = ""

    # Preferences
    user_name: str = ""
    follow_up_timeout_seconds: int = 4
    morning_briefing_enabled: bool = True

    # Paths
    zara_root: Path = field(default_factory=lambda: ZARA_ROOT)


def _build_settings() -> Settings:
    _ensure_dirs()
    _write_default_toml()
    toml = _load_toml()

    keys = toml.get("api_keys", {})
    voice = toml.get("voice", {})
    llm = toml.get("llm", {})
    prefs = toml.get("preferences", {})

    return Settings(
        openai_api_key=os.getenv("OPENAI_API_KEY") or keys.get("openai", ""),
        picovoice_access_key=os.getenv("PICOVOICE_ACCESS_KEY") or keys.get("picovoice", ""),
        default_model=llm.get("default_model", ""),
        wake_word_path=voice.get("wake_word_path", ""),
        user_name=prefs.get("user_name", ""),
        follow_up_timeout_seconds=int(prefs.get("follow_up_timeout_seconds", 5)),
        morning_briefing_enabled=bool(prefs.get("morning_briefing_enabled", True)),
    )


settings = _build_settings()
