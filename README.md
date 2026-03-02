# Mini CRM System (FastAPI + SQLite + Tkinter)

Минимально рабочая CRM-система с локальным API, desktop-интерфейсом на Tkinter и экспортом отчетов в Google Sheets.

## Что реализовано

- Backend API на `FastAPI` + `SQLite`
- CRUD для сущностей:
  - Клиенты (`clients`)
  - Сделки (`deals`)
  - Заказы (`orders`)
  - Задачи (`tasks`)
- Поиск по клиентам и сделкам (`LIKE`/`ILIKE`-поведение через `LOWER(...) LIKE LOWER(...)`)
- Desktop GUI на `Tkinter`:
  - стартовое меню
  - отдельные окна управления сущностями
  - таблицы и формы редактирования
- Экспорт текущей таблицы из GUI в Google Sheets:
  - создание файла через Google Drive API
  - запись данных через Google Sheets API
- Docker Compose для backend с авто-перезапуском процесса при изменениях (`watchdog`)
- Генератор реалистичных тестовых данных через API (`seed_realistic_data.py`)

## Технологии

- Python 3.11+
- FastAPI
- Uvicorn
- SQLite3 (встроенный модуль Python)
- Tkinter
- Google Drive API / Google Sheets API
- Docker / Docker Compose

## Структура проекта

```text
.
├── src/
│   └── crm/
│       ├── api/
│       │   └── crm_api.py
│       └── db/
│           ├── crm_models.py
│           └── crm_sqlite_crud.py
├── ui/
│   └── crm_tkinter_app.py
├── integrations/
│   └── google/
│       ├── google_drive_crud.py
│       └── google_sheets_crud.py
├── docker/
│   └── fastapi/
│       └── Dockerfile
├── docker-compose.yml
├── seed_realistic_data.py
├── requirements.txt
└── .env.example
```

## Подготовка окружения

1. Скопируйте пример:

```bash
cp .env.example .env
```

2. Установите зависимости:

```bash
pip install -r requirements.txt
```

## Запуск backend (локально)

```bash
uvicorn src.crm.api.crm_api:app --reload
```

API по умолчанию: `http://localhost:8000`  
Swagger: `http://localhost:8000/docs`

## Запуск backend (Docker)

```bash
docker compose up -d --build
```

Проверка:

```bash
docker compose ps -a
```

## Запуск GUI

```bash
python ui/crm_tkinter_app.py
```

## Экспорт в Google Sheets из GUI

1. В стартовом окне нажмите **"Настройки Google"**.
2. Укажите:
   - JSON сервисного аккаунта (Sheets)
   - `client_secret.json` (OAuth для Drive)
   - ID папки Google Drive (опционально, но нужен для текущей логики создания отчетов)
3. Настройки сохраняются в `ui/google_settings.txt`.
4. В окне таблицы нажмите **"Выгрузить отчет"**.
5. После успеха появится окно со ссылкой и кнопкой **"Открыть"**.

## Генерация тестовых данных

Скрипт создает реалистичные данные через HTTP API.

По умолчанию: ~1000 клиентов, ~1000 сделок, ~1000 задач.

```bash
python seed_realistic_data.py
```

С параметрами:

```bash
python seed_realistic_data.py --base-url http://localhost:8000 --clients 1000 --deals 1000 --tasks 1000
```

## Важно для GitHub

- Секреты, локальные JSON-ключи Google, токены и SQLite-базы исключены из Git через `.gitignore`.
- Для настройки окружения используйте `.env.example`.
