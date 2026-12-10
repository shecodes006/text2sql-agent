
# Gold SQL Evaluation Notes

## Q2 - Revenue
Revenue is defined as the sum of payment_value.
This includes all recorded payment types.

## Q4 - Customer count
Use COUNT(DISTINCT customer_unique_id).
customer_id represents a customer record associated with an order,
whereas customer_unique_id identifies a unique person.

## Q5 - Category revenue
Revenue is calculated using SUM(order_items.price).
Freight is excluded.
Category names are translated into English.

## Q7 - Average order value
Payment rows are grouped by order_id first.
The average is calculated across orders with payment records.

## Q9 - Seller revenue
Seller revenue is calculated using SUM(order_items.price).
Freight is excluded.

## Q10 - Late deliveries
Only delivered orders with both actual and estimated delivery dates
are considered.
An order is late when actual delivery is after estimated delivery.

## General observations
- An order can have multiple payment records.
- An order can contain multiple items.
- Orders have different statuses.
- Missing delivery dates must be handled carefully.


# Gold SQL - Observed Results

| Question | Observed Result |
|---|---:|
| Q1 Total orders | 99,441 |
| Q2 Total payment revenue | 16,008,872.12 BRL |
| Q3 Delivered orders | 96,478 |
| Q3 Canceled orders | 625 |
| Q6 Average review score | 4.09 |
| Q7 Average order value | 160.99 BRL |
| Q10 Late delivery percentage | 8.11% |

## Q4 - Top customer states
SP: 40,302
RJ: 12,384
MG: 11,259
RS: 5,277
PR: 4,882

## Q5 - Top product categories
1. health_beauty: 1,258,681.34
2. watches_gifts: 1,205,005.68
3. bed_bath_table: 1,036,988.68
4. sports_leisure: 988,048.97
5. computers_accessories: 911,954.32

## Q8 - 2017 monthly orders
January: 800
February: 1,780
March: 2,682
April: 2,404
May: 3,700
June: 3,245
July: 4,026
August: 4,331
September: 4,285
October: 4,631
November: 7,544
December: 5,673

## Q9 - Top 10 sellers
See gold.sql execution output for seller IDs and revenue.


# LLM Evaluation - Day 1

## Summary
All 10 natural-language questions executed successfully.

### Correct matches
- Q1: Total orders
- Q2: Total payment revenue (verify exact decimal precision)
- Q3: Delivered vs canceled orders
- Q5: Top 5 product categories by revenue
- Q6: Average review score
- Q8: Monthly orders in 2017

### Semantic differences

#### Q4 - Customer count
Gold: COUNT(DISTINCT customer_unique_id)
LLM: COUNT(*)

Issue: LLM counts customer records rather than unique people.

#### Q7 - Average order value
Gold: Average of summed payment_value per order.
LLM: Average of summed price + freight_value per order.

Issue: Different revenue definition.

#### Q9 - Seller revenue
Gold: SUM(price)
LLM: SUM(price + freight_value)

Issue: LLM includes freight in seller revenue.

#### Q10 - Late delivery percentage
Gold: Only delivered orders with valid delivery dates.
LLM: All orders with valid delivery dates.

Issue: Missing order_status = 'delivered' filter.
Both returned 8.11%, but the definitions differ.

## Conclusion
The LLM successfully generated executable SQL for all 10 questions.

However, it does not consistently understand the intended business definitions.
A semantic layer and stronger SQL validation will be needed.
