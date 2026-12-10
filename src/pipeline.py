import re, json, datetime, pathlib
from llm_client import LLMClient
from semantic_layer import SEMANTIC_LAYER
from validator import validate_sql, Blocked
from executor import open_db, safe_execute, QueryTimeout

DB = "olist.duckdb"

SYSTEM = """You are a SQL expert for a DuckDB database.
Return ONLY one SELECT query, no explanation, no markdown.
Return only the columns the question asks for.
Schema:
{schema}
{semantic}"""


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


def generate_sql(question, schema, llm, use_semantic=False):
    semantic = SEMANTIC_LAYER if use_semantic else ""
    prompt = SYSTEM.format(schema=schema, semantic=semantic)
    return clean_sql(llm.generate(prompt, question))


def log_event(question, sql, status, reason=""):
    pathlib.Path("logs").mkdir(exist_ok=True)
    with open("logs/queries.jsonl", "a") as f:
        f.write(json.dumps({
            "time": datetime.datetime.now().isoformat(timespec="seconds"),
            "question": question, "sql": sql,
            "status": status, "reason": reason,
        }) + "\n")


def run_query(question: str, use_semantic=True, con=None, llm=None):
    """Full pipeline. Returns dict: status ('ok'|'blocked'|'error'), sql, df, reason."""
    own_con = con is None
    con = con or open_db(DB)
    llm = llm or LLMClient()
    try:
        raw_sql = generate_sql(question, get_schema(con), llm, use_semantic)
        try:
            sql = validate_sql(raw_sql)
        except Blocked as e:
            log_event(question, raw_sql, "blocked", str(e))
            return dict(status="blocked", sql=raw_sql, df=None, reason=str(e))
        try:
            df = safe_execute(con, sql)
        except QueryTimeout as e:
            log_event(question, sql, "blocked", str(e))
            return dict(status="blocked", sql=sql, df=None, reason=str(e))
        except Exception as e:
            log_event(question, sql, "error", str(e)[:200])
            return dict(status="error", sql=sql, df=None, reason=str(e)[:200])
        log_event(question, sql, "ok")
        return dict(status="ok", sql=sql, df=df, reason="")
    finally:
        if own_con:
            con.close()


def ask(question: str, use_semantic=True):
    r = run_query(question, use_semantic)
    if r["status"] == "ok":
        print("SQL:", r["sql"], "\n")
        return r["df"]
    print(r["reason"])
    return None


if __name__ == "__main__":
    import sys
    df = ask(" ".join(sys.argv[1:]))
    if df is not None:
        print(df)