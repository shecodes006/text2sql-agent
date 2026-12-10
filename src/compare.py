import sys, pandas as pd
from run_eval import load_gold
from executor import open_db
from pipeline import DB

gold_file, results_file = sys.argv[1], sys.argv[2]
qs = [int(x) for x in sys.argv[3:]]
gold = {i: (q, s) for i, (q, s, _d) in enumerate(load_gold(gold_file), 1)}
res = pd.read_csv(results_file).set_index("q")
con = open_db(DB)
for q in qs:
    print("=" * 70)
    print(f"Q{q}: {gold[q][0]}")
    print("\nGOLD result:\n", con.execute(gold[q][1]).df().head(10).to_string(index=False))
    print("\nLLM result:\n", con.execute(res.loc[q, "generated_sql"]).df().head(10).to_string(index=False))
con.close()