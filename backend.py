"""Бэкенд мини-системы бронирования: создание таблиц и CRUD."""

from __future__ import annotations

from datetime import date, datetime, time
from typing import Any

from models import Booking, Table, User
from postgres_driver import PostgresSQLDriver

USERS = User.__tablename__
TABLES = Table.__tablename__
BOOKINGS = Booking.__tablename__


def _parse_date(value: date | str) -> date:
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    return date.fromisoformat(str(value))


def _parse_time(value: time | str) -> time:
    if isinstance(value, time):
        return value
    text = str(value)
    if len(text) == 5:
        text += ":00"
    return time.fromisoformat(text)


def create_tables() -> None:
    """Создаёт таблицы users, tables и bookings по моделям."""
    with PostgresSQLDriver() as db:
        db.create_table_from_model(User)
        db.create_table_from_model(Table)
        db.create_table_from_model(Booking)


# --- Users -------------------------------------------------------------------

def create_user(
    name: str,
    email: str,
    last_name: str = "",
    role: str = "user",
    status: str = "active",
) -> dict[str, Any] | None:
    with PostgresSQLDriver() as db:
        return db.create(
            USERS,
            {
                "name": name,
                "email": email,
                "last_name": last_name,
                "role": role,
                "status": status,
            },
        )


def get_all_users() -> list[dict[str, Any]]:
    with PostgresSQLDriver() as db:
        return db.read(USERS, order_by="id")


def get_user_by_id(user_id: int) -> dict[str, Any] | None:
    with PostgresSQLDriver() as db:
        return db.read_one(USERS, where={"id": user_id})


def update_user(user_id: int, **fields: Any) -> list[dict[str, Any]]:
    data = {key: value for key, value in fields.items() if value is not None}
    with PostgresSQLDriver() as db:
        return db.update(USERS, data, where={"id": user_id})


def delete_user(user_id: int) -> list[dict[str, Any]]:
    with PostgresSQLDriver() as db:
        return db.delete(USERS, where={"id": user_id})


# --- Tables ------------------------------------------------------------------

def create_table(
    number: int,
    seats: int,
    location: str = "зал",
    status: str = "available",
) -> dict[str, Any] | None:
    with PostgresSQLDriver() as db:
        return db.create(
            TABLES,
            {
                "number": number,
                "seats": seats,
                "location": location,
                "status": status,
            },
        )


def get_all_tables() -> list[dict[str, Any]]:
    with PostgresSQLDriver() as db:
        return db.read(TABLES, order_by="id")


def get_table_by_id(table_id: int) -> dict[str, Any] | None:
    with PostgresSQLDriver() as db:
        return db.read_one(TABLES, where={"id": table_id})


def update_table(table_id: int, **fields: Any) -> list[dict[str, Any]]:
    data = {key: value for key, value in fields.items() if value is not None}
    with PostgresSQLDriver() as db:
        return db.update(TABLES, data, where={"id": table_id})


def delete_table(table_id: int) -> list[dict[str, Any]]:
    with PostgresSQLDriver() as db:
        return db.delete(TABLES, where={"id": table_id})


# --- Bookings ----------------------------------------------------------------

def check_table_availability(
    table_id: int,
    booking_date: date | str,
    start_time: time | str,
    end_time: time | str,
    exclude_booking_id: int | None = None,
) -> bool:
    """True, если стол свободен на указанный интервал.

    Пересечение: новое начало < существующий конец И новое окончание > существующее начало.
    Учитываются только активные бронирования того же стола и той же даты.
    """
    booking_date = _parse_date(booking_date)
    start_time = _parse_time(start_time)
    end_time = _parse_time(end_time)

    if start_time >= end_time:
        raise ValueError("Время начала должно быть раньше времени окончания")

    with PostgresSQLDriver() as db:
        rows = db.execute(
            """
            SELECT id
            FROM bookings
            WHERE table_id = %s
              AND booking_date = %s
              AND status = 'active'
              AND start_time < %s
              AND end_time > %s
            """,
            (table_id, booking_date, end_time, start_time),
            fetch=True,
        )

    conflicts = rows if isinstance(rows, list) else []
    if exclude_booking_id is not None:
        conflicts = [row for row in conflicts if row["id"] != exclude_booking_id]
    return len(conflicts) == 0


