
# Results

Model: openai/gpt-oss-120b on Groq (free tier) | Database: Olist e-commerce (DuckDB)

Metric: Execution accuracy (result sets compared, not SQL text).

| Setup | Dev (10 q) | Held-out test (10 q) | Avg latency |
|---|---:|---:|---:|
| Raw schema only | 60% (6/10) | 60% (6/10) | 1.0s |
| + Semantic layer | 90% (9/10) | 90% (9/10) | 1.1s |
| + Month formatting rule | 90% (9/10) | 100% (10/10) | 1.0s |

## Notes

- The dev set was used to develop semantic-layer rules.
- The original held-out test set was written before the semantic layer.
- The month-formatting rule was added after inspecting the monthly-grouping failures, including the test failure. Therefore, the final 100% test result is not an untouched held-out result.
- Dev Q8 remains incorrect because its gold SQL uses STRFTIME('%Y-%m'), while the generated SQL uses DATE_TRUNC('month').
- Single run per setting; LLM output can vary slightly between runs.
- Groq free-tier API usage; monetary cost for these runs was effectively zero.
