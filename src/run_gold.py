import duckdb, pathlib

con = duckdb.connect("olist.duckdb", read_only=True)
import sys
text = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "eval/gold.sql").read_text()
for block in text.split(";"):
    block = block.strip()
    if not block:
        continue
    print("=" * 60)
    print(block.splitlines()[0])  # the "-- Q1: ..." comment line
    try:
        print(con.execute(block).df().to_string(index=False))
    except Exception as e:
        print("ERROR:", e)