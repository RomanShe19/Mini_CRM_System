from __future__ import annotations

import argparse
import json
import random
from datetime import datetime, timedelta
from urllib import error, request


FIRST_NAMES = [
    "Александр", "Максим", "Иван", "Дмитрий", "Сергей", "Андрей", "Екатерина", "Мария", "Ольга", "Анна",
    "Наталья", "Ирина", "Павел", "Николай", "Виктор", "Евгений", "Татьяна", "Юлия", "Ксения", "Елена",
]
LAST_NAMES = [
    "Иванов", "Петров", "Сидоров", "Смирнов", "Кузнецов", "Попов", "Васильев", "Новиков", "Федоров", "Михайлов",
    "Козлова", "Морозова", "Лебедева", "Соколова", "Волкова", "Семенова", "Павлова", "Орлова", "Романова", "Макарова",
]
CITIES = [
    "Москва", "Санкт-Петербург", "Казань", "Екатеринбург", "Новосибирск", "Краснодар", "Самара", "Нижний Новгород",
    "Ростов-на-Дону", "Воронеж", "Уфа", "Пермь", "Челябинск", "Омск", "Тюмень",
]
INDUSTRIES = [
    "ритейл", "IT", "логистика", "строительство", "медицина", "образование", "e-commerce", "финансы", "маркетинг",
    "производство",
]
TASK_ACTIONS = [
    "Позвонить", "Отправить КП", "Подготовить договор", "Согласовать условия", "Проверить оплату", "Уточнить ТЗ",
    "Отправить напоминание", "Провести демо", "Подготовить счет", "Обновить статус",
]


def api_request(base_url: str, method: str, path: str, payload: dict | None = None) -> dict:
    url = f"{base_url.rstrip('/')}{path}"
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = request.Request(url=url, method=method, data=data, headers=headers)
    try:
        with request.urlopen(req, timeout=20) as resp:
            raw = resp.read().decode("utf-8")
            if not raw:
                return {}
            return json.loads(raw)
    except error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"{method} {path} failed: HTTP {exc.code}: {body}") from exc
    except error.URLError as exc:
        raise RuntimeError(f"{method} {path} failed: {exc.reason}") from exc


def random_client(i: int) -> dict:
    first = random.choice(FIRST_NAMES)
    last = random.choice(LAST_NAMES)
    city = random.choice(CITIES)
    domain = random.choice(["mail.ru", "yandex.ru", "gmail.com", "bk.ru"])
    email = f"{first.lower()}.{last.lower()}{i}@{domain}"
    phone = f"+7{random.randint(9000000000, 9999999999)}"
    notes = f"Клиент из города {city}, сфера: {random.choice(INDUSTRIES)}."
    return {
        "name": f"{first} {last}",
        "email": email,
        "phone": phone,
        "notes": notes,
    }


def random_deal(client_id: int | None) -> dict:
    industry = random.choice(INDUSTRIES)
    city = random.choice(CITIES)
    amount = round(random.uniform(25000, 450000), 2)
    status = random.choice(["new", "in_progress", "won", "lost"])
    return {
        "title": f"Сделка по направлению {industry}",
        "description": f"Потенциальный контракт в городе {city}",
        "amount": amount,
        "status": status,
        "client_id": client_id,
    }


def random_task(client_id: int | None, deal_id: int | None) -> dict:
    action = random.choice(TASK_ACTIONS)
    due_date = (datetime.now() + timedelta(days=random.randint(1, 45))).strftime("%Y-%m-%d")
    status = random.choice(["todo", "todo", "done"])
    return {
        "title": f"{action} клиенту",
        "description": f"{action} и зафиксировать результат в CRM",
        "status": status,
        "due_date": due_date,
        "client_id": client_id,
        "deal_id": deal_id,
    }


def seed_clients(base_url: str, count: int) -> list[int]:
    ids: list[int] = []
    for i in range(count):
        created = api_request(base_url, "POST", "/clients", random_client(i))
        ids.append(int(created["id"]))
        if (i + 1) % 100 == 0:
            print(f"Клиенты: {i + 1}/{count}")
    return ids


def seed_deals(base_url: str, client_ids: list[int], count: int) -> list[int]:
    ids: list[int] = []
    for i in range(count):
        client_id = random.choice(client_ids) if client_ids and random.random() > 0.1 else None
        created = api_request(base_url, "POST", "/deals", random_deal(client_id))
        ids.append(int(created["id"]))
        if (i + 1) % 100 == 0:
            print(f"Сделки: {i + 1}/{count}")
    return ids


def seed_tasks(base_url: str, client_ids: list[int], deal_ids: list[int], count: int) -> None:
    for i in range(count):
        client_id = random.choice(client_ids) if client_ids and random.random() > 0.2 else None
        deal_id = random.choice(deal_ids) if deal_ids and random.random() > 0.35 else None
        api_request(base_url, "POST", "/tasks", random_task(client_id, deal_id))
        if (i + 1) % 100 == 0:
            print(f"Задачи: {i + 1}/{count}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Заполнение CRM реалистичными тестовыми данными через API.")
    parser.add_argument("--base-url", default="http://localhost:8000", help="Адрес API, по умолчанию http://localhost:8000")
    parser.add_argument("--clients", type=int, default=1000, help="Количество клиентов")
    parser.add_argument("--deals", type=int, default=1000, help="Количество сделок")
    parser.add_argument("--tasks", type=int, default=1000, help="Количество задач")
    args = parser.parse_args()

    print("Проверка API...")
    health = api_request(args.base_url, "GET", "/health")
    print("API OK:", health)

    print("Заполняем клиентов...")
    client_ids = seed_clients(args.base_url, args.clients)

    print("Заполняем сделки...")
    deal_ids = seed_deals(args.base_url, client_ids, args.deals)

    print("Заполняем задачи...")
    seed_tasks(args.base_url, client_ids, deal_ids, args.tasks)

    print("Готово.")
    print(f"Создано: clients={args.clients}, deals={args.deals}, tasks={args.tasks}")


if __name__ == "__main__":
    main()
