"""Точка входа: собрать данные о самолётах и загрузить их в PostgreSQL."""

import argparse
import logging
from collections.abc import Sequence

from src.api import AeroplanesAPI
from src.config import AppConfig
from src.db import DBManager
from src.loader import load_countries


def parse_arguments(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Разобрать аргументы командной строки.

    ``--countries`` позволяет переопределить список стран из настроек.
    """
    parser = argparse.ArgumentParser(description="Загрузка самолётов OpenSky в PostgreSQL")
    parser.add_argument(
        "--countries",
        nargs="+",
        default=None,
        help="страны для сбора данных (по умолчанию список из настроек)",
    )
    parser.add_argument("--log-level", default="INFO", help="уровень логирования")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> None:
    """Загрузить данные и показать отчёты из базы."""
    args = parse_arguments(argv)
    logging.basicConfig(level=getattr(logging, str(args.log_level).upper(), logging.INFO))

    config = AppConfig.from_env()
    countries = list(args.countries) if args.countries else config.countries
    api = AeroplanesAPI(timeout=config.timeout, pause=config.pause)

    with DBManager(config.database) as db:
        db.create_tables()
        summary = load_countries(db, api, countries)

        print("\nЗагружено самолётов по странам:")
        for name, count in summary.items():
            print(f"  {name}: {count}")

        average = db.get_avg_speed()
        print(f"\nСредняя скорость самолётов: {average:.2f} м/с" if average else "\nСредняя скорость: нет данных")

        print("\nСтраны и количество самолётов:")
        for name, count in db.get_countries_and_aeroplanes_count():
            print(f"  {name}: {count}")

        print(f"\nВсего самолётов в базе: {len(db.get_all_aeroplanes())}")
        print(f"Самолётов быстрее средней: {len(db.get_aeroplanes_with_higher_speed())}")


if __name__ == "__main__":
    main()
