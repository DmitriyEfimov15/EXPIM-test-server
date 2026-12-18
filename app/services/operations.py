from fastapi import HTTPException
from ..database import rows
from .fifo import rebuild


def insert(db, day, product, qty, price, market=None, commission=0, logistics=0, ads=0):
    args = (str(day), product, qty, price)
    if market is None:
        key = db.exec_driver_sql(
            "INSERT INTO receipts(day,product,qty,price) VALUES (?,?,?,?)", args
        ).lastrowid
    else:
        key = db.exec_driver_sql(
            "INSERT INTO sales(day,product,qty,price,market) VALUES (?,?,?,?,?)",
            (*args, market),
        ).lastrowid
        db.exec_driver_sql(
            "INSERT INTO expenses VALUES (?,?,?)",
            [
                (key, "commission", commission),
                (key, "logistics", logistics),
                (key, "ads", ads),
            ],
        )
    rebuild(db, product)
    return {"id": key}


def update(
    db, key, day, product, qty, price, market=None, commission=0, logistics=0, ads=0
):
    table = "sales" if market is not None else "receipts"
    previous = rows(db, f"SELECT product FROM {table} WHERE id=:key", key=key)
    if not previous:
        raise HTTPException(404, "Операция не найдена")
    db.exec_driver_sql(
        f"UPDATE {table} SET day=?,product=?,qty=?,price=? WHERE id=?",
        (str(day), product, qty, price, key),
    )
    if market is not None:
        db.exec_driver_sql("UPDATE sales SET market=? WHERE id=?", (market, key))
        db.exec_driver_sql(
            "UPDATE expenses SET amount=? WHERE sale=? AND kind=?",
            [
                (commission, key, "commission"),
                (logistics, key, "logistics"),
                (ads, key, "ads"),
            ],
        )
    for affected in sorted({previous[0]["product"], product}):
        rebuild(db, affected)
    return {"id": key}
