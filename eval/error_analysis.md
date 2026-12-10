
# Error Analysis

## Baseline failures (raw schema)

| Q | Set | Category | What went wrong |
|---|---|---|---|
| Dev Q4 | dev | Wrong metric | COUNT(*) instead of COUNT(DISTINCT customer_unique_id) |
| Dev Q7 | dev | Wrong metric | Used price + freight instead of payment_value |
| Dev Q9 | dev | Wrong metric | Included freight in seller revenue |
| Test Q1, Q2 | test | Wrong metric | Incorrect customer-counting metric |
| Test Q4 | test | Wrong metric | Incorrect order-value calculation |
| Dev Q8, Test Q9 | both | Month representation | Different month expressions and output types |

All baseline failures except the monthly grouping questions were fixed by the semantic layer.

## Remaining failures (with semantic layer)

## Remaining failures

### After the initial semantic layer

| Q | Set | Category | Detail |
|---|---|---|---|
| Dev Q8 | dev | Output format mismatch | Gold uses STRFTIME('%Y-%m'); LLM uses DATE_TRUNC('month'). |
| Test Q9 | test | Output format mismatch | Gold uses DATE_TRUNC('month'); LLM uses EXTRACT(MONTH). |

### After adding the month formatting rule

| Q | Set | Result | Detail |
|---|---|---|---|
| Dev Q8 | dev | Still wrong | Generated month representation still differs from STRFTIME('%Y-%m') in gold SQL. |
| Test Q9 | test | Fixed | Generated monthly grouping now matches the gold result. |

## Fix tried

Added a TIME rule instructing the model to use DATE_TRUNC('month', order_purchase_timestamp) AS month and order by month.

Result:
- Dev: 9/10 (unchanged)
- Held-out test: 10/10 (improved from 9/10)

The test improvement is encouraging, but the rule was added after examining the test failure. Fresh questions are needed to verify generalization.

## Also checked: correct answers with possibly wrong logic

Reviewed all 9 correct queries in the held-out semantic evaluation.

- No obvious Q10-style false positives found.
- Customer counts use COUNT(DISTINCT customer_unique_id).
- Order value uses per-order SUM(payment_value), followed by AVG.
- Revenue queries use payment_value for payment revenue and order_items.price for seller/category revenue.
- Date filters and status filters appear consistent with the questions.

Potential nuance:
- Test Q5 does not explicitly filter out delivered orders with missing actual or estimated delivery dates. Verify whether this affects the intended denominator before classifying it as an issue.


## Fix tried

To be filled after testing the month-formatting rule.


### Dev Q8 — Remaining v2 failure

- Gold uses STRFTIME(order_purchase_timestamp, '%Y-%m').
- Generated SQL uses DATE_TRUNC('month', order_purchase_timestamp).
- Both use the correct 2017 date range.
- Gold uses COUNT(*), while generated SQL uses COUNT(DISTINCT order_id).
- The month expressions produce different output types, causing result-set comparison to fail.
- The counting expressions may be equivalent if order_id is unique in the orders table; this has not yet been verified.

Classification: Output-format mismatch, with a potential counting-expression difference to verify.
