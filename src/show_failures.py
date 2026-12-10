import sys, pandas as pd
from run_eval import load_gold

gold_file, results_file = sys.argv[1], sys.argv[2]
gold = {i: (q, s) for i, (q, s, _diff) in enumerate(load_gold(gold_file), 1)}
df = pd.read_csv(results_file)

for _, r in df[df.status != "correct"].iterrows():
    q, gold_sql = gold[r.q]
    print("=" * 70)
    print(f"Q{r.q} [{r.status}] {q}\n")
    print("GOLD SQL:\n", gold_sql, "\n")
    print("LLM SQL:\n", r.generated_sql)
    if isinstance(r.error, str):
        print("\nERROR:", r.error)