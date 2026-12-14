"""Проверки DBManager: SQL-запросы, загрузка и подключение."""

from typing import Any

import pytest

from src.config import DatabaseConfig
from src.db import DBManager
from src.models import Aeroplane, Country

COUNTRY = Country("Spain", 36.0, 43.8, -9.5, 3.3)
AEROPLANE = Aeroplane("abc123", "UAL1", "United States", 250.0, 10000.0, 3.5, 4.5, False)


class FakeCursor:
    """Курсор-заглушка, запоминающий выполненные запросы."""

    def __init__(self, connection: "FakeConnection") -> None:
        """Запомнить родительское подключение."""
        self.connection = connection

    def __enter__(self) -> "FakeCursor":
        """Вернуть себя как контекстный менеджер."""
        return self

    def __exit__(self, *args: Any) -> None:
        """Ничего не делать при выходе из контекста."""
        return None

    def execute(self, query: str, params: Any = None) -> None:
        """Записать запрос и параметры."""
        self.connection.executed.append((query, params))

    def executemany(self, query: str, rows: Any) -> None:
        """Записать массовый запрос и строки."""
        self.connection.executed.append((query, rows))

    def fetchall(self) -> list[tuple[Any, ...]]:
        """Вернуть заранее заданные строки."""
        return self.connection.rows

    def fetchone(self) -> tuple[Any, ...] | None:
        """Вернуть заранее заданную строку."""
        return self.connection.one


class FakeConnection:
    """Подключение-заглушка для проверки запросов без PostgreSQL."""

    def __init__(self, rows: list[tuple[Any, ...]] | None = None, one: tuple[Any, ...] | None = None) -> None:
        """Создать подключение с заданными ответами."""
        self.executed: list[tuple[str, Any]] = []
        self.rows = rows or []
        self.one = one
        self.commits = 0
        self.closed = False

    def cursor(self) -> FakeCursor:
        """Вернуть новый курсор."""
        return FakeCursor(self)

    def commit(self) -> None:
        """Посчитать фиксации."""
        self.commits += 1

    def close(self) -> None:
        """Отметить закрытие."""
        self.closed = True


@pytest.fixture
def connection() -> FakeConnection:
    """Подключение-заглушка."""
    return FakeConnection()


@pytest.fixture
def manager(connection: FakeConnection) -> DBManager:
    """Менеджер с подменённым подключением."""
    return DBManager(DatabaseConfig(), connection=connection)


def test_create_tables(manager: DBManager, connection: FakeConnection) -> None:
    """Схема таблиц выполняется и фиксируется."""
    manager.create_tables()

    query = connection.executed[0][0]
    assert "CREATE TABLE IF NOT EXISTS countries" in query
    assert "CREATE TABLE IF NOT EXISTS aeroplanes" in query
    assert connection.commits == 1


def test_insert_countries(manager: DBManager, connection: FakeConnection) -> None:
    """Страны вставляются с обновлением при конфликте."""
    assert manager.insert_countries([COUNTRY]) == 1

    query, rows = connection.executed[0]
    assert "INSERT INTO countries" in query
    assert "ON CONFLICT (name)" in query
    assert rows == [("Spain", 36.0, 43.8, -9.5, 3.3)]
    assert connection.commits == 1


def test_insert_aeroplanes(manager: DBManager, connection: FakeConnection) -> None:
    """Самолёты вставляются с привязкой к стране."""
    connection.one = (1,)

    assert manager.insert_aeroplanes(COUNTRY, [AEROPLANE]) == 1

    query, rows = connection.executed[-1]
    assert "INSERT INTO aeroplanes" in query
    assert rows == [("abc123", "UAL1", 1, 250.0, 10000.0, 3.5, 4.5, False)]
    assert connection.commits == 1


def test_insert_aeroplanes_unknown_country(manager: DBManager, connection: FakeConnection) -> None:
    """Для неизвестной страны выбрасывается ValueError."""
    connection.one = None

    with pytest.raises(ValueError, match="отсутствует в базе"):
        manager.insert_aeroplanes(COUNTRY, [AEROPLANE])


