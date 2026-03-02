from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from src.crm.db.crm_sqlite_crud import CRMSQLiteCRUD


app = FastAPI(title="Mini CRM API", version="1.0.0")
PROJECT_ROOT = Path(__file__).resolve().parents[3]
DB_PATH = PROJECT_ROOT / "data" / "crm.sqlite3"
_db: CRMSQLiteCRUD | None = None


def get_db() -> CRMSQLiteCRUD:
    global _db
    if _db is None:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        _db = CRMSQLiteCRUD(db_path=str(DB_PATH))
    return _db


class ClientCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    email: Optional[str] = None
    phone: Optional[str] = None
    notes: Optional[str] = None


class ClientUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    status: Optional[str] = None
    notes: Optional[str] = None


class DealCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    description: Optional[str] = None
    amount: float = 0
    status: str = "new"
    client_id: Optional[int] = None


class DealUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    amount: Optional[float] = None
    status: Optional[str] = None
    client_id: Optional[int] = None


class OrderCreate(BaseModel):
    order_number: str = Field(min_length=1, max_length=100)
    description: Optional[str] = None
    total_amount: float = 0
    status: str = "new"
    client_id: Optional[int] = None
    deal_id: Optional[int] = None


class OrderUpdate(BaseModel):
    order_number: Optional[str] = None
    description: Optional[str] = None
    total_amount: Optional[float] = None
    status: Optional[str] = None
    client_id: Optional[int] = None
    deal_id: Optional[int] = None


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    description: Optional[str] = None
    status: str = "todo"
    due_date: Optional[str] = None
    client_id: Optional[int] = None
    deal_id: Optional[int] = None


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    due_date: Optional[str] = None
    client_id: Optional[int] = None
    deal_id: Optional[int] = None


class TaskDonePayload(BaseModel):
    done: bool = True


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/clients")
def create_client(payload: ClientCreate):
    return get_db().create_client(**payload.model_dump())


@app.get("/clients")
def list_clients():
    return get_db().list_clients()


@app.get("/clients/search")
def search_clients(q: str = Query(min_length=1)):
    return get_db().search_clients(q)


@app.get("/clients/{client_id}")
def get_client(client_id: int):
    client = get_db().get_client(client_id)
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    return client


@app.patch("/clients/{client_id}")
def update_client(client_id: int, payload: ClientUpdate):
    client = get_db().update_client(client_id, **payload.model_dump(exclude_unset=True))
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    return client


@app.patch("/clients/{client_id}/archive")
def archive_client(client_id: int):
    client = get_db().archive_client(client_id)
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    return client


@app.delete("/clients/{client_id}")
def delete_client(client_id: int):
    deleted = get_db().delete_client(client_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Client not found")
    return {"deleted": True}


@app.post("/deals")
def create_deal(payload: DealCreate):
    try:
        return get_db().create_deal(**payload.model_dump())
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid deal data: {exc}") from exc


@app.get("/deals")
def list_deals():
    return get_db().list_deals()


@app.get("/deals/search")
def search_deals(q: str = Query(min_length=1)):
    return get_db().search_deals(q)


@app.get("/deals/{deal_id}")
def get_deal(deal_id: int):
    deal = get_db().get_deal(deal_id)
    if not deal:
        raise HTTPException(status_code=404, detail="Deal not found")
    return deal


@app.patch("/deals/{deal_id}")
def update_deal(deal_id: int, payload: DealUpdate):
    try:
        deal = get_db().update_deal(deal_id, **payload.model_dump(exclude_unset=True))
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid deal data: {exc}") from exc
    if not deal:
        raise HTTPException(status_code=404, detail="Deal not found")
    return deal


@app.delete("/deals/{deal_id}")
def delete_deal(deal_id: int):
    deleted = get_db().delete_deal(deal_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Deal not found")
    return {"deleted": True}


@app.post("/orders")
def create_order(payload: OrderCreate):
    try:
        return get_db().create_order(**payload.model_dump())
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid order data: {exc}") from exc


@app.get("/orders")
def list_orders():
    return get_db().list_orders()


@app.get("/orders/{order_id}")
def get_order(order_id: int):
    order = get_db().get_order(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


@app.patch("/orders/{order_id}")
def update_order(order_id: int, payload: OrderUpdate):
    try:
        order = get_db().update_order(order_id, **payload.model_dump(exclude_unset=True))
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid order data: {exc}") from exc
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


@app.delete("/orders/{order_id}")
def delete_order(order_id: int):
    deleted = get_db().delete_order(order_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Order not found")
    return {"deleted": True}


@app.post("/tasks")
def create_task(payload: TaskCreate):
    try:
        return get_db().create_task(**payload.model_dump())
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid task data: {exc}") from exc


@app.get("/tasks")
def list_tasks():
    return get_db().list_tasks()


@app.get("/tasks/{task_id}")
def get_task(task_id: int):
    task = get_db().get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@app.patch("/tasks/{task_id}")
def update_task(task_id: int, payload: TaskUpdate):
    try:
        task = get_db().update_task(task_id, **payload.model_dump(exclude_unset=True))
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid task data: {exc}") from exc
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@app.patch("/tasks/{task_id}/done")
def mark_task_done(task_id: int, payload: TaskDonePayload):
    task = get_db().mark_task_done(task_id=task_id, done=payload.done)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@app.delete("/tasks/{task_id}")
def delete_task(task_id: int):
    deleted = get_db().delete_task(task_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"deleted": True}
