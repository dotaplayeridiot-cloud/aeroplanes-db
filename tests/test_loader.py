"""Проверки загрузчика стран и самолётов."""

from typing import Any

from src.api import BaseAPI
from src.loader import load_countries
from src.models import Aeroplane, Country


class FakeAPI(BaseAPI):
    """API-заглушка, отдающая фиксированные данные."""

    def __init__(self) -> None:
        """Подготовить журнал вызовов."""
        self.calls: list[str] = []

    def get_country(self, name: str) -> Country:
        """Вернуть страну с условными координатами."""
        self.calls.append(f"country:{name}")
        return Country(name, 0.0, 1.0, 0.0, 1.0)

    def get_aeroplanes(self, country: Country) -> list[Aeroplane]:
        """Вернуть два самолёта для любой страны."""
        self.calls.append(f"aeroplanes:{country.name}")
        return [
            Aeroplane("a1", "UAL1", "United States", 250.0, 10000.0, 1.0, 2.0, False),
            Aeroplane("a2", "IBE2", "Spain", 200.0, 8000.0, 1.0, 2.0, False),
        ]


class FakeDB:
    """Заглушка DBManager, записывающая вызовы."""

    def __init__(self) -> None:
        """Подготовить журнал."""
        self.calls: list[tuple[str, Any]] = []

    def insert_countries(self, countries: list[Country]) -> int:
        """Записать вызов вставки стран."""
        self.calls.append(("countries", [country.name for country in countries]))
        return len(countries)

    def insert_aeroplanes(self, country: Country, aeroplanes: list[Aeroplane]) -> int:
        """Записать вызов вставки самолётов."""
        self.calls.append(("aeroplanes", country.name, len(aeroplanes)))
        return len(aeroplanes)


def test_load_countries() -> None:
    """Загрузчик сохраняет страны и самолёты и возвращает сводку."""
    api = FakeAPI()
    db = FakeDB()

    summary = load_countries(db, api, ["Spain", "Germany"])

    assert summary == {"Spain": 2, "Germany": 2}
    assert db.calls == [
        ("countries", ["Spain"]),
        ("aeroplanes", "Spain", 2),
        ("countries", ["Germany"]),
        ("aeroplanes", "Germany", 2),
    ]
    assert api.calls == ["country:Spain", "aeroplanes:Spain", "country:Germany", "aeroplanes:Germany"]
