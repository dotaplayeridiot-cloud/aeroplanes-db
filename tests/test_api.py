"""Проверки клиента API Nominatim и OpenSky (сеть замокирована)."""

from typing import Any
from unittest.mock import Mock

import pytest
import requests

from src.api import OPENSKY_URL, AeroplanesAPI
from src.models import Country

BBOX = [{"boundingbox": ["36.0", "43.8", "-9.5", "3.3"]}]
STATE: list[Any] = [
    "abc123",
    "UAL1",
    "United States",
    1,
    2,
    3.5,
    4.5,
    10000.0,
    False,
    250.0,
    90.0,
    0.0,
    None,
    10100.0,
    "1200",
    False,
    0,
]


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch: pytest.MonkeyPatch) -> None:
    """Не ждать паузу между запросами в тестах."""
    monkeypatch.setattr("src.api.time.sleep", lambda seconds: None)


def make_api() -> tuple[AeroplanesAPI, Mock]:
    """Создать клиент с подменённой сессией."""
    api = AeroplanesAPI()
    session = Mock()
    api.session = session
    return api, session


def test_get_country() -> None:
    """Координаты страны берутся из Nominatim."""
    api, session = make_api()
    session.get.return_value = Mock(json=Mock(return_value=BBOX))

    country = api.get_country("Spain")

    assert country == Country("Spain", 36.0, 43.8, -9.5, 3.3)
    assert session.get.call_args.kwargs["params"]["q"] == "Spain"


def test_get_country_empty_name() -> None:
    """Пустое название отклоняется до запроса."""
    api, session = make_api()

    with pytest.raises(ValueError, match="не может быть пустым"):
        api.get_country("   ")

    session.get.assert_not_called()


def test_get_country_not_found() -> None:
    """Пустой ответ Nominatim даёт ValueError."""
    api, session = make_api()
    session.get.return_value = Mock(json=Mock(return_value=[]))

    with pytest.raises(ValueError, match="не найдена"):
        api.get_country("Atlantis")


def test_get_country_network_error() -> None:
    """Ошибка сети оборачивается в RuntimeError."""
    api, session = make_api()
    session.get.side_effect = requests.RequestException("network")

    with pytest.raises(RuntimeError, match="координаты страны"):
        api.get_country("Spain")


def test_get_country_bad_json() -> None:
    """Некорректный JSON оборачивается в RuntimeError."""
    api, session = make_api()
    session.get.return_value = Mock(json=Mock(side_effect=ValueError("bad")))

    with pytest.raises(RuntimeError, match="Некорректный JSON"):
        api.get_country("Spain")


def test_get_aeroplanes() -> None:
    """Самолёты запрашиваются по прямоугольнику страны."""
    api, session = make_api()
    session.get.return_value = Mock(json=Mock(return_value={"states": [STATE]}))

    aeroplanes = api.get_aeroplanes(Country("Spain", 36.0, 43.8, -9.5, 3.3))

    assert len(aeroplanes) == 1
    assert aeroplanes[0].callsign == "UAL1"
    assert session.get.call_args.args[0] == OPENSKY_URL
    assert session.get.call_args.kwargs["params"] == {
        "lamin": 36.0,
        "lamax": 43.8,
        "lomin": -9.5,
        "lomax": 3.3,
    }


@pytest.mark.parametrize("payload", [{"states": None}, {}, []])
def test_get_aeroplanes_empty(payload: Any) -> None:
    """Пустой или неожиданный ответ даёт пустой список."""
    api, session = make_api()
    session.get.return_value = Mock(json=Mock(return_value=payload))

    assert api.get_aeroplanes(Country("Spain", 0.0, 1.0, 0.0, 1.0)) == []


def test_get_aeroplanes_skips_invalid() -> None:
    """Некорректные записи пропускаются, корректные остаются."""
    api, session = make_api()
    session.get.return_value = Mock(json=Mock(return_value={"states": [["short"], STATE]}))

    assert len(api.get_aeroplanes(Country("Spain", 0.0, 1.0, 0.0, 1.0))) == 1


def test_get_aeroplanes_error() -> None:
    """Ошибка сети при запросе самолётов оборачивается в RuntimeError."""
    api, session = make_api()
    session.get.side_effect = requests.RequestException("network")

    with pytest.raises(RuntimeError, match="данные о самолётах"):
        api.get_aeroplanes(Country("Spain", 0.0, 1.0, 0.0, 1.0))
