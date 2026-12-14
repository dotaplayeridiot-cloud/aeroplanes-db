"""Работа с PostgreSQL: схема таблиц, загрузка данных и аналитические запросы."""

import logging
from typing import Any, Optional, Sequence, cast

import psycopg2

from src.config import SCHEMA_PATH, DatabaseConfig
from src.models import Aeroplane, Country

logger = logging.getLogger(__name__)

AEROPLANE_COLUMNS = (
    "icao24, callsign, country_id, velocity, altitude, longitude, latitude, on_ground"
)
AEROPLANE_SELECT = """
    SELECT a.icao24, a.callsign, c.name, a.velocity, a.altitude, a.longitude, a.latitude, a.on_ground
    FROM aeroplanes AS a
    JOIN countries AS c ON c.country_id = a.country_id
"""


class DBManager:
    """Менеджер БД для стран и самолётов.

    Отвечает за создание таблиц, загрузку данных и выборки по заданию.
    Подключение можно передать снаружи (например, в тестах) или создать
    по параметрам конфигурации.
    """

    def __init__(self, config: DatabaseConfig, connection: Optional[Any] = None) -> None:
        """Запомнить конфигурацию и, при наличии, готовое подключение."""
        self.config = config
        self._connection: Optional[Any] = connection
        self._owns_connection = connection is None

    @property
    def connection(self) -> Any:
        """Вернуть подключение, создав его при первом обращении."""
        if self._connection is None:
            self._connection = psycopg2.connect(**self.config.as_psycopg2_kwargs())
        return self._connection

    def connect(self) -> None:
        """Установить подключение к базе данных."""
        _ = self.connection
        logger.info("Подключение к базе %s установлено", self.config.name)

    def close(self) -> None:
        """Закрыть собственное подключение (внешнее не закрывается)."""
        if self._connection is not None and self._owns_connection:
            self._connection.close()
            self._connection = None

    def __enter__(self) -> "DBManager":
        """Открыть подключение при входе в контекстный менеджер."""
        self.connect()
        return self

    def __exit__(self, exc_type: Any, exc_value: Any, traceback: Any) -> None:
        """Закрыть подключение при выходе из контекстного менеджера."""
        self.close()

    def _fetch_all(self, query: str, params: Optional[Sequence[Any]] = None) -> list[tuple[Any, ...]]:
        """Выполнить запрос и вернуть все строки."""
        with self.connection.cursor() as cursor:
            cursor.execute(query, params)
            rows = cursor.fetchall()
        return list(rows or [])

    def _fetch_one(self, query: str, params: Optional[Sequence[Any]] = None) -> Optional[tuple[Any, ...]]:
        """Выполнить запрос и вернуть одну строку."""
        with self.connection.cursor() as cursor:
            cursor.execute(query, params)
            return cast(Optional[tuple[Any, ...]], cursor.fetchone())

    def create_tables(self) -> None:
        """Создать таблицы countries и aeroplanes по SQL-схеме."""
        with open(SCHEMA_PATH, encoding="utf-8") as schema_file:
            schema = schema_file.read()
        with self.connection.cursor() as cursor:
            cursor.execute(schema)
        self.connection.commit()
        logger.info("Таблицы созданы или уже существуют")

    def insert_countries(self, countries: Sequence[Country]) -> int:
        """Добавить или обновить страны, вернуть количество обработанных записей."""
        rows = [(country.name, country.south, country.north, country.west, country.east) for country in countries]
        with self.connection.cursor() as cursor:
            cursor.executemany(
                """
                INSERT INTO countries (name, south, north, west, east)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (name) DO UPDATE
                SET south = EXCLUDED.south,
                    north = EXCLUDED.north,
                    west = EXCLUDED.west,
                    east = EXCLUDED.east
                """,
                rows,
            )
        self.connection.commit()
        return len(rows)

    def insert_aeroplanes(self, country: Country, aeroplanes: Sequence[Aeroplane]) -> int:
        """Добавить или обновить самолёты страны, вернуть количество записей."""
        row = self._fetch_one("SELECT country_id FROM countries WHERE name = %s", (country.name,))
        if row is None:
            raise ValueError(f"Страна {country.name} отсутствует в базе")

        country_id = row[0]
        rows = [
            (
                aeroplane.icao24,
                aeroplane.callsign,
                country_id,
                aeroplane.velocity,
                aeroplane.altitude,
                aeroplane.longitude,
                aeroplane.latitude,
                aeroplane.on_ground,
            )
            for aeroplane in aeroplanes
        ]
        if not rows:
            return 0

        with self.connection.cursor() as cursor:
            cursor.executemany(
                """
                INSERT INTO aeroplanes (
                    icao24, callsign, country_id, velocity, altitude, longitude, latitude, on_ground
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (icao24, country_id) DO UPDATE
                SET callsign = EXCLUDED.callsign,
                    velocity = EXCLUDED.velocity,
                    altitude = EXCLUDED.altitude,
                    longitude = EXCLUDED.longitude,
                    latitude = EXCLUDED.latitude,
                    on_ground = EXCLUDED.on_ground
                """,
                rows,
            )
        self.connection.commit()
        return len(rows)

    def get_countries_and_aeroplanes_count(self) -> list[tuple[str, int]]:
        """Вернуть список стран и количество самолётов в их пространстве."""
        return self._fetch_all(
            """
            SELECT c.name, COUNT(a.aeroplane_id) AS aeroplanes_count
            FROM countries AS c
            LEFT JOIN aeroplanes AS a ON a.country_id = c.country_id
            GROUP BY c.name
            ORDER BY aeroplanes_count DESC, c.name
            """
        )

    def get_all_aeroplanes(self) -> list[tuple[Any, ...]]:
        """Вернуть все самолёты с информацией о стране и характеристиками."""
        return self._fetch_all(f"{AEROPLANE_SELECT} ORDER BY a.callsign")

    def get_avg_speed(self) -> Optional[float]:
        """Вернуть среднюю скорость самолётов или None, если данных нет."""
        row = self._fetch_one("SELECT AVG(velocity) FROM aeroplanes WHERE velocity IS NOT NULL")
        if row is None or row[0] is None:
            return None
        return float(row[0])

    def get_aeroplanes_with_higher_speed(self) -> list[tuple[Any, ...]]:
        """Вернуть самолёты, скорость которых выше средней."""
        return self._fetch_all(
            f"""
            {AEROPLANE_SELECT}
            WHERE a.velocity IS NOT NULL
              AND a.velocity > (SELECT AVG(velocity) FROM aeroplanes WHERE velocity IS NOT NULL)
            ORDER BY a.velocity DESC
            """
        )

    def get_aeroplanes_with_keyword(self, keyword: str) -> list[tuple[Any, ...]]:
        """Вернуть самолёты, в позывном которых есть переданные символы."""
        if not keyword or not keyword.strip():
            raise ValueError("Ключевое слово не может быть пустым")
        return self._fetch_all(
            f"{AEROPLANE_SELECT} WHERE a.callsign ILIKE %s ORDER BY a.callsign",
            (f"%{keyword.strip()}%",),
        )
