WITH costs AS (
 SELECT a.sale, sum(a.qty*r.price) AS cost
 FROM allocations a JOIN receipts r ON r.id=a.receipt GROUP BY a.sale
), fees AS (
 SELECT sale,
 sum(CASE WHEN kind='commission' THEN amount ELSE 0 END) AS commission,
 sum(CASE WHEN kind='logistics' THEN amount ELSE 0 END) AS logistics,
 sum(CASE WHEN kind='ads' THEN amount ELSE 0 END) AS ads,
 sum(amount) AS expense FROM expenses GROUP BY sale
)
SELECT s.*, s.qty*s.price AS revenue, c.cost, f.commission, f.logistics, f.ads,
 f.expense, s.qty*s.price-c.cost-f.expense AS profit
FROM sales s JOIN costs c ON c.sale=s.id JOIN fees f ON f.sale=s.id
WHERE s.day BETWEEN :start AND :end AND (:product IS NULL OR s.product=:product)
AND (:market IS NULL OR s.market=:market)
ORDER BY s.day DESC,s.id DESC
