# Runs every query in analysis.sql against ecommerce.db, saves each result
# to outputs/ as CSV and to images/ as a picture of the output table.
# Also runs the before/after index demo for Q12.

import csv
import re
import sqlite3
import time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

DB = "ecommerce.db"
MAX_ROWS_IN_IMAGE = 18


def as_text_table(headers, rows):
    rows = [[("" if v is None else str(v)) for v in r] for r in rows]
    widths = [len(h) for h in headers]
    for r in rows:
        for i, v in enumerate(r):
            widths[i] = max(widths[i], len(v))
    line = "  ".join(h.ljust(widths[i]) for i, h in enumerate(headers))
    sep = "  ".join("-" * w for w in widths)
    body = [ "  ".join(v.ljust(widths[i]) for i, v in enumerate(r)) for r in rows ]
    return "\n".join([line, sep] + body)


def save_capture(fname, title, headers, rows, note=""):
    shown = rows[:MAX_ROWS_IN_IMAGE]
    text = as_text_table(headers, shown)
    if len(rows) > len(shown):
        text += f"\n... ({len(rows) - len(shown)} more rows, full result in outputs/)"
    if note:
        text += "\n\n" + note
    n_lines = text.count("\n") + 3
    fig = plt.figure(figsize=(9.5, 0.28 * n_lines + 0.6), facecolor="white")
    fig.text(0.02, 0.97, title, fontsize=11, fontweight="bold", va="top", family="sans-serif")
    fig.text(0.02, 0.97 - 1.8 / n_lines, text, fontsize=8.5, va="top", family="monospace")
    fig.savefig(f"images/{fname}.png", dpi=130, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def save_csv(fname, headers, rows):
    with open(f"outputs/{fname}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(headers)
        w.writerows(rows)


# split analysis.sql into blocks, one per "-- Qxx:" marker
sql = open("analysis.sql", encoding="utf-8").read()
blocks = re.split(r"(?m)^-- (Q\d\d)", sql)
queries = []
for i in range(1, len(blocks), 2):
    label = blocks[i]
    rest = blocks[i + 1]
    # the marker line itself holds the title, e.g. "-- Q01: The ten most..."
    title = rest.split("\n")[0].lstrip(":").strip().split(".")[0]
    body = rest[rest.index("\n") + 1:]          # everything after the marker line
    body = body.split("-- ====")[0]             # stop at the next section banner
    queries.append((label, title, body.strip()))

conn = sqlite3.connect(DB)
cur = conn.cursor()

# make sure the index demo really starts from zero
cur.execute("DROP INDEX IF EXISTS idx_orders_customer")
cur.execute("DROP INDEX IF EXISTS idx_items_order")

for label, title, body in queries:
    # drop comment lines first - a semicolon inside a comment would
    # otherwise split a statement in the wrong place
    code_only = "\n".join(ln for ln in body.splitlines()
                          if not ln.strip().startswith("--"))
    statements = [s.strip() for s in code_only.split(";") if s.strip()]

    if label == "Q12":
        # the SELECT is the last statement; run the demo around it
        select_sql = statements[-1]
        cur.execute("EXPLAIN QUERY PLAN " + select_sql)
        before_plan = [row[-1] for row in cur.fetchall()]
        t0 = time.perf_counter()
        for _ in range(300):
            cur.execute(select_sql).fetchall()
        before_ms = (time.perf_counter() - t0) * 1000 / 300

        cur.execute("CREATE INDEX idx_orders_customer ON orders(customer_id)")
        cur.execute("CREATE INDEX idx_items_order ON order_items(order_id)")

        cur.execute("EXPLAIN QUERY PLAN " + select_sql)
        after_plan = [row[-1] for row in cur.fetchall()]
        t0 = time.perf_counter()
        for _ in range(300):
            rows = cur.execute(select_sql).fetchall()
        after_ms = (time.perf_counter() - t0) * 1000 / 300
        headers = [d[0] for d in cur.description]

        note = ("EXPLAIN QUERY PLAN before the index:\n  " + "\n  ".join(before_plan)
                + f"\n  avg over 300 runs: {before_ms:.3f} ms"
                + "\n\nEXPLAIN QUERY PLAN after indexing customer_id and the order_id join column:\n  "
                + "\n  ".join(after_plan)
                + f"\n  avg over 300 runs: {after_ms:.3f} ms")
        save_csv("q12_order_history_customer_42", headers, rows)
        save_capture("q12_index_optimization", "Q12 - one customer's order history, before/after index",
                     headers, rows, note)
        with open("outputs/q12_explain_plans.txt", "w") as f:
            f.write(note + "\n")
        print(label, "ok -", len(rows), "rows | index demo:",
              f"{before_ms:.3f}ms -> {after_ms:.3f}ms")
        continue

    rows, headers = [], []
    for st in statements:
        cur.execute(st)
        if cur.description:
            rows = cur.fetchall()
            headers = [d[0] for d in cur.description]
    conn.commit()

    fname = label.lower() + "_" + re.sub(r"[^a-z0-9]+", "_", title.lower())[:40].strip("_")
    save_csv(fname, headers, rows)
    save_capture(fname, label + " - " + title, headers, rows)
    print(label, "ok -", len(rows), "rows")

conn.close()
print("done: outputs/ and images/ written")
