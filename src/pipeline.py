import re, duckdb
from llm_client import LLMClient
from semantic_layer import SEMANTIC_LAYER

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

def ask(question: str, use_semantic=True):
    con = duckdb.connect(DB, read_only=True)
    llm = LLMClient()
    sql = generate_sql(question, get_schema(con), llm, use_semantic)
    print("SQL:", sql, "\n")
    df = con.execute(sql).df()
    con.close()
    return df

if __name__ == "__main__":
    import sys
    print(ask(" ".join(sys.argv[1:])))