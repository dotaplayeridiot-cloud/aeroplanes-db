"""Клиенты API: Nominatim (координаты стран) и OpenSky (самолёты)."""

import time
from abc import ABC, abstractmethod
from typing import Any

import requests

from src.models import Aeroplane, Country

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
OPENSKY_URL = "https://opensky-network.org/api/states/all"
USER_AGENT = "skypro-aeroplanes-db/1.0"


class BaseAPI(ABC):
    """Абстрактный клиент географического API."""

    @abstractmethod
    def get_country(self, name: str) -> Country:
        """Вернуть страну с координатами её прямоугольника."""

    @abstractmethod
    def get_aeroplanes(self, country: Country) -> list[Aeroplane]:
        """Вернуть самолёты в воздушном пространстве страны."""


class AeroplanesAPI(BaseAPI):
    """Реализация API на библиотеке requests."""

    def __init__(
        self,
        timeout: float = 15.0,
        pause: float = 1.1,
        session: requests.Session | None = None,
    ) -> None:
        """Создать клиент с таймаутом, паузой между запросами и сессией."""
        self.timeout = timeout
        self.pause = pause
        self.session = session or requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})

    def _get_json(self, url: str, params: dict[str, Any], action: str) -> Any:
        """Выполнить GET-запрос и вернуть JSON, обернув ошибки в RuntimeError."""
        try:
            response = self.session.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as error:
            raise RuntimeError(f"Не удалось получить {action}: {error}") from error
        except ValueError as error:
            raise RuntimeError(f"Некорректный JSON при получении {action}") from error

    def get_country(self, name: str) -> Country:
        """Получить координаты страны через Nominatim.

        Между запросами выдерживается пауза — сервис ограничивает частоту.
        """
        if not name or not name.strip():
            raise ValueError("Название страны не может быть пустым")

        payload = self._get_json(
            NOMINATIM_URL,
            {"q": name.strip(), "format": "json", "limit": 1},
            "координаты страны",
        )
        country = Country.from_nominatim(name.strip(), payload)
        time.sleep(self.pause)
        return country

    def get_aeroplanes(self, country: Country) -> list[Aeroplane]:
        """Получить самолёты в прямоугольнике страны через OpenSky.

        Некорректные записи пропускаются, пустой ответ даёт пустой список.
        """
        payload = self._get_json(
            OPENSKY_URL,
            {
                "lamin": country.south,
                "lamax": country.north,
                "lomin": country.west,
                "lomax": country.east,
            },
            "данные о самолётах",
        )
        time.sleep(self.pause)

        states = payload.get("states") if isinstance(payload, dict) else None
        if not states:
            return []

        aeroplanes: list[Aeroplane] = []
        for state in states:
            try:
                aeroplanes.append(Aeroplane.from_opensky(state))
            except ValueError:
                continue
        return aeroplanes
