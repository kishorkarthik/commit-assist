# tests/test_config.py
from commit_assist.config import load_config


def test_base_url_override(monkeypatch):
    monkeypatch.setenv("COMMIT_ASSIST_PROVIDER", "local")
    monkeypatch.setenv("COMMIT_ASSIST_MODEL", "m")
    monkeypatch.setenv("COMMIT_ASSIST_BASE_URL", "http://example:11434/v1")
    assert load_config().base_url == "http://example:11434/v1"

def test_preset_used_without_override(monkeypatch):
    monkeypatch.setenv("COMMIT_ASSIST_PROVIDER", "local")
    monkeypatch.setenv("COMMIT_ASSIST_MODEL", "m")
    monkeypatch.delenv("COMMIT_ASSIST_BASE_URL", raising=False)
    assert load_config().base_url == "http://localhost:11434/v1"