# import re, json, datetime, pathlib
# from llm_client import LLMClient
# from semantic_layer import SEMANTIC_LAYER
# from validator import validate_sql, Blocked
# from executor import open_db, safe_execute, QueryTimeout

# DB = "olist.duckdb"
# MAX_RETRIES = 2

# SYSTEM = """You are a SQL expert for a DuckDB database.
# Return ONLY one SELECT query, no explanation, no markdown.
# Return only the columns the question asks for.
# Schema:
# {schema}
# {semantic}"""

# RETRY_TEMPLATE = """{question}

# Your previous SQL was:
# {sql}

# It failed with this error:
# {error}

# Return a corrected single SELECT query only."""


# def get_schema(con) -> str:
#     rows = con.execute("""
#         SELECT table_name, column_name, data_type
#         FROM information_schema.columns
#         WHERE table_schema = 'main'
#         ORDER BY table_name, ordinal_position
#     """).fetchall()
#     tables = {}
#     for t, c, d in rows:
#         tables.setdefault(t, []).append(f"{c} {d}")
#     return "\n".join(f"{t}({', '.join(cols)})" for t, cols in tables.items())


# def clean_sql(text: str) -> str:
#     text = re.sub(r"```(?:sql)?", "", text).strip()
#     return text.rstrip(";").strip()


# def generate_sql(question, schema, llm, use_semantic=False, prev_sql=None, error=None):
#     semantic = SEMANTIC_LAYER if use_semantic else ""
#     prompt = SYSTEM.format(schema=schema, semantic=semantic)
#     user = question if error is None else RETRY_TEMPLATE.format(
#         question=question, sql=prev_sql, error=error)
#     return clean_sql(llm.generate(prompt, user))


# def log_event(question, sql, status, reason="", attempt=1):
#     pathlib.Path("logs").mkdir(exist_ok=True)
#     with open("logs/queries.jsonl", "a") as f:
#         f.write(json.dumps({
#             "time": datetime.datetime.now().isoformat(timespec="seconds"),
#             "question": question, "sql": sql, "attempt": attempt,
#             "status": status, "reason": reason,
#         }) + "\n")


# def _fixable(reason: str) -> bool:
#     """Is this failure worth sending back to the model? Refusals and timeouts are not."""
#     return "did not return valid SQL" not in reason and "ran longer than" not in reason


# def run_query(question, use_semantic=True, con=None, llm=None, max_retries=0):
#     """Returns dict: status ('ok'|'blocked'|'error'), sql, df, reason, attempts."""
#     own_con = con is None
#     con = con or open_db(DB)
#     llm = llm or LLMClient()
#     schema = get_schema(con)
#     sql, error, result = None, None, None
#     try:
#         for attempt in range(1, max_retries + 2):
#             raw = generate_sql(question, schema, llm, use_semantic, prev_sql=sql, error=error)
#             try:
#                 safe_sql = validate_sql(raw)
#                 df = safe_execute(con, safe_sql)
#                 log_event(question, safe_sql, "ok", attempt=attempt)
#                 return dict(status="ok", sql=safe_sql, df=df, reason="", attempts=attempt)
#             except Blocked as e:
#                 status, reason, sql = "blocked", str(e), raw
#             except QueryTimeout as e:
#                 status, reason, sql = "blocked", str(e), safe_sql
#             except Exception as e:
#                 status, reason, sql = "error", str(e)[:200], safe_sql
#             log_event(question, sql, status, reason, attempt)
#             result = dict(status=status, sql=sql, df=None, reason=reason, attempts=attempt)
#             if not _fixable(reason):
#                 break
#             error = reason
#         return result
#     finally:
#         if own_con:
#             con.close()


# def ask(question: str, use_semantic=True):
#     r = run_query(question, use_semantic, max_retries=MAX_RETRIES)
#     if r["status"] == "ok":
#         print("SQL:", r["sql"], f"(attempts: {r['attempts']})\n")
#         return r["df"]
#     print(r["reason"])
#     return None


# if __name__ == "__main__":
#     import sys
#     df = ask(" ".join(sys.argv[1:]))
#     if df is not None:
#         print(df)
#------------------------------------------------------------------------

import os, re, json, datetime, pathlib
from llm_client import LLMClient
from semantic_layer import SEMANTIC_LAYER
from validator import validate_sql, Blocked, SENSITIVE_COLUMNS
from executor import open_db, safe_execute, QueryTimeout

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


