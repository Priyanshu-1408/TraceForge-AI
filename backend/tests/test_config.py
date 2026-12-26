from pathlib import Path

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_settings_defaults_without_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CORS_ORIGINS", raising=False)
    monkeypatch.delenv("LOG_LEVEL", raising=False)
    settings = Settings(_env_file=None)
    assert settings.cors_origins == ["http://localhost:3000"]
    assert settings.log_level == "INFO"


def test_environment_overrides_dotenv(monkeypatch: pytest.MonkeyPatch) -> None:
    env_file = Path(__file__).resolve().parents[1] / ".env.example"
    monkeypatch.delenv("CORS_ORIGINS", raising=False)
    monkeypatch.delenv("LOG_LEVEL", raising=False)
    assert Settings(_env_file=env_file).cors_origins == ["http://localhost:3000"]
    monkeypatch.setenv("CORS_ORIGINS", '["https://dev.example","http://localhost:8080"]')
    monkeypatch.setenv("LOG_LEVEL", "WARNING")
    settings = Settings(_env_file=env_file)
    assert settings.log_level == "WARNING"
    assert settings.cors_origins == ["https://dev.example", "http://localhost:8080"]
    monkeypatch.setenv("CORS_ORIGINS", "[]")
    assert Settings(_env_file=env_file).cors_origins == []


@pytest.mark.parametrize(
    "origin",
    [
        "*",
        "https://*.example",
        "file:///tmp",
        "https://web.example/path",
        "https://u:p@web.example",
    ],
)
def test_cors_rejects_unsafe_origins(origin: str) -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, cors_origins=[origin])
