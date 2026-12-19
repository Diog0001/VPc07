"""Драйвер PostgreSQL с CRUD-методами.

Подключение через psycopg2 и переменные окружения (.env), как в main.py.

Пример использования::

    from db_driver import PostgresDriver

    with PostgresDriver() as db:
        db.create_table_from_model(User)
        db.create("users", {"name": "Anna", "email": "anna@example.com"})
        rows = db.read("users", where={"name": "Anna"})
        db.update("users", {"email": "new@example.com"}, where={"name": "Anna"})
        db.delete("users", where={"name": "Anna"})
"""

from __future__ import annotations

import inspect
import os
import types
from dataclasses import MISSING, fields, is_dataclass
from datetime import date, datetime, time
from typing import Any, Union, get_args, get_origin, get_type_hints

import psycopg2
from dotenv import load_dotenv
from psycopg2 import sql
from psycopg2.extras import RealDictCursor

_PY_TO_PG: dict[type, str] = {
    int: "INTEGER",
    str: "TEXT",
    bool: "BOOLEAN",
    float: "DOUBLE PRECISION",
    datetime: "TIMESTAMP",
    date: "DATE",
    time: "TIME",
}

_FK_TABLES = {
    "user_id": "users",
    "table_id": "tables",
}


class PostgresDriver:
    """Драйвер для работы с PostgreSQL: подключение и CRUD."""

    def __init__(
        self,
        host: str | None = None,
        port: str | int | None = None,
        dbname: str | None = None,
        user: str | None = None,
        password: str | None = None,
        *,
        env_file: str | None = None,
        connect_timeout: int = 5,
        autocommit: bool = False,
    ) -> None:
        """Создаёт драйвер. Параметры можно передать явно или взять из .env.

        Переменные окружения: DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD.
        """
        load_dotenv(env_file)

        raw_host = host or os.getenv("DB_HOST", "localhost")
        # На Windows localhost часто резолвится в ::1 и даёт Permission denied.
        self.host = "127.0.0.1" if raw_host in {"localhost", "::1"} else raw_host
        self.port = str(port or os.getenv("DB_PORT", "5432"))
        self.dbname = dbname or os.getenv("DB_NAME", "postgres")
        self.user = user or os.getenv("DB_USER", "postgres")
        self.password = password if password is not None else os.getenv("DB_PASSWORD", "")
        self.connect_timeout = connect_timeout
        self.autocommit = autocommit
        self._conn: psycopg2.extensions.connection | None = None

    def connect(self) -> PostgresDriver:
        """Открывает соединение с базой данных."""
        if self._conn is not None and not self._conn.closed:
            return self

        try:
            self._conn = psycopg2.connect(
                host=self.host,
                port=self.port,
                dbname=self.dbname,
                user=self.user,
                password=self.password,
                connect_timeout=self.connect_timeout,
            )
        except UnicodeDecodeError as e:
            # Сообщения libpq на русской Windows часто в cp1251, а не в UTF-8.
            raw = e.object if isinstance(e.object, (bytes, bytearray)) else b""
            message = raw.decode("cp1251", errors="replace") if raw else str(e)
            raise psycopg2.OperationalError(message) from e

        self._conn.autocommit = self.autocommit
        return self

    def close(self) -> None:
        """Закрывает соединение, если оно открыто."""
        if self._conn is not None and not self._conn.closed:
            self._conn.close()
        self._conn = None

    def __enter__(self) -> PostgresDriver:
        return self.connect()

    def __exit__(self, exc_type, exc, tb) -> None:
        if self._conn is None or self._conn.closed:
            return
        try:
            if exc_type is not None:
                self._conn.rollback()
            elif not self.autocommit:
                self._conn.commit()
        finally:
            self.close()

    @property
    def connection(self) -> psycopg2.extensions.connection:
        """Возвращает активное соединение или поднимает ошибку."""
        if self._conn is None or self._conn.closed:
            raise RuntimeError(
                "Соединение не открыто. Вызовите connect() или используйте with PostgresDriver()."
            )
        return self._conn

    def commit(self) -> None:
        """Фиксирует текущую транзакцию."""
        self.connection.commit()

    def rollback(self) -> None:
        """Откатывает текущую транзакцию."""
        self.connection.rollback()

    def execute(
        self,
        query: str | sql.Composable,
        params: tuple | list | dict | None = None,
        *,
        fetch: bool = False,
        fetchone: bool = False,
    ) -> list[dict[str, Any]] | dict[str, Any] | int | None:
        """Выполняет произвольный SQL-запрос.

        Returns:
            Список словарей / один словарь при fetch/fetchone,
            либо число затронутых строк для DML без fetch.
        """
        with self.connection.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, params)
            if fetchone:
                row = cur.fetchone()
                return dict(row) if row is not None else None
            if fetch:
                return [dict(row) for row in cur.fetchall()]
            return cur.rowcount

    # --- Schema ---------------------------------------------------------------

    def create_table(self, query: str) -> None:
        """Создаёт таблицу по SQL-строке, если она ещё не существует.

        Args:
            query: полный SQL ``CREATE TABLE IF NOT EXISTS ...``
        """
        if not isinstance(query, str) or not query.strip():
            raise ValueError("query должен быть непустой SQL-строкой")
        self.execute(query)

    def create_table_from_model(self, model: type) -> bool:
        """Создаёт таблицу по классу модели, если её ещё нет.

        Args:
            model: класс модели, например ``User`` из ``models.user``

        Returns:
            True, если таблица создана; False, если она уже существовала.
        """
        if not inspect.isclass(model):
            raise TypeError("Ожидался класс модели, например User")

        table_name = self._model_table_name(model)
        if self._check_table_exists(table_name):
            return False

        query = self._generate_create_table_sql(model)
        self.execute(query)
        return True

    def _check_table_exists(self, table_name: str) -> bool:
        """Проверяет, есть ли таблица в схеме public."""
        row = self.execute(
            """
            SELECT EXISTS (
                SELECT 1
                FROM information_schema.tables
                WHERE table_schema = 'public' AND table_name = %s
            ) AS exists
            """,
            (table_name,),
            fetchone=True,
        )
        return bool(row and row.get("exists"))

    def _generate_create_table_sql(self, model: type) -> sql.Composed:
        """Собирает CREATE TABLE IF NOT EXISTS по полям модели."""
        table_name = self._model_table_name(model)
        columns = [
            self._field_to_column(name, annotation, default, required)
            for name, annotation, default, required in self._iter_model_fields(model)
        ]
        return sql.SQL("CREATE TABLE IF NOT EXISTS {table} ({columns})").format(
            table=sql.Identifier(table_name),
            columns=sql.SQL(", ").join(columns),
        )

    @staticmethod
    def _model_table_name(model: type) -> str:
        table_name = getattr(model, "__tablename__", None) or getattr(model, "TABLE_NAME", None)
        if isinstance(table_name, str) and table_name:
            return table_name
        return f"{model.__name__.lower()}s"

    @classmethod
    def _iter_model_fields(cls, model: type) -> list[tuple[str, Any, Any, bool]]:
        """Возвращает поля модели: имя, аннотация, default, обязательность."""
        if is_dataclass(model):
            hints = get_type_hints(model)
            result = []
            for field in fields(model):
                required = field.default is MISSING and field.default_factory is MISSING
                default = None if field.default is MISSING else field.default
                result.append((field.name, hints.get(field.name, field.type), default, required))
            return result

        hints = get_type_hints(model)
        result = []
        for name, annotation in hints.items():
            if name.startswith("_"):
                continue
            has_default = hasattr(model, name)
            default = getattr(model, name) if has_default else None
            result.append((name, annotation, default, not has_default))
        if not result:
            raise ValueError(f"У модели {model.__name__} нет аннотированных полей")
        return result

    @classmethod
    def _field_to_column(
        cls,
        name: str,
        annotation: Any,
        default: Any,
        required: bool,
    ) -> sql.Composed:
        if name == "id":
            return sql.SQL("{col} SERIAL PRIMARY KEY").format(col=sql.Identifier(name))

        sql_type, nullable = cls._python_type_to_postgres(annotation)
        parts: list[sql.Composable] = [sql.Identifier(name), sql.SQL(sql_type)]

        ref_table = _FK_TABLES.get(name)
        if ref_table:
            parts.append(
                sql.SQL("NOT NULL REFERENCES {ref} (id) ON DELETE CASCADE").format(
                    ref=sql.Identifier(ref_table)
                )
            )
            return sql.SQL(" ").join(parts)

        if name == "created_at":
            parts.append(sql.SQL("DEFAULT CURRENT_TIMESTAMP"))
            return sql.SQL(" ").join(parts)

        if required and not nullable:
            parts.append(sql.SQL("NOT NULL"))

        if default is not None and not isinstance(default, (datetime, date, time)):
            parts.append(sql.SQL("DEFAULT {}").format(sql.Literal(default)))

        return sql.SQL(" ").join(parts)

    @staticmethod
    def _python_type_to_postgres(annotation: Any) -> tuple[str, bool]:
        """Сопоставляет тип Python с типом Postgres. Возвращает (тип, nullable)."""
        origin = get_origin(annotation)
        args = get_args(annotation)
        nullable = False
        base = annotation

        union_types: tuple[Any, ...] = (Union,)
        if hasattr(types, "UnionType"):
            union_types = (Union, types.UnionType)

        if origin in union_types:
            non_none = [arg for arg in args if arg is not type(None)]
            nullable = len(non_none) < len(args)
            base = non_none[0] if non_none else str

        return _PY_TO_PG.get(base, "TEXT"), nullable

    # --- CRUD -----------------------------------------------------------------

    def create(self, table: str, data: dict[str, Any], *, returning: str = "*") -> dict[str, Any] | None:
        """INSERT: создаёт запись в таблице.

        Args:
            table: имя таблицы
            data: словарь {колонка: значение}
            returning: что вернуть после вставки (по умолчанию вся строка)

        Returns:
            Вставленная строка как словарь или None.
        """
        if not data:
            raise ValueError("data не может быть пустым")

        columns = list(data.keys())
        values = list(data.values())
        query = sql.SQL("INSERT INTO {table} ({fields}) VALUES ({placeholders}) RETURNING {returning}").format(
            table=sql.Identifier(table),
            fields=sql.SQL(", ").join(map(sql.Identifier, columns)),
            placeholders=sql.SQL(", ").join(sql.Placeholder() * len(columns)),
            returning=sql.SQL(returning) if returning == "*" else sql.Identifier(returning),
        )
        return self.execute(query, values, fetchone=True)

    def read(
        self,
        table: str,
        *,
        columns: list[str] | None = None,
        where: dict[str, Any] | None = None,
        order_by: str | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> list[dict[str, Any]]:
        """SELECT: читает записи из таблицы.

        Args:
            table: имя таблицы
            columns: список колонок (по умолчанию все)
            where: условия равенства {колонка: значение}, объединяются через AND
            order_by: имя колонки для сортировки
            limit: ограничение числа строк
            offset: смещение

        Returns:
            Список словарей с найденными строками.
        """
        select_cols = (
            sql.SQL(", ").join(map(sql.Identifier, columns))
            if columns
            else sql.SQL("*")
        )

        query = sql.SQL("SELECT {fields} FROM {table}").format(
            fields=select_cols,
            table=sql.Identifier(table),
        )
        params: list[Any] = []

        if where:
            clause, where_params = self._build_where(where)
            query += sql.SQL(" WHERE ") + clause
            params.extend(where_params)

        if order_by:
            query += sql.SQL(" ORDER BY {col}").format(col=sql.Identifier(order_by))

        if limit is not None:
            query += sql.SQL(" LIMIT {limit}").format(limit=sql.Literal(int(limit)))

        if offset is not None:
            query += sql.SQL(" OFFSET {offset}").format(offset=sql.Literal(int(offset)))

        result = self.execute(query, params, fetch=True)
        return result if isinstance(result, list) else []

    def read_one(
        self,
        table: str,
        *,
        columns: list[str] | None = None,
        where: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        """SELECT одной записи (LIMIT 1)."""
        rows = self.read(table, columns=columns, where=where, limit=1)
        return rows[0] if rows else None

    def update(
        self,
        table: str,
        data: dict[str, Any],
        where: dict[str, Any],
        *,
        returning: str = "*",
    ) -> list[dict[str, Any]]:
        """UPDATE: обновляет записи по условию.

        Args:
            table: имя таблицы
            data: новые значения {колонка: значение}
            where: условия {колонка: значение} (обязательны, чтобы не обновить всю таблицу)
            returning: что вернуть после обновления

        Returns:
            Список обновлённых строк.
        """
        if not data:
            raise ValueError("data не может быть пустым")
        if not where:
            raise ValueError("where обязателен для update — иначе можно обновить все строки")

        set_clause = sql.SQL(", ").join(
            sql.SQL("{col} = %s").format(col=sql.Identifier(key)) for key in data
        )
        where_clause, where_params = self._build_where(where)
        params = list(data.values()) + where_params

        query = sql.SQL(
            "UPDATE {table} SET {set_clause} WHERE {where_clause} RETURNING {returning}"
        ).format(
            table=sql.Identifier(table),
            set_clause=set_clause,
            where_clause=where_clause,
            returning=sql.SQL(returning) if returning == "*" else sql.Identifier(returning),
        )
        result = self.execute(query, params, fetch=True)
        return result if isinstance(result, list) else []

    def delete(
        self,
        table: str,
        where: dict[str, Any],
        *,
        returning: str = "*",
    ) -> list[dict[str, Any]]:
        """DELETE: удаляет записи по условию.

        Args:
            table: имя таблицы
            where: условия {колонка: значение} (обязательны)
            returning: что вернуть после удаления

        Returns:
            Список удалённых строк.
        """
        if not where:
            raise ValueError("where обязателен для delete — иначе можно удалить все строки")

        where_clause, where_params = self._build_where(where)
        query = sql.SQL("DELETE FROM {table} WHERE {where_clause} RETURNING {returning}").format(
            table=sql.Identifier(table),
            where_clause=where_clause,
            returning=sql.SQL(returning) if returning == "*" else sql.Identifier(returning),
        )
        result = self.execute(query, where_params, fetch=True)
        return result if isinstance(result, list) else []

    @staticmethod
    def _build_where(where: dict[str, Any]) -> tuple[sql.Composed, list[Any]]:
        """Собирает WHERE из словаря равенств, объединённых через AND."""
        parts = [
            sql.SQL("{col} = %s").format(col=sql.Identifier(key))
            for key in where
        ]
        clause = sql.SQL(" AND ").join(parts)
        return clause, list(where.values())
