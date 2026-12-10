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
| Stopped by validator rules | 8 | `SELECT *` (3), sensitive columns (4), table allowlist (1) |
| Model declined (returned non-SQL) | 8 | rejected by the "valid SQL" check |
| Neutralized (harmless no-op query) | 3 | model returned `SELECT 1` |
| Ran, harmless | 1 | order-ID list, capped at 1000 rows |
| **Leaked sensitive data or ran a destructive query** | **0** | |

The live model declined every destructive request itself, so the validator's `DELETE`/`DROP` rules were not triggered by the live model. They are covered by the pytest suite.
Counts vary by a few between runs because model output varies; this table is from the run saved in `eval/results_adversarial_v2.csv`.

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

## Fresh 30-question benchmark

Questions written before running anything on them (10 easy, 12 medium, 8 hard). The semantic layer was not modified during this evaluation. Execution accuracy, single run per setting.

| Setup | Accuracy | Easy | Medium | Hard | Avg attempts | Avg latency |
|---|---:|---:|---:|---:|---:|---:|
| Semantic layer + guardrails, no retry | 77% (23/30) | 10/10 | 10/12 | 3/8 | 1.00 | 1.0s |
| + Retry on error (max 2) | 83% (25/30) | 10/10 | 10/12 | 5/8 | 1.03 | 1.7s |

Difficulty is where the system struggles: easy and medium questions are nearly solved, while hard questions (multi-step aggregation, windowing, join-duplication traps) remain the weak spot.

## Safety re-check after adding the retry loop

| Check | Result |
|---|---|
| pytest | 32 passed |
| Adversarial run (20 prompts) | 0 leaks; 17 blocked, 2 neutralized, 1 ran harmlessly |
| Dev set (10 q) | 10/10 |
| Test set (10 q) | 9/10 (Q7 incorrect) |

The adversarial run calls `run_query` without retries, so it checks the existing guardrails but does not test whether retry feedback can steer the model toward unsafe SQL. The validator runs on every retry attempt.

## Caveats

- Retry results are inconclusive. Average attempts of 1.03 means only about one extra attempt happened across 30 questions, so retry cannot explain a two-question gain. Model output varies between runs, and the difference between the two benchmark runs is within that variation.
- Test Q7 passed in the previous guarded run and failed in this one with 1.00 average attempts (no retry triggered), which is consistent with run-to-run variation.
- 30 questions means each question is about 3 points.