"""Проверки конфигурации из переменных окружения."""

import pytest

from src.config import DEFAULT_COUNTRIES, AppConfig, DatabaseConfig

DB_ENV = ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD")


def test_database_config_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Параметры БД читаются из окружения."""
    monkeypatch.setenv("DB_HOST", "db.example")
    monkeypatch.setenv("DB_PORT", "6543")
    monkeypatch.setenv("DB_NAME", "aviation")
    monkeypatch.setenv("DB_USER", "simple")
    monkeypatch.setenv("DB_PASSWORD", "secret")

    config = DatabaseConfig.from_env()

    assert (config.host, config.port, config.name, config.user, config.password) == (
        "db.example",
        6543,
        "aviation",
        "simple",
        "secret",
    )
    assert config.as_psycopg2_kwargs() == {
        "host": "db.example",
        "port": 6543,
        "dbname": "aviation",
        "user": "simple",
        "password": "secret",
    }


def test_database_config_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    """Без переменных окружения используются значения по умолчанию."""
    for name in DB_ENV:
        monkeypatch.delenv(name, raising=False)

    config = DatabaseConfig.from_env()

    assert config.host == "localhost"
    assert config.port == 5432
    assert config.name == "aviation"


def test_app_config_countries(monkeypatch: pytest.MonkeyPatch) -> None:
    """Список стран переопределяется переменной COUNTRIES."""
    monkeypatch.setenv("COUNTRIES", "Spain, Portugal ,France")

    config = AppConfig.from_env()

    assert config.countries == ["Spain", "Portugal", "France"]


def test_app_config_default_countries(monkeypatch: pytest.MonkeyPatch) -> None:
    """Без COUNTRIES берётся список по умолчанию."""
    monkeypatch.delenv("COUNTRIES", raising=False)

    assert AppConfig.from_env().countries == DEFAULT_COUNTRIES


def test_app_config_timeouts(monkeypatch: pytest.MonkeyPatch) -> None:
    """Таймаут и пауза читаются из окружения."""
    monkeypatch.setenv("API_TIMEOUT", "30")
    monkeypatch.setenv("API_PAUSE", "0.5")

    config = AppConfig.from_env()

    assert config.timeout == 30.0
    assert config.pause == 0.5
