"""Проверки моделей Country и Aeroplane."""

from typing import Any

import pytest

from src.models import Aeroplane, Country

STATE: list[Any] = [
    "abc123",
    "UAL1  ",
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


def test_country_initialization() -> None:
    """Корректные координаты сохраняются."""
    country = Country("Spain", 36.0, 43.8, -9.5, 3.3)

    assert country.name == "Spain"
    assert (country.south, country.north, country.west, country.east) == (36.0, 43.8, -9.5, 3.3)


@pytest.mark.parametrize(
    "south, north, west, east",
    [(50.0, 40.0, 0.0, 1.0), (0.0, 1.0, 10.0, 5.0)],
)
def test_country_invalid_bounds(south: float, north: float, west: float, east: float) -> None:
    """Перевёрнутые границы отклоняются."""
    with pytest.raises(ValueError):
        Country("Spain", south, north, west, east)


def test_country_empty_name() -> None:
    """Пустое название страны отклоняется."""
    with pytest.raises(ValueError, match="не может быть пустым"):
        Country("  ", 0.0, 1.0, 0.0, 1.0)


def test_country_from_nominatim() -> None:
    """Страна создаётся из ответа Nominatim."""
    payload = [{"boundingbox": ["36.0", "43.8", "-9.5", "3.3"]}]

    country = Country.from_nominatim("Spain", payload)

    assert country.south == 36.0
    assert country.east == 3.3


def test_country_from_nominatim_empty() -> None:
    """Пустой ответ означает, что страна не найдена."""
    with pytest.raises(ValueError, match="не найдена"):
        Country.from_nominatim("Atlantis", [])


def test_country_from_nominatim_without_bounds() -> None:
    """Ответ без boundingbox отклоняется."""
    with pytest.raises(ValueError, match="не найдены координаты"):
        Country.from_nominatim("Spain", [{"display_name": "Spain"}])


def test_country_from_nominatim_bad_numbers() -> None:
    """Нечисловые координаты отклоняются."""
    with pytest.raises(ValueError, match="Некорректные координаты"):
        Country.from_nominatim("Spain", [{"boundingbox": ["a", "b", "c", "d"]}])


def test_aeroplane_from_opensky() -> None:
    """Самолёт создаётся из записи states и значения обрезаются."""
    aeroplane = Aeroplane.from_opensky(STATE)

    assert aeroplane.icao24 == "abc123"
    assert aeroplane.callsign == "UAL1"
    assert aeroplane.origin_country == "United States"
    assert aeroplane.velocity == 250.0
    assert aeroplane.altitude == 10000.0
    assert aeroplane.longitude == 3.5
    assert aeroplane.latitude == 4.5
    assert aeroplane.on_ground is False


def test_aeroplane_altitude_falls_back_to_geo() -> None:
    """Если барометрической высоты нет, берётся геодезическая."""
    state = list(STATE)
    state[7] = None

    assert Aeroplane.from_opensky(state).altitude == 10100.0


@pytest.mark.parametrize("state", [["too", "short"], "not a list", None])
def test_aeroplane_invalid_state(state: Any) -> None:
    """Некорректная запись отклоняется."""
    with pytest.raises(ValueError):
        Aeroplane.from_opensky(state)


def test_aeroplane_without_icao() -> None:
    """Запись без идентификатора отклоняется."""
    state = list(STATE)
    state[0] = None

    with pytest.raises(ValueError, match="icao24"):
        Aeroplane.from_opensky(state)


def test_aeroplane_invalid_numbers_become_none() -> None:
    """Нечисловые и NaN-значения превращаются в None."""
    state = list(STATE)
    state[9] = "быстро"
    state[7] = None
    state[13] = float("nan")

    aeroplane = Aeroplane.from_opensky(state)

    assert aeroplane.velocity is None
    assert aeroplane.altitude is None
