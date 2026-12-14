"""Загрузка стран и самолётов в базу данных."""

import logging
from collections.abc import Sequence

from src.api import BaseAPI
from src.db import DBManager

logger = logging.getLogger(__name__)


def load_countries(db: DBManager, api: BaseAPI, country_names: Sequence[str]) -> dict[str, int]:
    """Загрузить страны и их самолёты в базу.

    Для каждой страны координаты берутся через API, страна сохраняется
    в таблицу countries, затем её самолёты — в таблицу aeroplanes.
    Возвращается словарь «страна → количество загруженных самолётов».
    """
    summary: dict[str, int] = {}
    for name in country_names:
        country = api.get_country(name)
        db.insert_countries([country])
        aeroplanes = api.get_aeroplanes(country)
        loaded = db.insert_aeroplanes(country, aeroplanes)
        summary[name] = loaded
        logger.info("Страна %s: загружено самолётов %d", name, loaded)
    return summary
