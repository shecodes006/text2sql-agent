
# Error Analysis

## Baseline failures (raw schema)

| Q | Set | Category | What went wrong |
|---|---|---|---|
| Dev Q4 | dev | Wrong metric | COUNT(*) instead of COUNT(DISTINCT customer_unique_id) |
| Dev Q7 | dev | Wrong metric | Used price + freight instead of payment_value |
| Dev Q9 | dev | Wrong metric | Included freight in seller revenue |
| Test Q1, Q2 | test | Wrong metric | Provisional: verify customer-counting errors against baseline SQL |
| Test Q4 | test | Wrong metric | Provisional: verify order-value error against baseline SQL |
| Dev Q8, Test Q9 | both | Month representation | Different month expressions and output types |

## Remaining failures after the initial semantic layer

| Q | Set | Category | Detail |
|---|---|---|---|
| Dev Q8 | dev | Output format mismatch | Gold uses STRFTIME('%Y-%m'); LLM uses DATE_TRUNC('month'). |
| Test Q9 | test | Output format mismatch | Gold uses DATE_TRUNC('month'); LLM uses EXTRACT(MONTH). |

## Correct answers reviewed

Reviewed all 9 correct queries in the held-out semantic evaluation.

- Customer counts use COUNT(DISTINCT customer_unique_id).
- Order value uses per-order SUM(payment_value), followed by AVG.
- Payment revenue uses payment_value.
- Seller and category revenue use order_items.price.
- The date and order-status filters appear consistent with the questions.
- No obvious Q10-style false positives were identified.
- Test Q5's treatment of missing delivery dates was noted as a possible denominator issue, not a confirmed error.

## Follow-up fix: Month convention

Added a TIME rule instructing the model to use:

DATE_TRUNC('month', order_purchase_timestamp) AS month

and order by month.

The follow-up run produced:
- Dev: 9/10 against the original gold SQL.
- Test: 10/10.

The remaining Dev Q8 mismatch was caused by disagreement between its gold SQL (STRFTIME) and the semantic-layer convention (DATE_TRUNC).

## Gold SQL alignmen

Dev Q8's gold SQL was updated to use DATE_TRUNC('month', order_purchase_timestamp), matching the convention adopted in the semantic layer.

This is an intentional change to the evaluation reference, not an independent model improvement. The result after this update must be reported separately.

After updating the Dev Q8 gold SQL to DATE_TRUNC:
- Dev semantic v3: 10/10.
- No execution mismatches remained.
- The change aligned the gold SQL with the documented
  semantic-layer convention.


# Benchmark Evaluation — Retry Analysis

## 1. Benchmark results

| Difficulty | Without retries | With retries |
|---|---:|---:|
| Easy | 10/10 | 10/10 |
| Medium | 10/12 | 10/12 |
| Hard | 3/8 | 5/8 |
| Total | 23/30 (77%) | 25/30 (83%) |

Retries improved overall execution accuracy by 6 percentage points.

The improvement came from the hard questions. Easy and medium performance remained unchanged.

## 2. Remaining failures after retries

| Q | Difficulty | Status | Provisional category | Details |
|---|---|---|---|---|
| Q13 | Medium | Wrong | Metric/date calculation | Inspect generated SQL and compare delivery-time calculation with gold. |
| Q16 | Medium | Wrong | Wrong join or aggregation | Inspect category translation join and item-count aggregation. |
| Q23 | Hard | Wrong | Wrong join / duplicate rows | Inspect review-to-order-items join and review counting. |
| Q25 | Hard | Wrong | Wrong metric | Inspect top-10 seller revenue numerator and total item revenue denominator. |
| Q30 | Hard | Wrong | Metric or aggregation | Inspect delivery-time calculation and category-level item filtering. |

Final failure categories will be confirmed by comparing generated SQL with gold SQL.

## 3. Retry analysis

| Q | No-retry result | Retry result | Attempts | Outcome |
|---|---|---|---:|---|
| Q24 | Error | Correct | 2 | Retry fixed the question. |
| Q29 | Wrong | Correct | 1 | Result changed between runs; no recorded retry. |

Only Q24 required an additional attempt.

Q29 improved in the retry-enabled evaluation, but its attempts value was 1, so this improvement cannot be attributed to the retry mechanism.

## 4. Observations

- Easy questions achieved 10/10 in both runs.
- Medium questions achieved 10/12 in both runs.
- Hard questions improved from 3/8 to 5/8.
- The retry mechanism recovered Q24 from an execution error.
- Q29 changed from wrong to correct between runs without a recorded retry.
- Five questions remained incorrect or errored after the retry-enabled evaluation.

## 5. Next investigation

Inspect the generated SQL and error messages for Q13, Q16, Q23, Q25 and Q30.

Classify each failure as:
- Wrong metric
- Wrong join / duplicate rows
- Wrong filter
- DuckDB syntax
- Reasonable alternative
- Gold SQL was wrong

Do not modify the semantic layer until the failures have been analyzed.

## 30-question benchmark: remaining failures (retry on, 25/30)

| Q | Category | Detail |
|---|---|---|
| Test Q7 | Output shape | Gold returns category + revenue; model returned category only. Same ranking. Passes or fails depending on whether the model adds the revenue column. |
| Bench Q16 | Output shape | Gold includes items_sold; model returned category only. |
| Bench Q13 | Definition / precision | Gold uses fractional days; model used DATE_DIFF('DAY'), which counts day boundaries. |
| Bench Q30 | Definition + output shape | Same day-count difference as Q13, plus extra gold column. |
| Bench Q25 | Format | Gold returns a percentage; model returned a fraction. |
| Bench Q23 | **Logic error** | Join duplication: reviews counted once per order item. Gold de-duplicates reviews. |

All five benchmark failures executed without error, so the retry loop (which only reacts to errors and blocks) could not fix them.

Of the 5 benchmark failures, 1 is a genuine logic error; 4 are output-shape, definition, or format differences between a defensible answer and the gold reference. Strict execution accuracy (83%) is reported unchanged.

## Candidate fixes (not applied; would be tested on fresh questions)
- Output-shape rule: include the ranking metric alongside the label when the question asks for top or most.
- Delivery days = fractional days (seconds / 86400.0).
- Percent/share convention: express as 0-100, rounded to 2 decimals (consistent with late-delivery %).
- Review analysis: de-duplicate reviews before aggregating by category.

## Gold correction (Q23)

review_id is not unique in order_reviews (99,224 rows, 98,410 distinct review_ids). The original Q23 gold de-duplicated on (review_id, score, category), which could merge distinct orders sharing a review_id. Corrected to also include order_id. This was found by an independent data check, not by inspecting model output. Re-checked the model's answer against the corrected gold: [still differs / now matches].

## Failure review (benchmark, retry on)

- Q23: genuine logic error (reviews counted once per order item).
- Q16, Q30: same answer as gold with fewer columns (gold has an extra items_sold column).
- Q13, Q30: day counts via DATE_DIFF('DAY') vs fractional days, a roughly 0.5% difference.
- Q25: fraction vs percentage.
Strict execution accuracy is reported unchanged.
Re-checked the model's answer against the corrected gold: still differs. The top 4 categories match, but averages are skewed by 0.01-0.07 and the 5th category differs (model: fashion_shoes; gold: food) because reviews are counted once per order item. Genuine logic error confirmed.