def test_insert_aeroplanes_empty(manager: DBManager, connection: FakeConnection) -> None:
    """Пустой список самолётов ничего не вставляет."""
    connection.one = (1,)

    assert manager.insert_aeroplanes(COUNTRY, []) == 0
    assert connection.commits == 0


def test_get_countries_and_aeroplanes_count(manager: DBManager, connection: FakeConnection) -> None:
    """Запрос использует LEFT JOIN и COUNT."""
    connection.rows = [("Spain", 10), ("Germany", 3)]

    result = manager.get_countries_and_aeroplanes_count()

    assert result == [("Spain", 10), ("Germany", 3)]
    query = connection.executed[0][0]
    assert "LEFT JOIN aeroplanes" in query
    assert "COUNT(a.aeroplane_id)" in query


def test_get_all_aeroplanes(manager: DBManager, connection: FakeConnection) -> None:
    """Выборка всех самолётов содержит JOIN со странами."""
    connection.rows = [("abc123", "UAL1", "Spain", 250.0, 10000.0, 3.5, 4.5, False)]

    assert manager.get_all_aeroplanes() == connection.rows
    query = connection.executed[0][0]
    assert "JOIN countries" in query
    assert "a.velocity" in query


def test_get_avg_speed(manager: DBManager, connection: FakeConnection) -> None:
    """Средняя скорость возвращается числом."""
    connection.one = (156.6,)

    assert manager.get_avg_speed() == 156.6
    assert "AVG(velocity)" in connection.executed[0][0]


def test_get_avg_speed_no_data(manager: DBManager, connection: FakeConnection) -> None:
    """Без данных средняя скорость равна None."""
    connection.one = (None,)

    assert manager.get_avg_speed() is None


def test_get_aeroplanes_with_higher_speed(manager: DBManager, connection: FakeConnection) -> None:
    """Фильтр сравнивает скорость со средней через подзапрос."""
    connection.rows = [("abc123", "UAL1", "Spain", 250.0, 10000.0, 3.5, 4.5, False)]

    assert manager.get_aeroplanes_with_higher_speed() == connection.rows
    query = connection.executed[0][0]
    assert "AVG(velocity)" in query
    assert "a.velocity >" in query


def test_get_aeroplanes_with_keyword(manager: DBManager, connection: FakeConnection) -> None:
    """Поиск по позывному использует ILIKE и переданный шаблон."""
    connection.rows = [("abc123", "ACA123", "Spain", 250.0, 10000.0, 3.5, 4.5, False)]

    assert manager.get_aeroplanes_with_keyword("ACA") == connection.rows
    query, params = connection.executed[0]
    assert "ILIKE" in query
    assert params == ("%ACA%",)


@pytest.mark.parametrize("keyword", ["", "   "])
def test_get_aeroplanes_with_keyword_invalid(manager: DBManager, keyword: str) -> None:
    """Пустое ключевое слово отклоняется."""
    with pytest.raises(ValueError, match="не может быть пустым"):
        manager.get_aeroplanes_with_keyword(keyword)


def test_close_external_connection(manager: DBManager, connection: FakeConnection) -> None:
    """Внешнее подключение не закрывается менеджером."""
    manager.close()

    assert connection.closed is False


def test_context_manager(monkeypatch: pytest.MonkeyPatch, connection: FakeConnection) -> None:
    """Собственное подключение создаётся при входе и закрывается при выходе."""
    monkeypatch.setattr("src.db.psycopg2.connect", lambda **kwargs: connection)

    with DBManager(DatabaseConfig()) as manager:
        assert manager.connection is connection

    assert connection.closed is True


def test_connect(monkeypatch: pytest.MonkeyPatch, connection: FakeConnection) -> None:
    """connect создаёт подключение по конфигурации."""
    monkeypatch.setattr("src.db.psycopg2.connect", lambda **kwargs: connection)

    manager = DBManager(DatabaseConfig(host="db", port=5433, name="aviation", user="u", password="p"))
    manager.connect()

    assert manager.connection is connection
