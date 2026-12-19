"""Драйвер PostgreSQL для подключения из внешних проектов."""

from .database import PostgresDriver

PostgresSQLDriver = PostgresDriver

__all__ = ["PostgresDriver", "PostgresSQLDriver"]
