-- Business questions for the UCI Online Retail project (SQLite dialect).
-- Load a cleaned table named `sales` with columns:
--   InvoiceNo, StockCode, Description, Quantity, InvoiceDate (YYYY-MM-DD HH:MM:SS),
--   UnitPrice, CustomerID, Country, Revenue
-- `src/clean_and_analyse.py` can export this table; see docs/ROADMAP.md Day 3.

-- Q1. Monthly revenue and orders trend
SELECT strftime('%Y-%m', InvoiceDate) AS month,
       COUNT(DISTINCT InvoiceNo) AS orders,
       ROUND(SUM(Revenue), 2) AS revenue_gbp
FROM sales
GROUP BY month
ORDER BY month;

-- Q2. Revenue by country (share of total)
SELECT Country,
       COUNT(DISTINCT InvoiceNo) AS orders,
       ROUND(SUM(Revenue), 2) AS revenue_gbp,
       ROUND(100.0 * SUM(Revenue) / (SELECT SUM(Revenue) FROM sales), 2) AS revenue_share_pct
FROM sales
GROUP BY Country
ORDER BY revenue_gbp DESC;

-- Q3. Top 20 products by revenue
SELECT StockCode, Description,
       SUM(Quantity) AS units_sold,
       ROUND(SUM(Revenue), 2) AS revenue_gbp
FROM sales
GROUP BY StockCode, Description
ORDER BY revenue_gbp DESC
LIMIT 20;

-- Q4. Most valuable customers by revenue and order count
SELECT CustomerID,
       COUNT(DISTINCT InvoiceNo) AS orders,
       ROUND(SUM(Revenue), 2) AS revenue_gbp
FROM sales
GROUP BY CustomerID
ORDER BY revenue_gbp DESC
LIMIT 20;

-- Q5. Repeat-purchase rate: customers with more than one order
SELECT COUNT(*) AS repeat_customers,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(DISTINCT CustomerID) FROM sales), 2) AS repeat_customer_pct
FROM (SELECT CustomerID FROM sales GROUP BY CustomerID HAVING COUNT(DISTINCT InvoiceNo) > 1);

-- Q6. Average basket size (lines and units per order)
SELECT ROUND(1.0 * COUNT(*) / COUNT(DISTINCT InvoiceNo), 2) AS lines_per_order,
       ROUND(1.0 * SUM(Quantity) / COUNT(DISTINCT InvoiceNo), 2) AS units_per_order
FROM sales;
