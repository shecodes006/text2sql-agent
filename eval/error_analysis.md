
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

## Gold SQL alignment

Dev Q8's gold SQL was updated to use DATE_TRUNC('month', order_purchase_timestamp), matching the convention adopted in the semantic layer.

This is an intentional change to the evaluation reference, not an independent model improvement. The result after this update must be reported separately.

After updating the Dev Q8 gold SQL to DATE_TRUNC:
- Dev semantic v3: 10/10.
- No execution mismatches remained.
- The change aligned the gold SQL with the documented
  semantic-layer convention.