"""Tests for platform configuration loading."""

from mediflow.platform.config import Settings


def test_settings_defaults() -> None:
    settings = Settings()
    assert settings.app_name == "MediFlow AI"
    assert settings.cors_origins == ["http://localhost:3000"]


def test_cors_origins_parses_comma_separated() -> None:
    settings = Settings(cors_origins="http://localhost:3000, https://app.example.com")
    assert settings.cors_origins == [
        "http://localhost:3000",
        "https://app.example.com",
    ]
