-- Q1: How many unique customers are in the state of SP?
SELECT COUNT(DISTINCT customer_unique_id) AS n
FROM customers
WHERE customer_state = 'SP';

-- Q2: What are the top 3 states by number of unique customers?
SELECT customer_state, COUNT(DISTINCT customer_unique_id) AS n
FROM customers
GROUP BY customer_state
ORDER BY n DESC
LIMIT 3;

-- Q3: What is the total revenue from payments for orders placed in 2017?
SELECT SUM(p.payment_value) AS revenue
FROM order_payments p
JOIN orders o ON o.order_id = p.order_id
WHERE EXTRACT(year FROM o.order_purchase_timestamp) = 2017;

-- Q4: What is the average order value across all orders?
SELECT AVG(order_total) AS avg_order_value
FROM (
  SELECT order_id, SUM(payment_value) AS order_total
  FROM order_payments
  GROUP BY order_id
);

-- Q5: What percentage of delivered orders placed in 2018 were delivered late?
SELECT 100.0 * SUM(CASE WHEN order_delivered_customer_date > order_estimated_delivery_date THEN 1 ELSE 0 END) / COUNT(*) AS late_pct
FROM orders
WHERE order_status = 'delivered'
  AND EXTRACT(year FROM order_purchase_timestamp) = 2018;

-- Q6: Who are the top 5 sellers by revenue in 2017?
SELECT oi.seller_id, SUM(oi.price) AS revenue
FROM order_items oi
JOIN orders o ON o.order_id = oi.order_id
WHERE EXTRACT(year FROM o.order_purchase_timestamp) = 2017
GROUP BY oi.seller_id
ORDER BY revenue DESC
LIMIT 5;

-- Q7: Which 3 product categories earned the most revenue (English names)?
SELECT t.product_category_name_english, SUM(oi.price) AS revenue
FROM order_items oi
JOIN products p ON p.product_id = oi.product_id
JOIN category_translation t ON t.product_category_name = p.product_category_name
GROUP BY t.product_category_name_english
ORDER BY revenue DESC
LIMIT 3;

-- Q8: How many orders were canceled?
SELECT COUNT(*) AS canceled_orders
FROM orders
WHERE order_status = 'canceled';

-- Q9: How many orders were placed in each month of 2018?
SELECT date_trunc('month', order_purchase_timestamp) AS month, COUNT(*) AS n
FROM orders
WHERE EXTRACT(year FROM order_purchase_timestamp) = 2018
GROUP BY month
ORDER BY month;

-- Q10: What is the average review score for delivered orders?
SELECT AVG(r.review_score) AS avg_score
FROM order_reviews r
JOIN orders o ON o.order_id = r.order_id
WHERE o.order_status = 'delivered';