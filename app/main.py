import os
from contextlib import asynccontextmanager, contextmanager
from datetime import date
from fastapi import FastAPI, HTTPException, Request
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from secrets import compare_digest
from fastapi import Header
from .schemas import Receipt, Sale
from .demo import init, reset
from .database import rows
from .services.analytics import report
from .services.operations import insert, update

engine = create_engine(
    "sqlite:///" + os.getenv("DB_PATH", "expim.db"),
    connect_args={"check_same_thread": False},
)


@contextmanager
def transaction(write=False):
    with engine.begin() as db:
        db.exec_driver_sql("PRAGMA foreign_keys=ON")
        db.exec_driver_sql("BEGIN IMMEDIATE" if write else "BEGIN")
        try:
            yield db
        except IntegrityError:
            raise HTTPException(422, "Проверьте товар и площадку")


@asynccontextmanager
async def lifespan(app):
    with transaction(True) as db:
        init(db)
    yield


app = FastAPI(title="EXPIM", lifespan=lifespan)


@app.post("/api/receipts", status_code=201)
def receipt(data: Receipt):
    with transaction(True) as db:
        return insert(db, **data.model_dump())


@app.post("/api/sales", status_code=201)
def sale(data: Sale):
    with transaction(True) as db:
        return insert(db, **data.model_dump())


@app.get("/api/products")
@app.get("/api/marketplaces")
def catalog(request: Request):
    with transaction() as db:
        return rows(
            db,
            "SELECT * FROM products"
            if request.url.path.endswith("products")
            else "SELECT * FROM marketplaces",
        )


@app.get("/api/sales/{key}")
def detail(key: int):
    with transaction() as db:
        data = rows(
            db,
            """SELECT r.id,r.day,a.qty,r.price FROM allocations a
            JOIN receipts r ON r.id=a.receipt WHERE sale=:key ORDER BY day,r.id""",
            key=key,
        )
        if not data:
            raise HTTPException(404, "Продажа не найдена")
        return data


@app.get("/api/dashboard")
@app.get("/api/analytics")
@app.get("/api/expenses")
@app.get("/api/sales")
@app.get("/api/receipts")
@app.get("/api/inventory")
def dashboard(
    request: Request,
    date_from: date = date.min,
    date_to: date = date.max,
    product_id: int | None = None,
    marketplace_id: int | None = None,
):
    with transaction() as db:
        data = report(db, date_from, date_to, product_id, marketplace_id)
        return data.get(request.url.path.split("/")[-1], data)


@app.put("/api/receipts/{key}")
def edit_receipt(key: int, data: Receipt):
    with transaction(True) as db:
        return update(db, key, **data.model_dump())


@app.put("/api/sales/{key}")
def edit_sale(key: int, data: Sale):
    with transaction(True) as db:
        return update(db, key, **data.model_dump())


@app.get("/api/demo")
def demo():
    return {"enabled": bool(os.getenv("DEMO_RESET_TOKEN"))}


@app.post("/api/demo/reset")
def restore(x_demo_token: str = Header(default="")):
    token = os.getenv("DEMO_RESET_TOKEN")
    if not token or not compare_digest(x_demo_token.encode(), token.encode()):
        raise HTTPException(403, "Сброс отключён или код неверен")
    with transaction(True) as db:
        reset(db)
    return {"ok": True}
