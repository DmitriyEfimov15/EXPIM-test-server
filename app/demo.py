from .database import ROOT, rows
from .services.operations import insert


def init(db):
    for sql in (ROOT / "schema.sql").read_text().split(";"):
        if sql.strip():
            db.exec_driver_sql(sql)
    if not rows(db, "SELECT id FROM products"):
        db.exec_driver_sql("INSERT INTO products VALUES (1,'Товар А'),(2,'Товар Б')")
        db.exec_driver_sql(
            "INSERT INTO marketplaces VALUES (1,'Ozon'),(2,'Wildberries')"
        )
        insert(db, "2026-12-01", 1, 1, 80000)
        insert(db, "2026-12-03", 1, 3, 100000)
        insert(db, "2026-12-04", 2, 5, 60000)
        insert(db, "2026-12-05", 1, 2, 150000, 1, 30000, 10000, 15000)
        insert(db, "2026-12-06", 1, 1, 150000, 2, 15000, 5000, 10000)
        insert(db, "2026-12-07", 2, 2, 120000, 1, 24000, 12000, 8000)


def reset(db):
    for table in (
        "allocations",
        "expenses",
        "sales",
        "receipts",
        "products",
        "marketplaces",
    ):
        db.exec_driver_sql(f"DELETE FROM {table}")
    init(db)
