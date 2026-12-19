"""Модель пользователя мини-системы бронирования."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass
class User:
    """Пользователь системы бронирования.

    Статусы и роли хранятся обычными строками, без отдельных классов.
    """

    name: str
    email: str
    last_name: str = ""
    role: str = "user"
    status: str = "active"
    id: int | None = None
    created_at: datetime | None = None

    __tablename__ = "users"
