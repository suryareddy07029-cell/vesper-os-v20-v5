import os
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")


class Settings:
    HOST: str = "0.0.0.0"
    PORT: int = 8765
    PAIRING_PIN: str = ""
    WAKE_WORDS = ["vesper", "jarvis"]

    DEFAULT_BRAIN: str = "ollama_local"
    OLLAMA_BASE_URL: str = "http://127.0.0.1:11434"
    OLLAMA_LOCAL_MODEL: str = "qwen3.5:9b"
    OLLAMA_UNCENSORED_MODEL: str = "qwen3.8:27b-uncensored"

    OPENROUTER_API_KEY: str = ""
    OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"
    OPENROUTER_DEFAULT_MODEL: str = "openrouter/free"
    LITELLM_BASE_URL: str = ""

    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "openai/gpt-oss-120b"

    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-sonnet-4-5"
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o"
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    GEMINI_IMAGE_MODEL: str = "gemini-3.1-flash-lite-image"
    TRIPO_API_KEY: str = ""

    ELEVENLABS_API_KEY: str = ""
    DEEPGRAM_API_KEY: str = ""
    TAVILY_API_KEY: str = ""
    BRAVE_SEARCH_API_KEY: str = ""
    REPLICATE_API_TOKEN: str = ""
    FAL_KEY: str = ""
    HF_TOKEN: str = ""

    VOICE_ENGINE: str = "browser"
    VOICE_NAME: str = "en-GB-RyanNeural"

    MCP_SERVER_URL: str = ""
    MCP_API_KEY: str = ""

    HOME_ASSISTANT_URL: str = ""
    HOME_ASSISTANT_TOKEN: str = ""

    AI_VIDEO_PROVIDER: str = "veo"
    AI_VIDEO_API_KEY: str = ""
    AI_IMAGE_API_KEY: str = ""

    TRADING_MODE: str = "paper"
    TRADING_MAX_ORDER_USD: float = 500.0
    ALPACA_API_KEY: str = ""
    ALPACA_SECRET_KEY: str = ""
    ALPACA_BASE_URL: str = "https://paper-api.alpaca.markets"

    PROACTIVE_INTERVAL_SEC: int = 60

    VAULT_DIR: Path = (ROOT_DIR / "vault").resolve()
    SAFE_FILES_DIR: Path = (ROOT_DIR / "workspace_files").resolve()
    EXPORTS_DIR: Path = (ROOT_DIR / "exports").resolve()
    DATA_DIR: Path = (ROOT_DIR / "data").resolve()
    MEMORY_FILE: Path = (ROOT_DIR / "data" / "memory.json").resolve()
    ROUTINES_FILE: Path = (ROOT_DIR / "data" / "routines.json").resolve()
    TRADES_LOG_FILE: Path = (ROOT_DIR / "data" / "trades.json").resolve()
    API_KEYS_FILE: Path = (ROOT_DIR / "data" / "api_keys.json").resolve()

    def reload_from_env(self) -> None:
        self.HOST = os.getenv("VESPER_HOST", "0.0.0.0")
        self.PORT = int(os.getenv("VESPER_PORT", "8765"))
        self.PAIRING_PIN = os.getenv("VESPER_PAIRING_PIN", "").strip()
        self.WAKE_WORDS = [w.strip().lower() for w in os.getenv("VESPER_WAKE_WORDS", "vesper,jarvis").split(",") if w.strip()]

        self.DEFAULT_BRAIN = os.getenv("VESPER_DEFAULT_BRAIN", "ollama_local")
        self.OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
        self.OLLAMA_LOCAL_MODEL = os.getenv("OLLAMA_LOCAL_MODEL", "qwen3.5:9b")
        self.OLLAMA_UNCENSORED_MODEL = os.getenv("OLLAMA_UNCENSORED_MODEL", "qwen3.8:27b-uncensored")

        self.OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "").strip()
        self.OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1").rstrip("/")
        self.OPENROUTER_DEFAULT_MODEL = os.getenv("OPENROUTER_DEFAULT_MODEL", "openrouter/free").strip()
        self.LITELLM_BASE_URL = os.getenv("LITELLM_BASE_URL", "").strip().rstrip("/")

        self.GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
        self.GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip()

        self.ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "").strip()
        self.ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-5").strip()
        self.OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
        self.OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o").strip()
        self.GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
        self.GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
        self.GEMINI_IMAGE_MODEL = os.getenv("GEMINI_IMAGE_MODEL", "gemini-3.1-flash-lite-image").strip()
        self.TRIPO_API_KEY = os.getenv("TRIPO_API_KEY", "").strip()

        self.ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY", "").strip()
        self.DEEPGRAM_API_KEY = os.getenv("DEEPGRAM_API_KEY", "").strip()
        self.TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "").strip()
        self.BRAVE_SEARCH_API_KEY = os.getenv("BRAVE_SEARCH_API_KEY", "").strip()
        self.REPLICATE_API_TOKEN = os.getenv("REPLICATE_API_TOKEN", "").strip()
        self.FAL_KEY = os.getenv("FAL_KEY", "").strip()
        self.HF_TOKEN = os.getenv("HF_TOKEN", "").strip()

        self.VOICE_ENGINE = os.getenv("VESPER_VOICE_ENGINE", "browser")
        self.VOICE_NAME = os.getenv("VESPER_VOICE_NAME", "en-GB-RyanNeural")

        self.MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "").rstrip("/")
        self.MCP_API_KEY = os.getenv("MCP_API_KEY", "").strip()

        self.HOME_ASSISTANT_URL = os.getenv("HOME_ASSISTANT_URL", "").rstrip("/")
        self.HOME_ASSISTANT_TOKEN = os.getenv("HOME_ASSISTANT_TOKEN", "").strip()

        self.AI_VIDEO_PROVIDER = os.getenv("AI_VIDEO_PROVIDER", "veo")
        self.AI_VIDEO_API_KEY = os.getenv("AI_VIDEO_API_KEY", "").strip()
        self.AI_IMAGE_API_KEY = os.getenv("AI_IMAGE_API_KEY", "").strip()

        self.TRADING_MODE = os.getenv("TRADING_MODE", "paper").lower()
        self.TRADING_MAX_ORDER_USD = float(os.getenv("TRADING_MAX_ORDER_USD", "500"))
        self.ALPACA_API_KEY = os.getenv("ALPACA_API_KEY", "").strip()
        self.ALPACA_SECRET_KEY = os.getenv("ALPACA_SECRET_KEY", "").strip()
        self.ALPACA_BASE_URL = os.getenv("ALPACA_BASE_URL", "https://paper-api.alpaca.markets").rstrip("/")
        self.PROACTIVE_INTERVAL_SEC = int(os.getenv("PROACTIVE_INTERVAL_SEC", "60"))


settings = Settings()
settings.reload_from_env()
for d in (settings.DATA_DIR, settings.SAFE_FILES_DIR, settings.EXPORTS_DIR, settings.VAULT_DIR):
    d.mkdir(parents=True, exist_ok=True)
