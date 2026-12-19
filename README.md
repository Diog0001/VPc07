# Мини-система бронирования столов

Учебный кейс VPc07: модели `User`, `Table`, `Booking`, автосоздание таблиц в Postgres, CRUD и проверка доступности стола.

## Установка

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Скопируйте `.env.example` в `.env` и укажите свои параметры подключения. База данных должна называться `booking`.

## Запуск

Создать таблицы и демо-данные:

```bash
python backend.py
```

Открыть интерфейс:

```bash
python app.py
```

В интерфейсе есть вкладки «Пользователи», «Столы» и «Бронирования». На вкладке бронирований кнопка **Проверить доступность** показывает, свободен ли стол на выбранный интервал. Пересекающиеся бронирования одного стола сохранить нельзя.

## Состав проекта

- `postgres_driver.py` — драйвер Postgres и `create_table_from_model`
- `backend.py` — CRUD и `check_table_availability`
- `models/` — модели сущностей
- `app.py` — GUI на tkinter
- `requirements.txt` — зависимости
- `.env.example` — шаблон настроек без секретов
