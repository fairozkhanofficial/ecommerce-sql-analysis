-- SQL for Data Analysis - ecommerce database
-- SQLite 3.35. Each query answers one business question and is numbered,
-- so the runner script can save its output separately.
-- Revenue below always means delivered orders only, unless the query says otherwise.


-- ============================================================
-- a. SELECT, WHERE, ORDER BY, GROUP BY
-- ============================================================

-- Q01: The ten most expensive Electronics products.
SELECT product_name, price
FROM products
WHERE category = 'Electronics'
ORDER BY price DESC
LIMIT 10;

-- Q02: Monthly revenue from delivered orders. strftime pulls the
-- year-month out of the date so GROUP BY can roll orders up per month.
SELECT strftime('%Y-%m', o.order_date) AS month,
       ROUND(SUM(oi.quantity * oi.price_each), 0) AS revenue
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
WHERE o.status = 'delivered'
GROUP BY month
ORDER BY month;


-- ============================================================
-- b. JOINS (INNER, LEFT, RIGHT)
-- ============================================================

-- Q03: Top ten customers by lifetime spend. INNER JOIN keeps only
-- customers that really have orders.
SELECT c.name, c.city,
       COUNT(DISTINCT o.order_id) AS orders_placed,
       ROUND(SUM(oi.quantity * oi.price_each), 0) AS total_spend
FROM customers c
INNER JOIN orders o       ON o.customer_id = c.customer_id
INNER JOIN order_items oi ON oi.order_id = o.order_id
WHERE o.status = 'delivered'
GROUP BY c.customer_id
ORDER BY total_spend DESC
LIMIT 10;

-- Q04: Customers who signed up but never placed an order.
-- LEFT JOIN keeps every customer; the ones with no match show NULL.
SELECT c.customer_id, c.name, c.signup_date
FROM customers c
LEFT JOIN orders o ON o.customer_id = c.customer_id
WHERE o.order_id IS NULL
ORDER BY c.signup_date;

-- Q05: Products that have never been ordered.
-- This is the RIGHT JOIN case: order_items RIGHT JOIN products.
-- My SQLite version (3.35) does not support RIGHT JOIN yet (it arrived
-- in 3.39), but a RIGHT JOIN is just a LEFT JOIN with the tables
-- swapped, so this is the exact same result written the portable way.
SELECT p.product_id, p.product_name, p.category, p.price
FROM products p
LEFT JOIN order_items oi ON oi.product_id = p.product_id
WHERE oi.item_id IS NULL;


-- ============================================================
-- c. Subqueries
-- ============================================================

-- Q06: Customers whose lifetime spend is above the average customer's
-- lifetime spend. The inner query computes per-customer totals, the
-- middle one averages them, the outer one filters.
SELECT name, total_spend
FROM (
    SELECT c.customer_id, c.name,
           ROUND(SUM(oi.quantity * oi.price_each), 0) AS total_spend
    FROM customers c
    JOIN orders o       ON o.customer_id = c.customer_id
    JOIN order_items oi ON oi.order_id = o.order_id
    WHERE o.status = 'delivered'
    GROUP BY c.customer_id
)
WHERE total_spend > (
    SELECT AVG(spend) FROM (
        SELECT SUM(oi.quantity * oi.price_each) AS spend
        FROM orders o
        JOIN order_items oi ON oi.order_id = o.order_id
        WHERE o.status = 'delivered'
        GROUP BY o.customer_id
    )
)
ORDER BY total_spend DESC
LIMIT 15;

-- Q07: Products priced above their own category's average price.
-- A correlated subquery: the inner AVG runs once per category.
SELECT product_name, category, price
FROM products p1
WHERE price > (
    SELECT AVG(price) FROM products p2 WHERE p2.category = p1.category
)
ORDER BY category, price DESC;


-- ============================================================
-- d. Aggregate functions
-- ============================================================

-- Q08: The classic interview metric - average revenue per user (ARPU),
-- plus average order value. Revenue divided by distinct buyers.
SELECT ROUND(SUM(oi.quantity * oi.price_each), 0)                                   AS total_revenue,
       COUNT(DISTINCT o.customer_id)                                               AS buyers,
       ROUND(SUM(oi.quantity * oi.price_each) / COUNT(DISTINCT o.customer_id), 0)  AS revenue_per_user,
       ROUND(SUM(oi.quantity * oi.price_each) / COUNT(DISTINCT o.order_id), 0)     AS avg_order_value
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
WHERE o.status = 'delivered';

-- Q09: Category revenue, but only categories above 400k.
-- WHERE filters rows before grouping (delivered orders only);
-- HAVING filters groups after aggregation. That is the whole
-- difference between the two.
SELECT p.category,
       ROUND(SUM(oi.quantity * oi.price_each), 0) AS revenue
FROM order_items oi
JOIN orders o   ON o.order_id = oi.order_id
JOIN products p ON p.product_id = oi.product_id
WHERE o.status = 'delivered'
GROUP BY p.category
HAVING SUM(oi.quantity * oi.price_each) > 400000
ORDER BY revenue DESC;


-- ============================================================
-- e. Views
-- ============================================================

-- Q10: A view that hides the three-table join, so any later analysis
-- can treat per-customer spend like a simple table.
DROP VIEW IF EXISTS customer_spend;
CREATE VIEW customer_spend AS
SELECT c.customer_id, c.name, COALESCE(c.city, 'Unknown') AS city,
       COUNT(DISTINCT o.order_id) AS orders_placed,
       SUM(oi.quantity * oi.price_each) AS total_spend
FROM customers c
JOIN orders o       ON o.customer_id = c.customer_id
JOIN order_items oi ON oi.order_id = o.order_id
WHERE o.status = 'delivered'
GROUP BY c.customer_id;

-- quick check that the view works
SELECT name, city, orders_placed, ROUND(total_spend, 0) AS total_spend
FROM customer_spend
ORDER BY total_spend DESC
LIMIT 5;

-- Q11: Using the view: which city brings the most revenue.
-- COALESCE in the view already turned NULL cities into 'Unknown',
-- which is how I handle missing values without losing the rows.
SELECT city,
       COUNT(*) AS customers,
       ROUND(SUM(total_spend), 0) AS city_revenue,
       ROUND(AVG(total_spend), 0) AS avg_spend_per_customer
FROM customer_spend
GROUP BY city
ORDER BY city_revenue DESC;


-- ============================================================
-- f. Optimizing with an index
-- ============================================================

-- Q12: A lookup every ecommerce app runs constantly: one customer's
-- order history. Two indexes matter here: one on the column I filter
-- (orders.customer_id) and one on the column I join (order_items.order_id).
-- I learned the hard way that adding only the first one made this query
-- SLOWER, because the planner switched join order and then had to scan
-- order_items in full for every matching order. Index the join column
-- too and EXPLAIN QUERY PLAN flips from SCAN to SEARCH on both tables.
CREATE INDEX IF NOT EXISTS idx_orders_customer ON orders(customer_id);
CREATE INDEX IF NOT EXISTS idx_items_order ON order_items(order_id);

SELECT o.order_id, o.order_date, o.status,
       ROUND(SUM(oi.quantity * oi.price_each), 0) AS order_total
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
WHERE o.customer_id = 42
GROUP BY o.order_id
ORDER BY o.order_date;
