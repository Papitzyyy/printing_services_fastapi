import os
import secrets
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator
from sqlmodel import Session, select

from database import get_session, init_db
from models import Order, PrintType, Status

# Price in PHP per page. The web page reads these from /prices.
PRICES = {
    PrintType.black_white: 2.0,
    PrintType.colored: 5.0,
    PrintType.photo: 20.0,
}
MAX_PAGES = 500
STUDENT_ID = r"^[A-Za-z0-9_-]{1,32}$"


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Papiprints Printing Service",
    description="Backend API for student printing orders",
    version="0.2.0",
    lifespan=lifespan,
)


class OrderCreate(BaseModel):
    user_id: str = Field(pattern=STUDENT_ID)
    pages: int = Field(ge=1, le=MAX_PAGES)
    print_type: PrintType
    filename: Optional[str] = Field(default=None, max_length=120)


class OrderResponse(OrderCreate):
    id: str
    status: Status
    cost: float
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def mark_as_utc(cls, value: datetime) -> datetime:
        # SQLite forgets the time zone, so the browser would read UTC as local time.
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


class StatusUpdate(BaseModel):
    status: Status


def require_admin(x_admin_key: str = Header(default="")):
    """Staff routes need the key set in the ADMIN_KEY environment variable."""
    key = os.getenv("ADMIN_KEY", "")
    if not key:
        raise HTTPException(503, "Set ADMIN_KEY on the server to use the admin panel")
    if not secrets.compare_digest(x_admin_key.encode(), key.encode()):
        raise HTTPException(401, "Wrong admin key")


def newest_first(query):
    return query.order_by(Order.created_at.desc())


@app.get("/prices")
def get_prices():
    return PRICES


@app.post("/orders", response_model=OrderResponse, status_code=201)
def create_order(order: OrderCreate, session: Session = Depends(get_session)):
    """Create a new print order. The server works out the cost."""
    db_order = Order(**order.model_dump(), cost=order.pages * PRICES[order.print_type])
    session.add(db_order)
    session.commit()
    session.refresh(db_order)
    return db_order


@app.get("/orders", response_model=List[OrderResponse], dependencies=[Depends(require_admin)])
def list_orders(session: Session = Depends(get_session)):
    """All orders (staff only)."""
    return session.exec(newest_first(select(Order))).all()


@app.get("/orders/{order_id}", response_model=OrderResponse)
def get_order(order_id: str, session: Session = Depends(get_session)):
    order = session.get(Order, order_id)
    if not order:
        raise HTTPException(404, "Order not found")
    return order


@app.patch("/orders/{order_id}/status", response_model=OrderResponse, dependencies=[Depends(require_admin)])
def update_status(order_id: str, update: StatusUpdate, session: Session = Depends(get_session)):
    """Change an order's status (staff only)."""
    order = session.get(Order, order_id)
    if not order:
        raise HTTPException(404, "Order not found")
    order.status = update.status
    session.add(order)
    session.commit()
    session.refresh(order)
    return order


@app.get("/users/{user_id}/orders", response_model=List[OrderResponse])
def get_user_orders(user_id: str, session: Session = Depends(get_session)):
    """One student's orders."""
    return session.exec(newest_first(select(Order).where(Order.user_id == user_id))).all()


# The web page is served by the same app, so no CORS setup is needed. Keep this last.
app.mount("/", StaticFiles(directory=Path(__file__).parent / "frontend", html=True), name="frontend")
