
# Results

Model: openai/gpt-oss-120b on Groq (free tier)
Database: Olist e-commerce (DuckDB)

Metric: Execution accuracy (result sets compared, not SQL text).

| Setup | Dev (10 q) | Held-out test (10 q) | Avg latency |
|---|---:|---:|---:|
| Raw schema only | 60% (6/10) | 60% (6/10) | 1.0s |
| + Semantic layer | 90% (9/10) | 90% (9/10) | 1.1s |

## Follow-up: Month formatting rule

A DATE_TRUNC month-grouping instruction was added to the semantic layer after inspecting the monthly-grouping failures.

- Dev: 90% (9/10) before updating the gold SQL.
- Test: 100% (10/10) in the follow-up run.
- Dev Q8 still failed because its original gold query used STRFTIME instead of DATE_TRUNC.
- The test result is not an untouched held-out result because the rule was added after inspecting its failure.

The dev gold query was subsequently identified for alignment with the documented month convention. Any result after that change must be reported separately.

## Notes

- The dev set was used to develop the semantic-layer rules.
- The original test set was created before those rules.
- LLM output can vary slightly between runs, even at temperature 0.
- Groq free-tier API usage; monetary cost for these runs was effectively zero.

## Gold SQL alignment follow-up

After updating Dev Q8's gold SQL to use DATE_TRUNC,
matching the semantic-layer month convention, the dev
evaluation scored 100% (10/10).

This is a result after aligning the evaluation reference.
The original semantic-layer result was 90% (9/10).