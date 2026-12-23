import os

os.environ["DATABASE_URL"] = "sqlite:///./test.db"
os.environ["ADMIN_KEY"] = "test-key"

import pytest
from fastapi.testclient import TestClient
from sqlmodel import SQLModel

from database import engine
from main import app

ADMIN = {"X-Admin-Key": "test-key"}


@pytest.fixture
def client():
    SQLModel.metadata.drop_all(engine)
    with TestClient(app) as c:
        yield c


def new_order(client, **changes):
    order = {"user_id": "2023-0001", "pages": 3, "print_type": "colored", **changes}
    return client.post("/orders", json=order)


def test_cost_is_worked_out_by_the_server(client):
    response = new_order(client, cost=0)
    assert response.status_code == 201
    assert response.json()["cost"] == 15.0
    assert response.json()["created_at"].endswith(("Z", "+00:00"))


@pytest.mark.parametrize("bad", [{"pages": 0}, {"pages": -10}, {"pages": 501}, {"user_id": ""},
                                 {"user_id": "<img src=x>"}, {"print_type": "gold"}, {"filename": "a" * 121}])
def test_bad_input_is_refused(client, bad):
    assert new_order(client, **bad).status_code == 422


def test_staff_routes_need_the_key(client):
    order_id = new_order(client).json()["id"]
    assert client.get("/orders").status_code == 401
    assert client.get("/orders", headers={"X-Admin-Key": "guess"}).status_code == 401
    assert client.patch(f"/orders/{order_id}/status", json={"status": "completed"}).status_code == 401
    assert len(client.get("/orders", headers=ADMIN).json()) == 1


def test_mark_done(client):
    order_id = new_order(client).json()["id"]
    url = f"/orders/{order_id}/status"
    assert client.patch(url, json={"status": "banana"}, headers=ADMIN).status_code == 422
    assert client.patch(url, json={"status": "completed"}, headers=ADMIN).json()["status"] == "completed"


def test_students_see_their_own_orders_newest_first(client):
    new_order(client, pages=1)
    new_order(client, pages=2)
    new_order(client, user_id="someone-else")
    assert [o["pages"] for o in client.get("/users/2023-0001/orders").json()] == [2, 1]


def test_missing_order_and_web_page(client):
    assert client.get("/orders/nope").status_code == 404
    assert "Papiprints" in client.get("/").text
    assert client.get("/prices").json()["photo"] == 20.0
