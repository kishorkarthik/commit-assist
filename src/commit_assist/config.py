import os
from dataclasses import dataclass

PRESETS = {
    "gemini": (
        "https://generativelanguage.googleapis.com/v1beta/openai/",
        "GEMINI_API_KEY",
    ),
    "local": ("http://localhost:11434/v1", None),  # Ollama's OpenAI-compatible endpoint
}


@dataclass(frozen=True)
class Config:
    base_url: str
    api_key: str
    model: str


def load_config() -> Config:
    name = os.environ.get("COMMIT_ASSIST_PROVIDER", "gemini")
    base_url, key_var = PRESETS[name]
    base_url = os.environ.get("COMMIT_ASSIST_BASE_URL", base_url)
    api_key = (
        os.environ[key_var] if key_var else "ollama"
    )  # client needs a non-empty string
    return Config(base_url, api_key, os.environ["COMMIT_ASSIST_MODEL"])
