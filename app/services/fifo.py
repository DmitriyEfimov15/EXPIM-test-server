from fastapi import HTTPException
from ..database import rows


def rebuild(db, product):
    batches = rows(
        db, "SELECT * FROM receipts WHERE product=:p ORDER BY day,id", p=product
    )
    db.exec_driver_sql(
        "DELETE FROM allocations WHERE sale IN (SELECT id FROM sales WHERE product=?)",
        (product,),
    )
    i = 0
    for sale in rows(
        db, "SELECT * FROM sales WHERE product=:p ORDER BY day,id", p=product
    ):
        remaining = sale["qty"]
        while remaining:
            if i == len(batches) or batches[i]["day"] > sale["day"]:
                raise HTTPException(
                    409, f"Недостаточно товара для продажи от {sale['day']}"
                )
            batch = batches[i]
            take = min(remaining, batch["qty"])
            db.exec_driver_sql(
                "INSERT INTO allocations VALUES (?,?,?)",
                (sale["id"], batch["id"], take),
            )
            remaining -= take
            batch["qty"] -= take
            if not batch["qty"]:
                i += 1
