from ..database import rows


def stock_at(db, **params):
    return rows(
        db,
        """WITH used AS (
        SELECT receipt,sum(a.qty) AS n FROM allocations a JOIN sales s ON s.id=a.sale
        WHERE s.day<=:end GROUP BY receipt)
        SELECT r.*,r.qty-coalesce(n,0) AS balance,(r.qty-coalesce(n,0))*price AS value
        FROM receipts r LEFT JOIN used ON receipt=r.id
        WHERE day<=:end AND (:product IS NULL OR product=:product)
        AND r.qty>coalesce(n,0) ORDER BY day,id""",
        **params,
    )
