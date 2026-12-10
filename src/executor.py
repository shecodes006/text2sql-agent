import threading
import duckdb

QUERY_TIMEOUT_S = 10


class QueryTimeout(Exception):
    """Raised when a query runs longer than the allowed time."""


def open_db(path: str):
    con = duckdb.connect(path, read_only=True)
    con.execute("SET enable_external_access=false")   # no reading files, no ATTACH
    con.execute("SET memory_limit='2GB'")
    con.execute("SET lock_configuration=true")        # settings can't be changed later
    return con


def safe_execute(con, sql: str, timeout: int = QUERY_TIMEOUT_S):
    """EXPLAIN first (catches bad columns/tables cheaply), then run with a timeout."""
    con.execute("EXPLAIN " + sql)
    timer = threading.Timer(timeout, con.interrupt)
    timer.start()
    try:
        return con.execute(sql).df()
    except duckdb.InterruptException:
        raise QueryTimeout(f"Blocked: query ran longer than {timeout}s and was stopped.")
    finally:
        timer.cancel()