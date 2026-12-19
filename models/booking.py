"""Модель бронирования мини-системы ресторана."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time


@dataclass
class Booking:
    """Бронирование стола пользователем.

    Внешние связи:
    - user_id  -> users.id
    - table_id -> tables.id
    """

    user_id: int
    table_id: int
    booking_date: date
    start_time: time
    end_time: time
    guests: int = 1
    status: str = "active"
    id: int | None = None
    created_at: datetime | None = None

    __tablename__ = "bookings"
