"""Модели страны и воздушного судна."""

from dataclasses import dataclass
from typing import Any, Optional


@dataclass(frozen=True)
class Country:
    """Страна с координатами прямоугольника (юг, север, запад, восток)."""

    name: str
    south: float
    north: float
    west: float
    east: float

    def __post_init__(self) -> None:
        """Проверить название и границы прямоугольника."""
        if not self.name or not self.name.strip():
            raise ValueError("Название страны не может быть пустым")
        if self.south > self.north:
            raise ValueError("Южная граница не может быть севернее северной")
        if self.west > self.east:
            raise ValueError("Западная граница не может быть восточнее восточной")

    @classmethod
    def from_nominatim(cls, name: str, payload: list[dict[str, Any]]) -> "Country":
        """Создать страну из ответа Nominatim.

        Если ответ пуст или в нём нет корректного ``boundingbox``,
        выбрасывается ValueError.
        """
        if not payload:
            raise ValueError(f"Страна не найдена: {name}")
        bounding_box = payload[0].get("boundingbox")
        if not isinstance(bounding_box, list) or len(bounding_box) != 4:
            raise ValueError(f"Для страны {name} не найдены координаты")
        try:
            south, north, west, east = (float(value) for value in bounding_box)
        except (TypeError, ValueError) as error:
            raise ValueError(f"Некорректные координаты страны {name}") from error
        return cls(name=name, south=south, north=north, west=west, east=east)


@dataclass(frozen=True)
class Aeroplane:
    """Воздушное судно в воздушном пространстве страны."""

    icao24: str
    callsign: str
    origin_country: str
    velocity: Optional[float]
    altitude: Optional[float]
    longitude: Optional[float]
    latitude: Optional[float]
    on_ground: bool

    @classmethod
    def from_opensky(cls, state: list[Any]) -> "Aeroplane":
        """Создать самолёт из элемента списка ``states`` OpenSky.

        Ожидается 17 полей; записи с некорректной длиной или без
        идентификатора отклоняются через ValueError.
        """
        if not isinstance(state, list) or len(state) < 17:
            raise ValueError("Некорректная запись о самолёте")

        icao24 = str(state[0] or "").strip()
        if not icao24:
            raise ValueError("У самолёта отсутствует идентификатор icao24")

        callsign = str(state[1] or "").strip()
        return cls(
            icao24=icao24,
            callsign=callsign,
            origin_country=str(state[2] or "").strip(),
            velocity=_optional_float(state[9]),
            altitude=_optional_float(state[7]) or _optional_float(state[13]),
            longitude=_optional_float(state[5]),
            latitude=_optional_float(state[6]),
            on_ground=bool(state[8]),
        )


def _optional_float(value: Any) -> Optional[float]:
    """Привести значение к float, вернув None для пустых данных."""
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if number != number:
        return None
    return number
