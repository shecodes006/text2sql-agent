import sys, time, math, numbers, pathlib, re
import pandas as pd
from llm_client import LLMClient
from pipeline import run_query, DB
from executor import open_db


def norm_val(v):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return None
    if isinstance(v, numbers.Number):
        return round(float(v), 2)
    return str(v)


def normalize(df):
    rows = [tuple(norm_val(v) for v in row) for row in df.itertuples(index=False)]
    return sorted(rows, key=str)


def load_gold(path):
    """Blocks look like:  -- Q12 [medium]: question text   then SQL ending in ;"""
    items = []
    for block in pathlib.Path(path).read_text().split(";"):
        lines = [l for l in block.strip().splitlines() if l.strip()]
        comment = next((l for l in lines if l.startswith("--")), None)
        sql = "\n".join(l for l in lines if not l.startswith("--")).strip()
        if not comment or not sql:
            continue
        head, _, question = comment.lstrip("- ").partition(":")
        m = re.search(r"\[(easy|medium|hard)\]", head, re.I)
        difficulty = m.group(1).lower() if m else "untagged"
        items.append((question.strip(), sql, difficulty))
    return items


def main(gold_file, tag, use_semantic, retries, llm=None):
    con = open_db(DB)
    llm = llm or LLMClient()
    results = []
    for i, (question, gold_sql, diff) in enumerate(load_gold(gold_file), 1):
        start = time.time()
        r = run_query(question, use_semantic, con=con, llm=llm, max_retries=retries)
        if r["status"] == "ok":
            try:
                status = "correct" if normalize(r["df"]) == normalize(con.execute(gold_sql).df()) else "wrong"
            except Exception as e:
                status, r["reason"] = "gold_error", str(e)[:200]
        else:
            status = "error"
        latency = round(time.time() - start, 2)
        print(f"Q{i} [{status}] ({diff}, {r['attempts']} attempt(s)) {latency}s  {question}")
        results.append(dict(q=i, question=question, difficulty=diff, status=status,
                            attempts=r["attempts"], latency=latency,
                            generated_sql=r["sql"], error=r["reason"]))
        time.sleep(2)
    con.close()

    df = pd.DataFrame(results)
    pathlib.Path("eval").mkdir(exist_ok=True)
    df.to_csv(f"eval/results_{tag}.csv", index=False)
    ok = df.status == "correct"
    print(f"\nAccuracy: {ok.mean()*100:.0f}%  ({ok.sum()}/{len(df)})")
    for d, g in df.groupby("difficulty"):
        print(f"  {d}: {(g.status == 'correct').sum()}/{len(g)}")
    print(f"Avg latency: {df.latency.mean():.1f}s | Avg attempts: {df.attempts.mean():.2f}")
    if (df.status == "gold_error").any():
        print("WARNING: some gold queries failed to run. Fix those first.")


if __name__ == "__main__":
    args = sys.argv[1:]
    retries = 0
    if "--retries" in args:
        retries = int(args[args.index("--retries") + 1])
    positional = [a for i, a in enumerate(args)
                  if not a.startswith("--") and (i == 0 or args[i - 1] != "--retries")]
    main(positional[0], positional[1], "--semantic" in args, retries)