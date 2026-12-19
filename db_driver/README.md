# PostgresDriver — инструкция

Драйвер PostgreSQL для подключения к базе и выполнения CRUD-операций из Python-проектов.

## Установка

1. Скопируйте пакет `db_driver` в свой проект (или добавьте путь к нему в `PYTHONPATH`).
2. Установите зависимости:

```bash
pip install psycopg2-binary python-dotenv
```

3. Создайте файл `.env` рядом с точкой запуска (см. `.envExample`):

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=postgres
DB_USER=postgres
DB_PASSWORD=your_password
```

## Быстрый старт

```python
from db_driver import PostgresDriver

with PostgresDriver() as db:
    user = db.create("users", {"name": "Anna", "email": "anna@example.com"})
    print(user)

    rows = db.read("users", where={"name": "Anna"})
    print(rows)

    db.update("users", {"email": "new@example.com"}, where={"name": "Anna"})
    db.delete("users", where={"name": "Anna"})
```

Контекстный менеджер (`with`) сам открывает соединение, при успехе делает `commit`, при ошибке — `rollback`, затем закрывает соединение.

## Подключение

### Из `.env` (по умолчанию)

```python
db = PostgresDriver()
db.connect()
# ... работа ...
db.close()
```

### Явные параметры

```python
db = PostgresDriver(
    host="localhost",
    port=5432,
    dbname="test",
    user="user",
    password="secret",
)
```

Явные аргументы имеют приоритет над переменными окружения.

### Другой файл окружения

```python
PostgresDriver(env_file=".env.local")
```

### Режим autocommit

```python
with PostgresDriver(autocommit=True) as db:
    ...
```

## API

### `create(table, data, *, returning="*")`

Вставляет запись (`INSERT ... RETURNING`).

| Аргумент | Описание |
|----------|----------|
| `table` | имя таблицы |
| `data` | словарь `{колонка: значение}` |
| `returning` | что вернуть после вставки (`"*"` или имя колонки) |

**Возвращает:** словарь с вставленной строкой.

```python
row = db.create("products", {"title": "Book", "price": 499})
# {"id": 1, "title": "Book", "price": 499}
```

---

### `read(table, *, columns=None, where=None, order_by=None, limit=None, offset=None)`

Читает записи (`SELECT`).

| Аргумент | Описание |
|----------|----------|
| `columns` | список колонок; по умолчанию все (`*`) |
| `where` | условия равенства `{колонка: значение}`, объединяются через `AND` |
| `order_by` | колонка для сортировки |
| `limit` / `offset` | ограничение и смещение |

**Возвращает:** список словарей.

```python
db.read("products", columns=["id", "title"], where={"price": 499}, order_by="id", limit=10)
```

---

### `read_one(table, *, columns=None, where=None)`

То же, что `read`, но возвращает одну запись или `None`.

```python
user = db.read_one("users", where={"id": 1})
```

---

### `update(table, data, where, *, returning="*")`

Обновляет записи (`UPDATE ... RETURNING`).

`where` **обязателен** — иначе можно случайно обновить всю таблицу.

**Возвращает:** список обновлённых строк.

```python
db.update("users", {"name": "Ivan"}, where={"id": 1})
```

---

### `delete(table, where, *, returning="*")`

Удаляет записи (`DELETE ... RETURNING`).

`where` **обязателен**.

**Возвращает:** список удалённых строк.

```python
db.delete("users", where={"id": 1})
```

---

### `execute(query, params=None, *, fetch=False, fetchone=False)`

Произвольный SQL (для сложных запросов).

```python
rows = db.execute(
    "SELECT * FROM users WHERE age > %s",
    (18,),
    fetch=True,
)
```

---

### `commit()` / `rollback()`

Ручное управление транзакцией, если работаете без `with` или с `autocommit=False`.

## Безопасность

- Значения в запросах передаются через параметры (`%s`) — защита от SQL-инъекций.
- Имена таблиц и колонок экранируются через `psycopg2.sql.Identifier`.
- Не передавайте в `where` / `data` пользовательский ввод как имена колонок без проверки.

## Использование во внешнем проекте

1. Скопируйте папку `db_driver` в корень своего проекта.
2. Положите `.env` с параметрами БД.
3. Импортируйте:

```python
from db_driver import PostgresDriver
```

Таблица в базе должна уже существовать — драйвер не создаёт схему сам (в примере `main.py` таблица создаётся через `execute` для демонстрации).

Если пользователь БД не может создавать таблицы в схеме `public` (часто в PostgreSQL 15+), выполните один раз от суперпользователя:

```sql
CREATE TABLE IF NOT EXISTS demo_users (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    age INTEGER
);

-- либо выдайте право на создание объектов:
GRANT CREATE ON SCHEMA public TO ваш_пользователь;
```

## Структура пакета

```
db_driver/
├── __init__.py      # экспорт PostgresDriver
├── database.py      # класс драйвера
└── README.md        # эта инструкция
```

## Пример запуска демо

В корне репозитория:

```bash
pip install -r requirments.txt
python main.py
```
