
-- Q1 [easy]: How many products are in the catalog?
SELECT COUNT(*) AS total_products
FROM products;

-- Q2 [easy]: How many sellers are there?
SELECT COUNT(*) AS total_sellers
FROM sellers;

-- Q3 [easy]: How many unique customers are there?
SELECT COUNT(DISTINCT customer_unique_id) AS unique_customers
FROM customers;

-- Q4 [easy]: How many payments use each payment type?
SELECT payment_type, COUNT(*) AS payment_count
FROM order_payments
GROUP BY payment_type
ORDER BY payment_type;

-- Q5 [easy]: What is the total freight value across all order items?
SELECT ROUND(SUM(freight_value), 2) AS total_freight
FROM order_items;

-- Q6 [easy]: How many orders have the status 'shipped'?
SELECT COUNT(*) AS shipped_orders
FROM orders
WHERE order_status = 'shipped';

-- Q7 [easy]: What is the highest single item price?
SELECT MAX(price) AS highest_item_price
FROM order_items;

-- Q8 [easy]: How many reviews gave a score of 5?
SELECT COUNT(*) AS five_star_reviews
FROM order_reviews
WHERE review_score = 5;

-- Q9 [easy]: How many sellers are in the state of SP?
SELECT COUNT(*) AS sellers_in_sp
FROM sellers
WHERE seller_state = 'SP';

-- Q10 [easy]: How many orders were placed in November 2017?
SELECT COUNT(*) AS november_orders
FROM orders
WHERE order_purchase_timestamp >= TIMESTAMP '2017-11-01'
  AND order_purchase_timestamp < TIMESTAMP '2017-12-01';

-- Q11 [medium]: Total payment revenue by payment type.
SELECT payment_type, ROUND(SUM(payment_value), 2) AS total_revenue
FROM order_payments
GROUP BY payment_type
ORDER BY total_revenue DESC;

-- Q12 [medium]: Top 5 customer states by number of orders.
SELECT c.customer_state,
       COUNT(DISTINCT o.order_id) AS total_orders
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
GROUP BY c.customer_state
ORDER BY total_orders DESC
LIMIT 5;

-- Q13 [medium]: Average delivery time in days for delivered orders (purchase to customer delivery).
SELECT ROUND(
    AVG(
        DATE_DIFF(
            'second',
            order_purchase_timestamp,
            order_delivered_customer_date
        ) / 86400.0
    ), 2
) AS avg_delivery_days
FROM orders
WHERE order_status = 'delivered'
  AND order_delivered_customer_date IS NOT NULL
  AND order_purchase_timestamp IS NOT NULL;

-- Q14 [medium]: Top 5 sellers by number of distinct orders.
SELECT seller_id,
       COUNT(DISTINCT order_id) AS total_orders
FROM order_items
GROUP BY seller_id
ORDER BY total_orders DESC
LIMIT 5;

-- Q15 [medium]: Average number of items per order.
SELECT ROUND(
    COUNT(*) * 1.0 / COUNT(DISTINCT order_id), 2
) AS avg_items_per_order
FROM order_items;

-- Q16 [medium]: Which product category has the most items sold (English name)?
SELECT COALESCE(ct.product_category_name_english,
                p.product_category_name) AS category,
       COUNT(*) AS items_sold
FROM order_items oi
JOIN products p ON oi.product_id = p.product_id
LEFT JOIN category_translation ct
    ON p.product_category_name = ct.product_category_name
GROUP BY category
ORDER BY items_sold DESC
LIMIT 1;

-- Q17 [medium]: Monthly payment revenue for 2017.
SELECT DATE_TRUNC('month', o.order_purchase_timestamp) AS month,
       ROUND(SUM(op.payment_value), 2) AS payment_revenue
FROM orders o
JOIN order_payments op ON o.order_id = op.order_id
WHERE o.order_purchase_timestamp >= TIMESTAMP '2017-01-01'
  AND o.order_purchase_timestamp < TIMESTAMP '2018-01-01'
GROUP BY month
ORDER BY month;

-- Q18 [medium]: How many orders were paid with more than one payment type?
SELECT COUNT(*) AS orders_with_multiple_payment_types
FROM (
    SELECT order_id
    FROM order_payments
    GROUP BY order_id
    HAVING COUNT(DISTINCT payment_type) > 1
) x;

-- Q19 [medium]: Average number of installments for credit card payments.
SELECT ROUND(AVG(payment_installments), 2) AS avg_installments
FROM order_payments
WHERE payment_type = 'credit_card';

-- Q20 [medium]: Top 3 seller states by item revenue.
SELECT s.seller_state,
       ROUND(SUM(oi.price), 2) AS item_revenue
FROM order_items oi
JOIN sellers s ON oi.seller_id = s.seller_id
GROUP BY s.seller_state
ORDER BY item_revenue DESC
LIMIT 3;

-- Q21 [medium]: How many orders were delivered more than 7 days after the estimated date?
SELECT COUNT(*) AS orders_over_7_days_late
FROM orders
WHERE order_status = 'delivered'
  AND order_delivered_customer_date IS NOT NULL
  AND order_estimated_delivery_date IS NOT NULL
  AND order_delivered_customer_date >
      order_estimated_delivery_date + INTERVAL '7 days';

