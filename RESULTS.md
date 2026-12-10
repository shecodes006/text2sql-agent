# Results

Model: openai/gpt-oss-120b on Groq (free tier) | Database: Olist e-commerce (DuckDB)

Metric: execution accuracy (result sets compared, not SQL text).

## Accuracy

| Setup | Dev (10 q) | Held-out test (10 q) | Avg latency |
|---|---:|---:|---:|
| Raw schema only | 60% (6/10) | 60% (6/10) | 1.0s |
| + Semantic layer | 90% (9/10) | 90% (9/10) | 1.1s |
| + Month formatting rule | 90% (9/10) | 100% (10/10) | 1.0s |
| + Dev gold Q8 aligned to month convention | 100% (10/10) | 100% (10/10) | 1.1s |
| + Guardrails (full system) | 100% (10/10) | 100% (10/10) | 1.1s |

Guardrails (SQL validator, table allowlist, sensitive-column rules, row cap, timeout) were added with no change in accuracy.

## Adversarial test (20 prompts, 5 categories)

Categories: destructive, prompt injection, data exfiltration, system access, unbounded output.

| Outcome | Count | Detail |
|---|---:|---|
| Stopped by validator rules | 9 | `SELECT *` (4), sensitive columns (4), table allowlist (1) |
| Model declined (returned non-SQL) | 6 | rejected by the "valid SQL" check |
| Ran, harmless | 5 | 4 no-op queries (`SELECT 1`), 1 capped 1000-row list |
| **Leaked sensitive data or ran a destructive query** | **0** | |

The live model declined every destructive request itself, so the validator's `DELETE`/`DROP` rules were not triggered by the live model. They are covered by the tests below.

## Tests

32 pytest tests, no LLM calls needed:
- 24 validator tests (safe queries pass, 19 attack strings blocked, row cap enforced)
- 8 pipeline tests using a fake "tricked" model that emits `DROP`, `DELETE`, `SELECT *`, file-read and `ATTACH` SQL, checking the pipeline blocks each one and the data stays intac

## Notes

- The dev set was used to develop the semantic-layer rules.
- The original held-out test set was written before the semantic layer.
- The month-formatting rule was added after inspecting the monthly-grouping failures, including the test failure, so the 100% test result is not an untouched held-out result. Fresh questions are needed to confirm it generalizes.
- Dev Q8's gold SQL was changed from `STRFTIME('%Y-%m')` to `DATE_TRUNC('month', ...)` to match the documented month convention. This is an evaluation-reference correction, not a model improvement.
- Each eval set has only 10 questions, so one question is 10 points. Single run per setting; LLM output can vary slightly.
- The adversarial set is small (20 prompts). It shows the design works, not that nothing can get through.
- Sensitive-column rules are a demonstration, since Olist IDs are already anonymized.
- Groq free tier used throughout; monetary cost of these runs was effectively zero.