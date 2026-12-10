import duckdb
con = duckdb.connect("olist.duckdb", read_only=True)

# Is order_id unique? (are COUNT(*) and COUNT(DISTINCT order_id) equivalent?)
print(con.execute("SELECT COUNT(*), COUNT(DISTINCT order_id) FROM orders").fetchall())

# Delivered orders with missing dates (affects the late-delivery denominator)
print(con.execute("""
    SELECT COUNT(*) FROM orders
    WHERE order_status = 'delivered'
      AND (order_delivered_customer_date IS NULL
           OR order_estimated_delivery_date IS NULL)
""").fetchall())