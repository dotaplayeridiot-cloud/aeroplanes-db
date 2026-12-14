# Самолёты OpenSky в PostgreSQL

Курсовая работа SkyPro: приложение получает координаты стран из Nominatim,
запрашивает самолёты в их воздушном пространстве через OpenSky Network,
загружает данные в PostgreSQL и предоставляет аналитику через класс `DBManager`.

## Возможности

- `AeroplanesAPI` (наследник абстрактного `BaseAPI`) — координаты страны
  и список самолётов в её воздушном пространстве (requests, обработка ошибок,
  пауза между запросами из-за лимитов Nominatim).
- Таблицы PostgreSQL `countries` и `aeroplanes` создаются из `sql/schema.sql`.
- Загрузка данных для 10 стран по умолчанию (список настраивается).
- `DBManager` — подключение через `psycopg2`, создание таблиц, загрузка данных
  и методы аналитики:
  - `get_countries_and_aeroplanes_count()` — страны и количество самолётов (JOIN + COUNT);
  - `get_all_aeroplanes()` — все самолёты с информацией о стране;
  - `get_avg_speed()` — средняя скорость (`AVG`);
  - `get_aeroplanes_with_higher_speed()` — самолёты быстрее средней;
  - `get_aeroplanes_with_keyword(keyword)` — поиск по позывному (например, `ACA`).

## Структура

```
├── main.py             # точка входа: загрузка и отчёты
├── sql/schema.sql      # DDL таблиц countries и aeroplanes
├── src
│   ├── api.py          # BaseAPI (ABC) и AeroplanesAPI
│   ├── config.py       # настройки из .env
│   ├── db.py           # DBManager (psycopg2)
│   ├── loader.py       # загрузка стран и самолётов
│   └── models.py       # Country и Aeroplane
└── tests               # pytest: модели, API, БД, загрузка
```

## Установка

```bash
poetry install --with dev,lint
cp .env.example .env
```

В `.env` укажите параметры PostgreSQL (`DB_HOST`, `DB_PORT`, `DB_NAME`,
`DB_USER`, `DB_PASSWORD`) и при необходимости список `COUNTRIES`
(названия через запятую).

Создайте базу данных, например:

```bash
psql -U postgres -c "CREATE DATABASE aviation"
```

Таблицы создаются автоматически при запуске.

## Запуск

```bash
poetry run python main.py
# или со своим списком стран
poetry run python main.py --countries Spain Portugal France
```

Программа выведет количество загруженных самолётов по странам, среднюю скорость,
страны с количеством самолётов, общее число самолётов и число самолётов,
летящих быстрее средней.

## Проверки

```bash
poetry run pytest
poetry run flake8 src tests main.py
poetry run mypy src
poetry run isort --check-only src tests main.py
```

Тесты не ходят в сеть и не требуют PostgreSQL: запросы и подключение замокированы.
Покрытие — 100%, порог 90%. HTML-отчёт: `coverage_html/index.html`.