def create_booking(
    user_id: int,
    table_id: int,
    booking_date: date | str,
    start_time: time | str,
    end_time: time | str,
    guests: int = 1,
    status: str = "active",
) -> dict[str, Any] | None:
    booking_date = _parse_date(booking_date)
    start_time = _parse_time(start_time)
    end_time = _parse_time(end_time)

    if not check_table_availability(table_id, booking_date, start_time, end_time):
        raise ValueError("Стол уже занят на выбранное время")

    with PostgresSQLDriver() as db:
        return db.create(
            BOOKINGS,
            {
                "user_id": user_id,
                "table_id": table_id,
                "booking_date": booking_date,
                "start_time": start_time,
                "end_time": end_time,
                "guests": guests,
                "status": status,
            },
        )


def get_all_bookings() -> list[dict[str, Any]]:
    with PostgresSQLDriver() as db:
        rows = db.execute(
            """
            SELECT
                b.id,
                b.user_id,
                b.table_id,
                u.name AS user_name,
                t.number AS table_number,
                b.booking_date,
                b.start_time,
                b.end_time,
                b.guests,
                b.status,
                b.created_at
            FROM bookings b
            JOIN users u ON u.id = b.user_id
            JOIN tables t ON t.id = b.table_id
            ORDER BY b.booking_date, b.start_time, b.id
            """,
            fetch=True,
        )
        return rows if isinstance(rows, list) else []


def get_booking_by_id(booking_id: int) -> dict[str, Any] | None:
    with PostgresSQLDriver() as db:
        return db.read_one(BOOKINGS, where={"id": booking_id})


def update_booking(booking_id: int, **fields: Any) -> list[dict[str, Any]]:
    data = {key: value for key, value in fields.items() if value is not None}
    current = get_booking_by_id(booking_id)
    if current is None:
        return []

    table_id = data.get("table_id", current["table_id"])
    booking_date = data.get("booking_date", current["booking_date"])
    start_time = data.get("start_time", current["start_time"])
    end_time = data.get("end_time", current["end_time"])
    status = data.get("status", current["status"])

    if status == "active" and not check_table_availability(
        table_id,
        booking_date,
        start_time,
        end_time,
        exclude_booking_id=booking_id,
    ):
        raise ValueError("Стол уже занят на выбранное время")

    if "booking_date" in data:
        data["booking_date"] = _parse_date(data["booking_date"])
    if "start_time" in data:
        data["start_time"] = _parse_time(data["start_time"])
    if "end_time" in data:
        data["end_time"] = _parse_time(data["end_time"])

    with PostgresSQLDriver() as db:
        return db.update(BOOKINGS, data, where={"id": booking_id})


def delete_booking(booking_id: int) -> list[dict[str, Any]]:
    with PostgresSQLDriver() as db:
        return db.delete(BOOKINGS, where={"id": booking_id})


def seed_demo_data() -> None:
    """Добавляет демо-данные: ≥3 пользователя, ≥3 стола, ≥2 бронирования."""
    if len(get_all_users()) >= 3 and len(get_all_tables()) >= 3 and len(get_all_bookings()) >= 2:
        return

    users = [
        create_user("Анна", "anna@example.com", "Иванова"),
        create_user("Иван", "ivan@example.com", "Петров"),
        create_user("Мария", "maria@example.com", "Сидорова"),
    ]
    tables = [
        create_table(1, 2, "зал", "available"),
        create_table(2, 4, "зал", "available"),
        create_table(3, 6, "терраса", "available"),
    ]

    create_booking(users[0]["id"], tables[0]["id"], "2026-12-20", "18:00", "20:00", 2)
    create_booking(users[1]["id"], tables[1]["id"], "2026-12-20", "19:00", "21:00", 4)


if __name__ == "__main__":
    create_tables()
    seed_demo_data()
    print("Таблицы созданы.")
    print("Пользователи:", get_all_users())
    print("Столы:", get_all_tables())
    print("Бронирования:", get_all_bookings())
