from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional


class ClientStatus(str, Enum):
    ACTIVE = "active"
    ARCHIVED = "archived"
    DELETED = "deleted"


class DealStatus(str, Enum):
    NEW = "new"
    IN_PROGRESS = "in_progress"
    WON = "won"
    LOST = "lost"
    ARCHIVED = "archived"


class OrderStatus(str, Enum):
    NEW = "new"
    PAID = "paid"
    SHIPPED = "shipped"
    COMPLETED = "completed"
    CANCELED = "canceled"


class TaskStatus(str, Enum):
    TODO = "todo"
    DONE = "done"


# SQLite types: INTEGER, REAL, TEXT
@dataclass
class ClientModel:
    id: Optional[int]
    name: str
    email: Optional[str]
    phone: Optional[str]
    status: ClientStatus
    notes: Optional[str]
    created_at: datetime
    updated_at: datetime


@dataclass
class DealModel:
    id: Optional[int]
    title: str
    description: Optional[str]
    amount: float
    status: DealStatus
    client_id: Optional[int]
    created_at: datetime
    updated_at: datetime


@dataclass
class OrderModel:
    id: Optional[int]
    order_number: str
    description: Optional[str]
    total_amount: float
    status: OrderStatus
    client_id: Optional[int]
    deal_id: Optional[int]
    created_at: datetime
    updated_at: datetime


@dataclass
class TaskModel:
    id: Optional[int]
    title: str
    description: Optional[str]
    status: TaskStatus
    due_date: Optional[str]
    client_id: Optional[int]
    deal_id: Optional[int]
    created_at: datetime
    updated_at: datetime
