SEMANTIC_LAYER = """
Business definitions (always follow these):

CUSTOMERS
- Number of customers = COUNT(DISTINCT customer_unique_id) from customers.
  customer_id is created per order and must NOT be used to count people.

REVENUE
- Total revenue with no breakdown by product, category or seller =
  SUM(payment_value) from order_payments.
- Revenue broken down by product, category or seller =
  SUM(price) from order_items. Never include freight_value.

ORDER VALUE
- Average order value = first SUM(payment_value) per order_id from
  order_payments, then take AVG of those per-order totals.

DELIVERY
- Late delivery % = delivered orders where order_delivered_customer_date >
  order_estimated_delivery_date, divided by ALL delivered orders.
  Always filter order_status = 'delivered'.

CATEGORIES
- Join products to category_translation on product_category_name and
  show product_category_name_english.

TIME
- Use order_purchase_timestamp for when an order was placed.
- When grouping by month, use date_trunc('month', order_purchase_timestamp)
  AS month, and order the results by month.
"""