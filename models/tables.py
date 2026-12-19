"""Модель стола мини-системы бронирования ресторана."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Table:
    """Один конкретный стол в ресторане.

    Статус хранится обычной строкой: available / occupied / reserved.
    """

    number: int
    seats: int
    location: str = "зал"
    status: str = "available"
    id: int | None = None

    __tablename__ = "tables"
