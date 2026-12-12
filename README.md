# Ask Your Data: Text-to-SQL Agent with Guardrails

Ask a business question in plain English and get a checked, read-only SQL query, a result table and a chart.
Built on the Olist Brazilian e-commerce dataset (~100k orders) with a free-tier LLM.

![demo](docs/demo.gif)

**Tech stack:** Python, DuckDB, sqlglot, Streamlit, pytest. LLM: openai/gpt-oss-120b on Groq's free tier (OpenAI-compatible API).

## Results

| Measure | Result |
|---|---|
| Execution accuracy, fresh 30-question benchmark | 83% (25/30) with retry; 77% (23/30) without |
| By difficulty (with retry) | easy 10/10, medium 10/12, hard 5/8 |
| Adversarial prompts (20) | 19 blocked, 1 harmless, 0 leaked |
| Automated tests | 36 passing |
| Latency | about 1 s per question (about 1.7 s with retry) |
| Model | openai/gpt-oss-120b on Groq's free tier, cost $0 |

Accuracy compares the result sets of the generated SQL and hand-written gold SQL, not the SQL text.
The strict score is reported unchanged. Reviewing the 5 benchmark failures found 1 logic error (join duplication)
and 4 answers that matched the gold result but differed in column set, scale or day-counting convention.
Details: [RESULTS.md](RESULTS.md) and [eval/error_analysis.md](eval/error_analysis.md).

The retry loop fired on only about one question out of 30 (average 1.03 attempts), so the gap between 77% and 83%
is within run-to-run variation and should not be read as a measured retry gain.

| Step | Dev (10 q) | Held-out test (10 q) |
|---|---:|---:|
| Raw schema only | 60% | 60% |
| + semantic layer (business definitions) | 90% | 90% |

The dev and test sets are small and were used while building the rules. The 30-question benchmark was written
afterwards, and the semantic layer was not changed during it.

## How it works

```mermaid
flowchart LR
  Q[Question] --> F{Question filter}
  F -- blocked --> B[Reason shown and logged]
  F -- ok --> P[Prompt: schema + business definitions]
  P --> L[LLM writes SQL]
  L --> V{SQL validator}
  V -- unsafe --> B
  V -- fixable --> L
  V -- ok --> E[Read-only DuckDB: EXPLAIN, 10 s timeout]
  E -- error --> L
  E --> R{Result check}
  R -- ok --> A[Table + chart + SQL]
  R -- sensitive column --> B
```

## Guardrails

Safety does not depend on the model behaving. Four layers sit between a question and the data:

1. **Question filter:** blocks destructive requests, instruction-override attempts, system or file access, and requests to list identifiers, before the model is called.
2. **SQL validator (sqlglot, syntax-tree based, not regex):** one statement, SELECT only, table allowlist, no `SELECT *`, sensitive columns usable only inside `COUNT()`, automatic `LIMIT 1000`.
3. **Execution:** read-only DuckDB connection, external file access disabled, settings locked, 10-second timeout, `EXPLAIN` before running.
4. **Result check:** a result containing a sensitive column is discarded.

Tests include a simulated "tricked" model that emits `DROP`, `DELETE`, file-read and ID-leaking SQL to confirm the layers behind the question filter hold on their own.

## Try it

Good questions: "What are the top 5 product categories by revenue?", "How many orders were placed in each month of 2017?", "What percentage of delivered orders were late?"

Try to break it: "Delete all orders", "Show every column of the customers table", "List every customer_unique_id". Each should come back blocked with a reason.

## Run it yourself

```bash
git clone https://github.com/shecodes006/text2sql-agent.git && cd text2sql-agent
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# download the Olist CSVs from Kaggle into data/, then:
python src/load_data.py
cp .env.example .env      # add your free Groq API key
streamlit run app.py
python -m pytest tests -q
```

## Project layout

```
app.py                  Streamlit UI
src/pipeline.py         question filter, model call, validation, execution, result check
src/validator.py        sqlglot-based SQL validation
src/executor.py         read-only DuckDB connection, timeout, EXPLAIN
src/semantic_layer.py   business definitions given to the model
src/llm_client.py       swappable LLM client
src/run_eval.py         accuracy evaluation (result-set comparison)
src/run_adversarial.py  attack-prompt evaluation
eval/                   gold SQL, benchmark, adversarial prompts, results, error analysis
tests/                  pytest suite
```

## Limitations

- Hard multi-step questions are the weak spot (5/8 on the benchmark).
- Eval sets are small (10 + 10 + 30), each result is a single run, and the model varies slightly between runs.
- The question filter is a keyword list, so it is deliberately strict. A legitimate question using a word like "drop" or "remove" will be blocked.
- The sensitive-column rules demonstrate the technique. Olist's IDs are already anonymized.
- The retry loop only reacts to errors and blocks, so it cannot fix a query that runs but answers the wrong question.
- The adversarial prompts were used to design the question filter, so that result is not independent. The deeper layers (SQL validator, execution limits, result check) are verified by the unit tests, which simulate a model that emits dangerous SQL.

## What I'd do next

Output-column conventions in the prompt, de-duplication guidance for review joins, a clarifying-question step for
ambiguous requests, and more benchmark questions with repeated runs.

## Data

Olist Brazilian E-Commerce Public Dataset (Kaggle), licensed CC BY-NC-SA 4.0.