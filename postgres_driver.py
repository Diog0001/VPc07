"""Драйвер PostgreSQL для мини-системы бронирования.

Совместим с уроком: from postgres_driver import PostgresSQLDriver
"""

from db_driver.database import PostgresDriver


class PostgresSQLDriver(PostgresDriver):
    """Обёртка с именем драйвера из учебного кейса."""


__all__ = ["PostgresSQLDriver", "PostgresDriver"]
