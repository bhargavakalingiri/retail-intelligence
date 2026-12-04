-- =====================================================
-- 1. OVERALL BUSINESS PERFORMANCE
-- Purpose: Get the key business metrics for the dataset
-- =====================================================

SELECT
    COUNT(DISTINCT invoice_no) AS total_orders,
    COUNT(DISTINCT product_key) AS unique_products,
    COUNT(DISTINCT country_key) AS total_countries,
    COUNT(DISTINCT CASE
        WHEN customer_key <> (
            SELECT customer_key
            FROM retail.dim_customer
            WHERE customer_id = -1
        )
        THEN customer_key
    END) AS unique_customers,
    SUM(quantity) AS total_quantity_sold,
    ROUND(SUM(revenue), 2) AS total_revenue,
    ROUND(AVG(revenue), 2) AS average_line_revenue
FROM retail.fact_sales;

-- =====================================================
-- 2. COUNTRY-WISE REVENUE ANALYSIS
-- Purpose: Identify the highest-revenue countries
-- =====================================================

SELECT
    c.country_name,
    COUNT(DISTINCT f.invoice_no) AS total_orders,
    SUM(f.quantity) AS total_quantity_sold,
    ROUND(SUM(f.revenue), 2) AS total_revenue,
    ROUND(
        SUM(f.revenue) * 100.0 /
        SUM(SUM(f.revenue)) OVER (),
        2
    ) AS revenue_percentage

FROM retail.fact_sales f

JOIN retail.dim_country c
    ON f.country_key = c.country_key

GROUP BY c.country_name

ORDER BY total_revenue DESC;