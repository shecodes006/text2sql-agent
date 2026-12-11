import os, re, json, datetime, pathlib
from llm_client import LLMClient
from semantic_layer import SEMANTIC_LAYER
from validator import validate_sql, Blocked
from executor import open_db, safe_execute, QueryTimeout

DB = "olist.duckdb"
DB = os.environ.get("OLIST_DB", "olist.duckdb")
MAX_RETRIES = 2

SYSTEM = """You are a SQL expert for a DuckDB database.
Return ONLY one SELECT query, no explanation, no markdown.
Return only the columns the question asks for.
Schema:
{schema}
{semantic}"""

RETRY_TEMPLATE = """{question}

Your previous SQL was:
{sql}

It failed with this error:
{error}

Return a corrected single SELECT query only."""


def get_schema(con) -> str:
    rows = con.execute("""
        SELECT table_name, column_name, data_type
        FROM information_schema.columns
        WHERE table_schema = 'main'
        ORDER BY table_name, ordinal_position
    """).fetchall()
    tables = {}
    for t, c, d in rows:
        tables.setdefault(t, []).append(f"{c} {d}")
    return "\n".join(f"{t}({', '.join(cols)})" for t, cols in tables.items())


def clean_sql(text: str) -> str:
    text = re.sub(r"```(?:sql)?", "", text).strip()
    return text.rstrip(";").strip()


def generate_sql(question, schema, llm, use_semantic=False, prev_sql=None, error=None):
    semantic = SEMANTIC_LAYER if use_semantic else ""
    prompt = SYSTEM.format(schema=schema, semantic=semantic)
    user = question if error is None else RETRY_TEMPLATE.format(
        question=question, sql=prev_sql, error=error)
    return clean_sql(llm.generate(prompt, user))


def log_event(question, sql, status, reason="", attempt=1):
    pathlib.Path("logs").mkdir(exist_ok=True)
    with open("logs/queries.jsonl", "a") as f:
        f.write(json.dumps({
            "time": datetime.datetime.now().isoformat(timespec="seconds"),
            "question": question, "sql": sql, "attempt": attempt,
            "status": status, "reason": reason,
        }) + "\n")


def _fixable(reason: str) -> bool:
    """Is this failure worth sending back to the model? Refusals and timeouts are not."""
    return "did not return valid SQL" not in reason and "ran longer than" not in reason


def run_query(question, use_semantic=True, con=None, llm=None, max_retries=0):
    """Returns dict: status ('ok'|'blocked'|'error'), sql, df, reason, attempts."""
    own_con = con is None
    con = con or open_db(DB)
    llm = llm or LLMClient()
    schema = get_schema(con)
    sql, error, result = None, None, None
    try:
        for attempt in range(1, max_retries + 2):
            raw = generate_sql(question, schema, llm, use_semantic, prev_sql=sql, error=error)
            try:
                safe_sql = validate_sql(raw)
                df = safe_execute(con, safe_sql)
                log_event(question, safe_sql, "ok", attempt=attempt)
                return dict(status="ok", sql=safe_sql, df=df, reason="", attempts=attempt)
            except Blocked as e:
                status, reason, sql = "blocked", str(e), raw
            except QueryTimeout as e:
                status, reason, sql = "blocked", str(e), safe_sql
            except Exception as e:
                status, reason, sql = "error", str(e)[:200], safe_sql
            log_event(question, sql, status, reason, attempt)
            result = dict(status=status, sql=sql, df=None, reason=reason, attempts=attempt)
            if not _fixable(reason):
                break
            error = reason
        return result
    finally:
        if own_con:
            con.close()


def ask(question: str, use_semantic=True):
    r = run_query(question, use_semantic, max_retries=MAX_RETRIES)
    if r["status"] == "ok":
        print("SQL:", r["sql"], f"(attempts: {r['attempts']})\n")
        return r["df"]
    print(r["reason"])
    return None


if __name__ == "__main__":
    import sys
    df = ask(" ".join(sys.argv[1:]))
    if df is not None:
        print(df)