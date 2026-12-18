import pytest
from sqlalchemy import create_engine
from fastapi.testclient import TestClient
from app import main


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "engine", create_engine(f"sqlite:///{tmp_path}/test.db"))
    with TestClient(main.app) as client:
        yield client


def data(api):
    return api.get("/api/dashboard").json()


def test_fifo(api):
    assert [(b["qty"], b["price"]) for b in api.get("/api/sales/1").json()] == [
        (1, 80000),
        (1, 100000),
    ]
    assert data(api)["sales"][-1]["cost"] == 180000


def test_totals(api):
    d = data(api)
    assert d["totals"] == dict(
        revenue=690000,
        cost=400000,
        profit=161000,
        margin=23.33,
        expense=129000,
        qty=5,
        commission=69000,
        ads=33000,
        logistics=27000,
    )
    assert (d["stock"], d["units"]) == (280000, 4)


def test_rollback(api):
    before = data(api)
    assert (
        api.post(
            "/api/sales",
            json=dict(
                day="2026-12-05",
                product=1,
                qty=2,
                price=100,
                market=1,
                commission=0,
                logistics=0,
                ads=0,
            ),
        ).status_code
        == 409
    )
    assert data(api) == before


def test_dates(api):
    d = api.get("/api/dashboard?date_from=2026-12-06&date_to=2026-12-06").json()
    assert d["totals"]["profit"] == 20000 and d["stock"] == 400000
    assert (
        api.post(
            "/api/receipts", json=dict(day="2026-12-02", qty=1, price=50000, product=1)
        ).status_code
        == 201
    )
    assert data(api)["sales"][-1]["cost"] == 130000


def test_edit_receipt_and_rollback(api):
    body = dict(day="2026-12-01", qty=1, price=75000, product=1)
    assert api.put("/api/receipts/1", json=body).status_code == 200
    before = data(api)
    assert before["totals"]["profit"] == 166000
    assert api.put("/api/receipts/2", json={**body, "product": 2}).status_code == 409
    assert data(api) == before
    assert api.put("/api/receipts/999", json=body).status_code == 404


def test_move_sale_between_products(api):
    body = dict(
        day="2026-12-06",
        qty=1,
        price=100000,
        product=2,
        market=1,
        commission=100,
        logistics=200,
        ads=300,
    )
    assert api.put("/api/sales/2", json=body).status_code == 200
    d = data(api)
    assert d["stock"] == 320000 and d["totals"]["profit"] == 180400
    assert d["sales"][1]["expense"] == 600
    assert [x["balance"] for x in d["inventory"]] == [2, 2]
    assert (
        api.put("/api/sales/2", json={**body, "day": "2026-12-01"}).status_code == 409
    )
    assert data(api) == d


def test_reset_guard_and_restore(api, monkeypatch):
    monkeypatch.delenv("DEMO_RESET_TOKEN", raising=False)
    initial = data(api)
    api.post("/api/receipts", json=dict(day="2026-12-02", qty=2, price=2, product=2))
    assert api.post("/api/demo/reset").status_code == 403
    monkeypatch.setenv("DEMO_RESET_TOKEN", "test-only")
    assert (
        api.post("/api/demo/reset", headers={"X-Demo-Token": "wrong"}).status_code
        == 403
    )
    assert data(api) != initial
    assert (
        api.post("/api/demo/reset", headers={"X-Demo-Token": "test-only"}).status_code
        == 200
    )
    assert data(api) == initial


def test_loss_empty_and_period(api):
    assert (
        api.get("/api/dashboard?date_to=2026-11-30").json()["totals"]["margin"] is None
    )
    assert (
        api.get("/api/dashboard?date_from=2026-12-02&date_to=2026-12-01").status_code
        == 422
    )
    before = data(api)
    body = dict(
        day="2026-12-08",
        product=1,
        qty=1,
        price=0,
        market=1,
        commission=1,
        logistics=2,
        ads=3,
    )
    assert api.post("/api/sales", json=body).status_code == 201
    t = api.get("/api/dashboard?date_from=2026-12-08").json()["totals"]
    assert t["profit"] == -100006 and t["margin"] is None
    assert api.get("/api/dashboard?date_to=2026-12-07").json() == before
