"""Конфигурация приложения: параметры БД, список стран и таймауты API."""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[1]
ENV_PATH = BASE_DIR / ".env"
SCHEMA_PATH = BASE_DIR / "sql" / "schema.sql"

load_dotenv(ENV_PATH)

DEFAULT_COUNTRIES = [
    "Spain",
    "Germany",
    "France",
    "Italy",
    "Portugal",
    "Poland",
    "Austria",
    "Belgium",
    "Netherlands",
    "Switzerland",
]


@dataclass(frozen=True)
class DatabaseConfig:
    """Параметры подключения к PostgreSQL."""

    host: str = "localhost"
    port: int = 5432
    name: str = "aviation"
    user: str = "postgres"
    password: str = ""

    @classmethod
    def from_env(cls) -> "DatabaseConfig":
        """Собрать параметры подключения из переменных окружения."""
        return cls(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", "5432")),
            name=os.getenv("DB_NAME", "aviation"),
            user=os.getenv("DB_USER", "postgres"),
            password=os.getenv("DB_PASSWORD", ""),
        )

    def as_psycopg2_kwargs(self) -> dict[str, Any]:
        """Вернуть аргументы для psycopg2.connect."""
        return {
            "host": self.host,
            "port": self.port,
            "dbname": self.name,
            "user": self.user,
            "password": self.password,
        }


@dataclass(frozen=True)
class AppConfig:
    """Общие настройки приложения."""

    database: DatabaseConfig = field(default_factory=DatabaseConfig.from_env)
    countries: list[str] = field(default_factory=lambda: list(DEFAULT_COUNTRIES))
    timeout: float = 15.0
    pause: float = 1.1

    @classmethod
    def from_env(cls) -> "AppConfig":
        """Собрать настройки из окружения.

        Список стран можно переопределить переменной ``COUNTRIES``
        (названия через запятую).
        """
        countries_raw = os.getenv("COUNTRIES", "")
        countries = [name.strip() for name in countries_raw.split(",") if name.strip()]
        return cls(
            database=DatabaseConfig.from_env(),
            countries=countries or list(DEFAULT_COUNTRIES),
            timeout=float(os.getenv("API_TIMEOUT", "15")),
            pause=float(os.getenv("API_PAUSE", "1.1")),
        )
