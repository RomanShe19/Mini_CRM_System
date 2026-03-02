from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Generator, Optional


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


_UNSET = object()


class CRMSQLiteCRUD:
    def __init__(self, db_path: str = "crm.sqlite3") -> None:
        self.db_path = db_path
        self._initialize_db()

    @contextmanager
    def _connect(self) -> Generator[sqlite3.Connection, None, None]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _initialize_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS clients (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT,
                    phone TEXT,
                    status TEXT NOT NULL DEFAULT 'active',
                    notes TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS deals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    description TEXT,
                    amount REAL NOT NULL DEFAULT 0,
                    status TEXT NOT NULL DEFAULT 'new',
                    client_id INTEGER,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE SET NULL
                );

                CREATE TABLE IF NOT EXISTS orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_number TEXT NOT NULL UNIQUE,
                    description TEXT,
                    total_amount REAL NOT NULL DEFAULT 0,
                    status TEXT NOT NULL DEFAULT 'new',
                    client_id INTEGER,
                    deal_id INTEGER,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE SET NULL,
                    FOREIGN KEY (deal_id) REFERENCES deals(id) ON DELETE SET NULL
                );

                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    description TEXT,
                    status TEXT NOT NULL DEFAULT 'todo',
                    due_date TEXT,
                    client_id INTEGER,
                    deal_id INTEGER,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE SET NULL,
                    FOREIGN KEY (deal_id) REFERENCES deals(id) ON DELETE SET NULL
                );
                """
            )

    @staticmethod
    def _row_to_dict(row: Optional[sqlite3.Row]) -> Optional[dict[str, Any]]:
        if row is None:
            return None
        return {key: row[key] for key in row.keys()}

    # -----------------------------
    # Clients CRUD
    # -----------------------------
    def create_client(self, name: str, email: str | None = None, phone: str | None = None, notes: str | None = None) -> dict[str, Any]:
        now = _utc_now_iso()
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO clients (name, email, phone, status, notes, created_at, updated_at)
                VALUES (?, ?, ?, 'active', ?, ?, ?)
                """,
                (name, email, phone, notes, now, now),
            )
            client_id = cursor.lastrowid
            row = conn.execute("SELECT * FROM clients WHERE id = ?", (client_id,)).fetchone()
            return self._row_to_dict(row) or {}

    def list_clients(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM clients ORDER BY id DESC").fetchall()
            return [self._row_to_dict(r) for r in rows if r]

    def get_client(self, client_id: int) -> Optional[dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM clients WHERE id = ?", (client_id,)).fetchone()
            return self._row_to_dict(row)

    def update_client(
        self,
        client_id: int,
        name: Any = _UNSET,
        email: Any = _UNSET,
        phone: Any = _UNSET,
        status: Any = _UNSET,
        notes: Any = _UNSET,
    ) -> Optional[dict[str, Any]]:
        current = self.get_client(client_id)
        if current is None:
            return None

        updated = {
            "name": current["name"] if name is _UNSET else name,
            "email": current["email"] if email is _UNSET else email,
            "phone": current["phone"] if phone is _UNSET else phone,
            "status": current["status"] if status is _UNSET else status,
            "notes": current["notes"] if notes is _UNSET else notes,
            "updated_at": _utc_now_iso(),
        }

        with self._connect() as conn:
            conn.execute(
                """
                UPDATE clients
                SET name = ?, email = ?, phone = ?, status = ?, notes = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    updated["name"],
                    updated["email"],
                    updated["phone"],
                    updated["status"],
                    updated["notes"],
                    updated["updated_at"],
                    client_id,
                ),
            )
            row = conn.execute("SELECT * FROM clients WHERE id = ?", (client_id,)).fetchone()
            return self._row_to_dict(row)

    def archive_client(self, client_id: int) -> Optional[dict[str, Any]]:
        return self.update_client(client_id=client_id, status="archived")

    def delete_client(self, client_id: int) -> bool:
        with self._connect() as conn:
            cursor = conn.execute("DELETE FROM clients WHERE id = ?", (client_id,))
            return cursor.rowcount > 0

    def search_clients(self, query: str) -> list[dict[str, Any]]:
        pattern = f"%{query}%"
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM clients
                WHERE LOWER(name) LIKE LOWER(?)
                   OR LOWER(COALESCE(email, '')) LIKE LOWER(?)
                   OR LOWER(COALESCE(phone, '')) LIKE LOWER(?)
                   OR LOWER(COALESCE(notes, '')) LIKE LOWER(?)
                ORDER BY id DESC
                """,
                (pattern, pattern, pattern, pattern),
            ).fetchall()
            return [self._row_to_dict(r) for r in rows if r]

    # -----------------------------
    # Deals CRUD
    # -----------------------------
    def create_deal(
        self,
        title: str,
        description: str | None = None,
        amount: float = 0,
        status: str = "new",
        client_id: int | None = None,
    ) -> dict[str, Any]:
        now = _utc_now_iso()
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO deals (title, description, amount, status, client_id, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (title, description, amount, status, client_id, now, now),
            )
            deal_id = cursor.lastrowid
            row = conn.execute("SELECT * FROM deals WHERE id = ?", (deal_id,)).fetchone()
            return self._row_to_dict(row) or {}

    def list_deals(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM deals ORDER BY id DESC").fetchall()
            return [self._row_to_dict(r) for r in rows if r]

    def get_deal(self, deal_id: int) -> Optional[dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM deals WHERE id = ?", (deal_id,)).fetchone()
            return self._row_to_dict(row)

    def update_deal(
        self,
        deal_id: int,
        title: Any = _UNSET,
        description: Any = _UNSET,
        amount: Any = _UNSET,
        status: Any = _UNSET,
        client_id: Any = _UNSET,
    ) -> Optional[dict[str, Any]]:
        current = self.get_deal(deal_id)
        if current is None:
            return None

        updated = {
            "title": current["title"] if title is _UNSET else title,
            "description": current["description"] if description is _UNSET else description,
            "amount": current["amount"] if amount is _UNSET else amount,
            "status": current["status"] if status is _UNSET else status,
            "client_id": current["client_id"] if client_id is _UNSET else client_id,
            "updated_at": _utc_now_iso(),
        }
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE deals
                SET title = ?, description = ?, amount = ?, status = ?, client_id = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    updated["title"],
                    updated["description"],
                    updated["amount"],
                    updated["status"],
                    updated["client_id"],
                    updated["updated_at"],
                    deal_id,
                ),
            )
            row = conn.execute("SELECT * FROM deals WHERE id = ?", (deal_id,)).fetchone()
            return self._row_to_dict(row)

    def delete_deal(self, deal_id: int) -> bool:
        with self._connect() as conn:
            cursor = conn.execute("DELETE FROM deals WHERE id = ?", (deal_id,))
            return cursor.rowcount > 0

    def search_deals(self, query: str) -> list[dict[str, Any]]:
        pattern = f"%{query}%"
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM deals
                WHERE LOWER(title) LIKE LOWER(?)
                   OR LOWER(COALESCE(description, '')) LIKE LOWER(?)
                   OR CAST(amount AS TEXT) LIKE ?
                ORDER BY id DESC
                """,
                (pattern, pattern, pattern),
            ).fetchall()
            return [self._row_to_dict(r) for r in rows if r]

    # -----------------------------
    # Orders CRUD
    # -----------------------------
    def create_order(
        self,
        order_number: str,
        description: str | None = None,
        total_amount: float = 0,
        status: str = "new",
        client_id: int | None = None,
        deal_id: int | None = None,
    ) -> dict[str, Any]:
        now = _utc_now_iso()
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO orders (order_number, description, total_amount, status, client_id, deal_id, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (order_number, description, total_amount, status, client_id, deal_id, now, now),
            )
            order_id = cursor.lastrowid
            row = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
            return self._row_to_dict(row) or {}

    def list_orders(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
            return [self._row_to_dict(r) for r in rows if r]

    def get_order(self, order_id: int) -> Optional[dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
            return self._row_to_dict(row)

    def update_order(
        self,
        order_id: int,
        order_number: Any = _UNSET,
        description: Any = _UNSET,
        total_amount: Any = _UNSET,
        status: Any = _UNSET,
        client_id: Any = _UNSET,
        deal_id: Any = _UNSET,
    ) -> Optional[dict[str, Any]]:
        current = self.get_order(order_id)
        if current is None:
            return None

        updated = {
            "order_number": current["order_number"] if order_number is _UNSET else order_number,
            "description": current["description"] if description is _UNSET else description,
            "total_amount": current["total_amount"] if total_amount is _UNSET else total_amount,
            "status": current["status"] if status is _UNSET else status,
            "client_id": current["client_id"] if client_id is _UNSET else client_id,
            "deal_id": current["deal_id"] if deal_id is _UNSET else deal_id,
            "updated_at": _utc_now_iso(),
        }
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE orders
                SET order_number = ?, description = ?, total_amount = ?, status = ?, client_id = ?, deal_id = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    updated["order_number"],
                    updated["description"],
                    updated["total_amount"],
                    updated["status"],
                    updated["client_id"],
                    updated["deal_id"],
                    updated["updated_at"],
                    order_id,
                ),
            )
            row = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
            return self._row_to_dict(row)

    def delete_order(self, order_id: int) -> bool:
        with self._connect() as conn:
            cursor = conn.execute("DELETE FROM orders WHERE id = ?", (order_id,))
            return cursor.rowcount > 0

    # -----------------------------
    # Tasks CRUD
    # -----------------------------
    def create_task(
        self,
        title: str,
        description: str | None = None,
        status: str = "todo",
        due_date: str | None = None,
        client_id: int | None = None,
        deal_id: int | None = None,
    ) -> dict[str, Any]:
        now = _utc_now_iso()
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO tasks (title, description, status, due_date, client_id, deal_id, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (title, description, status, due_date, client_id, deal_id, now, now),
            )
            task_id = cursor.lastrowid
            row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
            return self._row_to_dict(row) or {}

    def list_tasks(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM tasks ORDER BY id DESC").fetchall()
            return [self._row_to_dict(r) for r in rows if r]

    def get_task(self, task_id: int) -> Optional[dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
            return self._row_to_dict(row)

    def update_task(
        self,
        task_id: int,
        title: Any = _UNSET,
        description: Any = _UNSET,
        status: Any = _UNSET,
        due_date: Any = _UNSET,
        client_id: Any = _UNSET,
        deal_id: Any = _UNSET,
    ) -> Optional[dict[str, Any]]:
        current = self.get_task(task_id)
        if current is None:
            return None

        updated = {
            "title": current["title"] if title is _UNSET else title,
            "description": current["description"] if description is _UNSET else description,
            "status": current["status"] if status is _UNSET else status,
            "due_date": current["due_date"] if due_date is _UNSET else due_date,
            "client_id": current["client_id"] if client_id is _UNSET else client_id,
            "deal_id": current["deal_id"] if deal_id is _UNSET else deal_id,
            "updated_at": _utc_now_iso(),
        }
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE tasks
                SET title = ?, description = ?, status = ?, due_date = ?, client_id = ?, deal_id = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    updated["title"],
                    updated["description"],
                    updated["status"],
                    updated["due_date"],
                    updated["client_id"],
                    updated["deal_id"],
                    updated["updated_at"],
                    task_id,
                ),
            )
            row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
            return self._row_to_dict(row)

    def mark_task_done(self, task_id: int, done: bool = True) -> Optional[dict[str, Any]]:
        return self.update_task(task_id=task_id, status="done" if done else "todo")

    def delete_task(self, task_id: int) -> bool:
        with self._connect() as conn:
            cursor = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            return cursor.rowcount > 0
