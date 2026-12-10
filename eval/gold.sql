
-- Q1: How many orders are in the database?
SELECT COUNT(*) AS total_orders
FROM orders;


-- Q2: What is the total revenue (sum of payments)?
SELECT ROUND(SUM(payment_value), 2) AS total_revenue
FROM order_payments;


-- Q3: How many orders were delivered vs canceled?
SELECT
    order_status,
    COUNT(*) AS n
FROM orders
WHERE order_status IN ('delivered', 'canceled')
GROUP BY order_status;


-- Q4: Which 5 states have the most customers?
-- Count unique people rather than customer records.
SELECT
    customer_state,
    COUNT(DISTINCT customer_unique_id) AS total_customers
FROM customers
GROUP BY customer_state
ORDER BY total_customers DESC
LIMIT 5;


-- Q5: Top 5 product categories by revenue (English names).
SELECT
    COALESCE(ct.product_category_name_english,
             p.product_category_name) AS category,
    ROUND(SUM(oi.price), 2) AS revenue
FROM order_items oi
JOIN products p
    ON oi.product_id = p.product_id
LEFT JOIN category_translation ct
    ON p.product_category_name = ct.product_category_name
GROUP BY category
ORDER BY revenue DESC
LIMIT 5;


-- Q6: What is the average review score?
SELECT
    ROUND(AVG(review_score), 2) AS average_review_score
FROM order_reviews;


-- Q7: What is the average order value?
-- First calculate total payment per order, then average those totals.
WITH order_totals AS (
    SELECT
        order_id,
        SUM(payment_value) AS order_value
    FROM order_payments
    GROUP BY order_id
)
SELECT
    ROUND(AVG(order_value), 2) AS average_order_value
FROM order_totals;


-- Q8: How many orders per month in 2017?
SELECT
    DATE_TRUNC('month', order_purchase_timestamp) AS month,
    COUNT(*) AS total_orders
FROM orders
WHERE order_purchase_timestamp >= TIMESTAMP '2017-01-01'
  AND order_purchase_timestamp < TIMESTAMP '2018-01-01'
GROUP BY month
ORDER BY month;


-- Q9: Which 10 sellers have the highest revenue?
SELECT
    seller_id,
    ROUND(SUM(price), 2) AS seller_revenue
FROM order_items
GROUP BY seller_id
ORDER BY seller_revenue DESC
LIMIT 10;


-- Q10: What percentage of orders were delivered late?
SELECT
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE order_delivered_customer_date >
                  order_estimated_delivery_date
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS late_delivery_percentage
FROM orders
WHERE order_status = 'delivered'
  AND order_delivered_customer_date IS NOT NULL
  AND order_estimated_delivery_date IS NOT NULL;