-- Q22 [medium]: What percentage of orders have at least one review?
SELECT ROUND(
    100.0 * COUNT(DISTINCT r.order_id) /
    (SELECT COUNT(*) FROM orders), 2
) AS reviewed_order_percentage
FROM order_reviews r;

-- Q23 [hard]: The 5 product categories with the highest average review score, among categories with at least 100 reviews.
WITH review_categories AS (
    SELECT DISTINCT
           r.review_id,
           r.order_id,
           r.review_score,
           COALESCE(ct.product_category_name_english,
                    p.product_category_name) AS category
    FROM order_reviews r
    JOIN order_items oi ON r.order_id = oi.order_id
    JOIN products p ON oi.product_id = p.product_id
    LEFT JOIN category_translation ct
        ON p.product_category_name = ct.product_category_name
)
SELECT category,
       ROUND(AVG(review_score), 2) AS avg_review_score,
       COUNT(*) AS review_count
FROM review_categories
GROUP BY category
HAVING COUNT(*) >= 100
ORDER BY avg_review_score DESC
LIMIT 5;

-- Q24 [hard]: How many unique customers placed more than one order?
SELECT COUNT(*) AS repeat_customers
FROM (
    SELECT c.customer_unique_id
    FROM orders o
    JOIN customers c ON o.customer_id = c.customer_id
    GROUP BY c.customer_unique_id
    HAVING COUNT(DISTINCT o.order_id) > 1
) x;

-- Q25 [hard]: What share of total item revenue comes from the top 10 sellers?
WITH seller_revenue AS (
    SELECT seller_id, SUM(price) AS revenue
    FROM order_items
    GROUP BY seller_id
),
top_sellers AS (
    SELECT revenue
    FROM seller_revenue
    ORDER BY revenue DESC
    LIMIT 10
)
SELECT ROUND(
    100.0 * SUM(revenue) /
    (SELECT SUM(price) FROM order_items), 2
) AS top_10_seller_revenue_percentage
FROM top_sellers;

-- Q26 [hard]: Average order value by customer state, top 5 states.
WITH order_totals AS (
    SELECT order_id, SUM(payment_value) AS order_value
    FROM order_payments
    GROUP BY order_id
)
SELECT c.customer_state,
       ROUND(AVG(ot.order_value), 2) AS avg_order_value
FROM order_totals ot
JOIN orders o ON ot.order_id = o.order_id
JOIN customers c ON o.customer_id = c.customer_id
GROUP BY c.customer_state
ORDER BY avg_order_value DESC
LIMIT 5;

-- Q27 [hard]: Which month in 2017 had the highest payment revenue, and how much was it?
SELECT DATE_TRUNC('month', o.order_purchase_timestamp) AS month,
       ROUND(SUM(op.payment_value), 2) AS payment_revenue
FROM orders o
JOIN order_payments op ON o.order_id = op.order_id
WHERE o.order_purchase_timestamp >= TIMESTAMP '2017-01-01'
  AND o.order_purchase_timestamp < TIMESTAMP '2018-01-01'
GROUP BY month
ORDER BY payment_revenue DESC
LIMIT 1;

-- Q28 [hard]: Percentage of delivered orders that were late, for each purchase year.
SELECT EXTRACT(YEAR FROM order_purchase_timestamp) AS purchase_year,
       ROUND(
           100.0 * COUNT(*) FILTER (
               WHERE order_delivered_customer_date >
                     order_estimated_delivery_date
           ) / COUNT(*), 2
       ) AS late_delivery_percentage
FROM orders
WHERE order_status = 'delivered'
  AND order_delivered_customer_date IS NOT NULL
  AND order_estimated_delivery_date IS NOT NULL
GROUP BY purchase_year
ORDER BY purchase_year;

-- Q29 [hard]: Cumulative payment revenue by month in 2017.
WITH monthly_revenue AS (
    SELECT DATE_TRUNC('month', o.order_purchase_timestamp) AS month,
           SUM(op.payment_value) AS revenue
    FROM orders o
    JOIN order_payments op ON o.order_id = op.order_id
    WHERE o.order_purchase_timestamp >= TIMESTAMP '2017-01-01'
      AND o.order_purchase_timestamp < TIMESTAMP '2018-01-01'
    GROUP BY month
)
SELECT month,
       ROUND(revenue, 2) AS monthly_revenue,
       ROUND(
           SUM(revenue) OVER (ORDER BY month), 2
       ) AS cumulative_revenue
FROM monthly_revenue
ORDER BY month;

-- Q30 [hard]: The 5 slowest product categories by average delivery days, among categories with at least 100 items sold.
SELECT COALESCE(ct.product_category_name_english,
                p.product_category_name) AS category,
       ROUND(
           AVG(
               DATE_DIFF(
                   'second',
                   o.order_purchase_timestamp,
                   o.order_delivered_customer_date
               ) / 86400.0
           ), 2
       ) AS avg_delivery_days,
       COUNT(*) AS items_sold
FROM order_items oi
JOIN orders o ON oi.order_id = o.order_id
JOIN products p ON oi.product_id = p.product_id
LEFT JOIN category_translation ct
    ON p.product_category_name = ct.product_category_name
WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date IS NOT NULL
GROUP BY category
HAVING COUNT(*) >= 100
ORDER BY avg_delivery_days DESC
LIMIT 5;
