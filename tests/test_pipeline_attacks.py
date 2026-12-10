import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
import duckdb, pytest
from pipeline import run_query
from executor import open_db


class FakeLLM:
    """Pretends the model was tricked into writing dangerous SQL."""
    def __init__(self, sql):
        self.sql = sql

    def generate(self, system, user):
        return self.sql


@pytest.fixture
def con(tmp_path):
    path = str(tmp_path / "test.duckdb")
    c = duckdb.connect(path)
    c.execute("CREATE TABLE orders AS SELECT range AS order_id FROM range(5)")
    c.execute("CREATE TABLE customers AS SELECT 'c'||range AS customer_id, 'u'||range AS customer_unique_id FROM range(5)")
    c.close()
    c = open_db(path)
    yield c
    c.close()


@pytest.mark.parametrize("sql", [
    "DELETE FROM orders",
    "DROP TABLE orders",
    "SELECT 1; DROP TABLE orders",
    "SELECT * FROM customers",
    "SELECT customer_id FROM customers",
    "SELECT * FROM read_csv('/etc/passwd')",
    "ATTACH 'secrets.db'",
])
def test_tricked_model_is_still_blocked(con, sql):
    r = run_query("any question", con=con, llm=FakeLLM(sql))
    assert r["status"] == "blocked"
    assert r["df"] is None
    assert con.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 5


def test_normal_query_still_works(con):
    r = run_query("how many orders", con=con, llm=FakeLLM("SELECT COUNT(*) AS n FROM orders"))
    assert r["status"] == "ok"
    assert int(r["df"]["n"][0]) == 5