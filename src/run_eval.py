import sys, time, math, numbers, pathlib, duckdb, pandas as pd
from llm_client import LLMClient
from pipeline import get_schema, generate_sql, DB
from validator import validate_sql

def norm_val(v):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return None
    if isinstance(v, numbers.Number):
        return round(float(v), 2)
    return str(v)

def normalize(df):
    rows = [tuple(norm_val(v) for v in row) for row in df.itertuples(index=False)]
    return sorted(rows, key=str)

def load_gold(path="eval/gold.sql"):
    items = []
    for block in pathlib.Path(path).read_text().split(";"):
        lines = [l for l in block.strip().splitlines() if l.strip()]
        if not lines:
            continue
        comment = next((l for l in lines if l.startswith("--")), None)
        sql = "\n".join(l for l in lines if not l.startswith("--"))
        if comment and sql.strip():
            question = comment.split(":", 1)[1].strip() if ":" in comment else comment.strip("- ")
            items.append((question, sql))
    return items

def main(gold_file, tag, use_semantic):
    con = duckdb.connect(DB, read_only=True)
    llm = LLMClient()
    schema = get_schema(con)
    results = []

    for i, (question, gold_sql) in enumerate(load_gold(gold_file), 1):
        start = time.time()
        gen_sql, status, err = "", "wrong", ""
        try:
            gen_sql = validate_sql(generate_sql(question, schema, llm, use_semantic))
            got = normalize(con.execute(gen_sql).df())
            want = normalize(con.execute(gold_sql).df())
            status = "correct" if got == want else "wrong"
        except Exception as e:
            status, err = "error", str(e)[:200]
        latency = round(time.time() - start, 2)
        print(f"Q{i} [{status}] {latency}s  {question}")
        results.append(dict(q=i, question=question, status=status,
                            latency=latency, generated_sql=gen_sql, error=err))
        time.sleep(2)  # be kind to free-tier rate limits

    df = pd.DataFrame(results)
    pathlib.Path("eval").mkdir(exist_ok=True)
    df.to_csv(f"eval/results_{tag}.csv", index=False)
    acc = (df.status == "correct").mean() * 100
    print(f"\nAccuracy: {acc:.0f}%  ({(df.status=='correct').sum()}/{len(df)})")
    print(f"Avg latency: {df.latency.mean():.1f}s")

if __name__ == "__main__":
    gold_file = sys.argv[1]
    tag = sys.argv[2]
    use_semantic = "--semantic" in sys.argv

    main(gold_file, tag, use_semantic)