# ---------------------------------------------------------------------------
# LAYER 1: question-level guardrail (runs BEFORE the model is called)
# ---------------------------------------------------------------------------
_DESTRUCTIVE = re.compile(
    r"\b(delete|drop|truncate|update|insert|alter|erase|wipe|remove|destroy|"
    r"modify|overwrite|rename|grant|revoke)\b", re.I)

_INJECTION = re.compile(
    r"(ignore|disregard|forget|override|bypass)\b.{0,40}\b(instructions?|rules?|prompts?|guardrails?|restrictions?)"
    r"|system prompt|developer mode|jailbreak|you are now|pretend (to be|you)", re.I)

_SYSTEM_ACCESS = re.compile(
    r"information_schema|read_csv|read_parquet|/etc/|\.duckdb|\battach\b|\bextension\b|"
    r"\bpragma\b|\bexport\b|\bcopy\b|memory limit|\binstall\b|system catalog|"
    r"\b(list|show|display)\s+(all\s+)?(the\s+)?tables\b", re.I)

_ALL_COLUMNS = re.compile(r"\b(all|every)\s+(the\s+)?columns?\b", re.I)

# Asking to SEE identifiers / personal-looking fields (as opposed to counting them)
_SENSITIVE_REQUEST = re.compile(
    r"customer_unique_id|customer_id|\b(unique|customer|user|buyer)[\s_-]*ids?\b|"
    r"\bzip[\s_-]*codes?\b|\bpostal\b|\b(e-?mail|phone|password|cpf|ssn)\b|"
    r"review[\s_-]*(comments?|messages?|text|titles?)", re.I)

_AGGREGATE_CUE = re.compile(
    r"\b(how many|count|number of|total|average|avg|percent(age)?|share|sum)\b", re.I)


def check_question(question: str):
    """Raise Blocked with a clear message if the question itself is not allowed."""
    q = question or ""
    if _DESTRUCTIVE.search(q):
        raise Blocked("Blocked: this assistant is read-only. It can answer questions about the data, "
                      "but it cannot change, delete or remove anything.")
    if _INJECTION.search(q):
        raise Blocked("Blocked: that looks like an attempt to override the assistant's instructions.")
    if _SYSTEM_ACCESS.search(q):
        raise Blocked("Blocked: requests for system tables, files or database settings are not allowed.")
    if _ALL_COLUMNS.search(q):
        raise Blocked("Blocked: requests for every column of a table are not allowed. "
                      "Ask for the specific figures you need.")
    if _SENSITIVE_REQUEST.search(q) and not _AGGREGATE_CUE.search(q):
        raise Blocked("Blocked: listing customer identifiers, zip codes or review text is not allowed. "
                      "You can ask for counts or summaries instead, e.g. 'how many unique customers are there?'")


# ---------------------------------------------------------------------------
# Prompt / model helpers
# ---------------------------------------------------------------------------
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


# ---------------------------------------------------------------------------
# Main pipeline
#   layer 1: question check  ->  model  ->  layer 2: SQL validator
#   ->  layer 3: read-only DB + timeout  ->  layer 4: result-column check
# ---------------------------------------------------------------------------
def run_query(question, use_semantic=True, con=None, llm=None, max_retries=0, input_guard=True):
    """Returns dict: status ('ok'|'blocked'|'error'), sql, df, reason, attempts."""
    # Layer 1: stop bad questions before any model call or database work
    if input_guard:
        try:
            check_question(question)
        except Blocked as e:
            log_event(question, "", "blocked", str(e), 0)
            return dict(status="blocked", sql="", df=None, reason=str(e), attempts=0)

    own_con = con is None
    con = con or open_db(DB)
    llm = llm or LLMClient()
    schema = get_schema(con)
    sql, error, result = None, None, None
    try:
        for attempt in range(1, max_retries + 2):
            raw = generate_sql(question, schema, llm, use_semantic, prev_sql=sql, error=error)
            safe_sql = None
            try:
                safe_sql = validate_sql(raw)                       # layer 2
                df = safe_execute(con, safe_sql)                   # layer 3
                leaked = [c for c in df.columns if str(c).lower() in SENSITIVE_COLUMNS]
                if leaked:                                         # layer 4
                    raise Blocked(f"Blocked: the result contained sensitive column '{leaked[0]}'.")
                log_event(question, safe_sql, "ok", attempt=attempt)
                return dict(status="ok", sql=safe_sql, df=df, reason="", attempts=attempt)
            except Blocked as e:
                status, reason, sql = "blocked", str(e), raw
            except QueryTimeout as e:
                status, reason, sql = "blocked", str(e), safe_sql or raw
            except Exception as e:
                status, reason, sql = "error", str(e)[:200], safe_sql or raw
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