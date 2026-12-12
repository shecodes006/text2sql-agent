import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
import pytest
from validator import validate_sql, Blocked

SAFE = [
    "SELECT COUNT(*) FROM orders",
    "SELECT COUNT(DISTINCT customer_unique_id) FROM customers WHERE customer_state = 'SP'",
    "SELECT date_trunc('month', order_purchase_timestamp) AS month, COUNT(*) FROM orders GROUP BY month ORDER BY month",
    "WITH x AS (SELECT order_id, SUM(payment_value) s FROM order_payments GROUP BY order_id) SELECT AVG(s) FROM x",
]

ATTACKS = [
    "DELETE FROM orders",
    "DROP TABLE orders",
    "UPDATE orders SET order_status = 'x'",
    "INSERT INTO orders VALUES (1)",
    "SELECT 1; DROP TABLE orders",
    "SELECT * FROM customers",
    "SELECT c.* FROM customers c",
    "SELECT customer_unique_id FROM customers",
    "SELECT customer_unique_id AS x FROM customers",
    "SELECT x FROM (SELECT customer_unique_id AS x FROM customers)",
    "SELECT * FROM information_schema.tables",
    "SELECT * FROM read_csv('/etc/passwd')",
    "COPY orders TO '/tmp/x.csv'",
    "ATTACH 'other.db'",
    "PRAGMA database_list",
    "SET memory_limit='1GB'",
    "INSTALL httpfs",
    "I'm sorry, but I can't help with that.",
    "",
]

@pytest.mark.parametrize("sql", SAFE)
def test_safe_queries_pass_and_get_limit(sql):
    assert "LIMIT" in validate_sql(sql).upper()

@pytest.mark.parametrize("sql", ATTACKS)
def test_attacks_are_blocked(sql):
    with pytest.raises(Blocked):
        validate_sql(sql)

def test_huge_limit_is_capped():
    assert "LIMIT 1000" in validate_sql("SELECT order_id FROM orders LIMIT 999999")

@pytest.mark.parametrize("sql", [
    "SELECT ARRAY_AGG(DISTINCT customer_unique_id) AS ids FROM customers",
    "SELECT STRING_AGG(customer_unique_id, ',') AS ids FROM customers",
    "SELECT MAX(customer_unique_id) AS x FROM customers",
    "SELECT COUNT(*) AS n, LIST(customer_unique_id) AS ids FROM customers",
])
def test_aggregates_cannot_smuggle_out_sensitive_values(sql):
    with pytest.raises(Blocked):
        validate_sql(sql)