from fastapi import HTTPException
from ..database import rows, ROOT
from .inventory import stock_at

REPORT = (ROOT / "reporting.sql").read_text()


def totals(items):
    result = {
        k: sum(item[k] for item in items)
        for k in (
            "qty",
            "revenue",
            "cost",
            "expense",
            "profit",
            "commission",
            "logistics",
            "ads",
        )
    }
    result["margin"] = (
        round(result["profit"] * 100 / result["revenue"], 2)
        if result["revenue"]
        else None
    )
    return result


def report(db, start, end, product, market):
    if start > end:
        raise HTTPException(422, "Проверьте даты периода")
    params = dict(start=str(start), end=str(end), product=product, market=market)
    sales = rows(db, REPORT, **params)
    receipts = rows(
        db,
        """SELECT * FROM receipts WHERE day BETWEEN :start AND :end
        AND (:product IS NULL OR product=:product) ORDER BY day DESC,id DESC""",
        **params,
    )
    inventory = stock_at(db, **params)

    def group(field):
        return [
            dict(key=k, **totals([s for s in sales if s[field] == k]))
            for k in sorted({s[field] for s in sales})
        ]

    return dict(
        sales=sales,
        receipts=receipts,
        inventory=inventory,
        expenses=group("market"),
        analytics=dict(
            products=group("product"), markets=group("market"), days=group("day")
        ),
        totals=totals(sales),
        stock=sum(i["value"] for i in inventory),
        units=sum(i["balance"] for i in inventory),
    )
