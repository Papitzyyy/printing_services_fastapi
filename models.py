from datetime import datetime, timezone
from enum import Enum
from typing import Optional
from uuid import uuid4

from sqlmodel import Field, SQLModel


class PrintType(str, Enum):
    black_white = "black_white"
    colored = "colored"
    photo = "photo"


class Status(str, Enum):
    pending = "pending"
    completed = "completed"


class Order(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    user_id: str = Field(index=True)
    pages: int
    print_type: PrintType
    filename: Optional[str] = None
    status: Status = Field(default=Status.pending)
    cost: float
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
