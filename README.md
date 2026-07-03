# Ecommerce SQL Analysis

SQL practice on an ecommerce database, done in SQLite. The task was to cover the core
query toolkit - filtering, grouping, joins, subqueries, aggregates, views and indexes -
and I tried to make every query answer a question a shop owner would actually ask,
instead of writing queries for the sake of syntax.

## The database

Four tables: `customers`, `products`, `orders`, `order_items`. Schema is in
[schema.sql](schema.sql).

I generated the data myself with [generate_data.py](generate_data.py) (standard library
only, fixed random seed, so running it again produces the exact same database). I made
sure the data has the awkward edges real data has, because the interesting queries need
them:

- 40 customers who signed up but never ordered (found by the LEFT JOIN query)
- 4 products nobody has ever bought (the RIGHT JOIN case)
- about 8% of customers with a missing city (handled with COALESCE)
- cancelled and returned orders, so revenue queries have to filter on status

Numbers: 500 customers, 44 products, 5,000 orders, ~12,500 order items, Jan 2025 to Jun 2026.

## The queries

All twelve are in [analysis.sql](analysis.sql), numbered Q01-Q12, each with a comment
saying what it answers. Output for every query is in `outputs/` (CSV) and `images/`
(picture of the result table).

| Brief item | Queries |
| --- | --- |
| SELECT, WHERE, ORDER BY, GROUP BY | Q01, Q02 |
| Joins - INNER, LEFT, RIGHT | Q03, Q04, Q05 |
| Subqueries (nested and correlated) | Q06, Q07 |
| Aggregates, WHERE vs HAVING | Q08 (ARPU), Q09 |
| Views | Q10, Q11 |
| Index optimization | Q12 |

One note on Q05: my SQLite build (3.35) predates RIGHT JOIN support, which arrived in
3.39. A RIGHT JOIN is a LEFT JOIN with the tables swapped, so I wrote it that way and
left a comment explaining it.

## The index lesson (Q12)

This one taught me something I did not expect. The query fetches one customer's order
history - a filter on `orders.customer_id` joined to `order_items`. I added an index on
`customer_id` and the query got **slower**: the planner switched to reading orders through
my new index, but then had to scan the whole `order_items` table once per order, because
the join column had no index at all.

The fix is to index both the column you filter on and the column you join on:

```
before (no indexes):        SCAN order_items, then look up orders by rowid -> 0.53 ms
after (both indexes):       SEARCH orders by customer_id, SEARCH order_items by order_id -> 0.04 ms
```

The EXPLAIN QUERY PLAN output for both stages is in
[outputs/q12_explain_plans.txt](outputs/q12_explain_plans.txt) and the picture in
[images/q12_index_optimization.png](images/q12_index_optimization.png). Roughly 12x
faster, and the plan changes from SCAN to SEARCH on both tables.

## A few results

- Average revenue per user is about 70.5K and average order value about 8.3K
  (delivered orders only).
- Electronics and Home & Kitchen bring the most revenue by category.
- The city ranking works even for customers with no recorded city, because the view
  folds NULL into an 'Unknown' bucket instead of dropping the rows.

## How to run

```
python generate_data.py      # builds ecommerce.db (same data every time, seed is fixed)
pip install matplotlib       # only needed for the output pictures
python run_queries.py        # runs analysis.sql, writes outputs/ and images/
```

Or open `ecommerce.db` directly in DB Browser for SQLite and paste queries from
analysis.sql - that is how I checked my results while writing them.

## Files

```
schema.sql          table definitions
generate_data.py    builds the sample database (seeded, reproducible)
ecommerce.db        the database itself, ready to open
analysis.sql        the twelve queries - the main deliverable
run_queries.py      executes the queries, saves CSVs and result pictures
outputs/            query results as CSV + the explain plans
images/             result tables as images
```
