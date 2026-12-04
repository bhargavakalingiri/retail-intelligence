
-- =====================================================
-- RETAIL INTELLIGENCE: ANALYTICAL VIEWS
-- Schema: retail
-- =====================================================


-- 1. BUSINESS KPIs
CREATE OR REPLACE VIEW retail.vw_business_kpis AS
SELECT
    COUNT(DISTINCT invoice_no) AS total_orders,
    COUNT(DISTINCT product_key) AS unique_products,
    COUNT(DISTINCT country_key) AS total_countries,
    COUNT(DISTINCT customer_key) FILTER (
        WHERE customer_key <> (
            SELECT customer_key
            FROM retail.dim_customer
            WHERE customer_id = -1
        )
    ) AS unique_customers,
    SUM(quantity) AS total_quantity_sold,
    ROUND(SUM(revenue), 2) AS total_revenue,
    ROUND(AVG(revenue), 2) AS average_line_revenue
FROM retail.fact_sales;


-- 2. COUNTRY PERFORMANCE
CREATE OR REPLACE VIEW retail.vw_country_performance AS
SELECT
    c.country_name,
    ROUND(SUM(f.revenue), 2) AS total_revenue,
    COUNT(DISTINCT f.invoice_no) AS total_orders,
    COUNT(DISTINCT
        CASE
            WHEN cu.customer_id <> -1 THEN cu.customer_id
            ELSE NULL
        END
    ) AS unique_customers,
    SUM(f.quantity) AS total_quantity_sold
FROM retail.fact_sales f
JOIN retail.dim_country c
    ON f.country_key = c.country_key
JOIN retail.dim_customer cu
    ON f.customer_key = cu.customer_key
GROUP BY c.country_name;


-- 3. CUSTOMER SEGMENTATION (RFM)
CREATE OR REPLACE VIEW retail.vw_customer_segments AS
WITH customer_rfm AS (
    SELECT
        c.customer_id,
        DATE '2011-12-10' - MAX(d.full_date) AS recency,
        COUNT(DISTINCT f.invoice_no) AS frequency,
        SUM(f.revenue) AS monetary
    FROM retail.fact_sales f
    JOIN retail.dim_customer c
        ON f.customer_key = c.customer_key
    JOIN retail.dim_date d
        ON f.date_key = d.date_key
    WHERE c.customer_id <> -1
    GROUP BY c.customer_id
),
rfm_scores AS (
    SELECT
        customer_id,
        recency,
        frequency,
        monetary,
        NTILE(5) OVER (ORDER BY recency DESC) AS r_score,
        NTILE(5) OVER (ORDER BY frequency) AS f_score,
        NTILE(5) OVER (ORDER BY monetary) AS m_score
    FROM customer_rfm
),
scored_customers AS (
    SELECT
        customer_id,
        recency,
        frequency,
        monetary,
        r_score,
        f_score,
        m_score,
        r_score + f_score + m_score AS rfm_score
    FROM rfm_scores
)
SELECT
    customer_id,
    recency,
    frequency,
    ROUND(monetary, 2) AS monetary,
    r_score,
    f_score,
    m_score,
    rfm_score,
    CASE
        WHEN rfm_score >= 13 THEN 'Champions'
        WHEN rfm_score >= 10 THEN 'Loyal Customers'
        WHEN rfm_score >= 8 THEN 'Potential Loyalists'
        WHEN rfm_score >= 5 THEN 'At Risk'
        ELSE 'Others'
    END AS customer_segment
FROM scored_customers;


-- 4. DAILY SALES
CREATE OR REPLACE VIEW retail.vw_daily_sales AS
SELECT
    d.full_date,
    d.day_of_week,
    SUM(f.quantity) AS total_quantity_sold,
    ROUND(SUM(f.revenue), 2) AS total_revenue,
    COUNT(DISTINCT f.invoice_no) AS total_orders
FROM retail.fact_sales f
JOIN retail.dim_date d
    ON f.date_key = d.date_key
GROUP BY d.full_date, d.day_of_week;


-- 5. MONTHLY SALES
CREATE OR REPLACE VIEW retail.vw_monthly_sales AS
SELECT
    d.year,
    d.month,
    d.month_name,
    ROUND(SUM(f.revenue), 2) AS total_revenue,
    COUNT(DISTINCT f.invoice_no) AS total_orders,
    SUM(f.quantity) AS total_quantity_sold
FROM retail.fact_sales f
JOIN retail.dim_date d
    ON f.date_key = d.date_key
GROUP BY d.year, d.month, d.month_name;


-- 6. PRODUCT PERFORMANCE
CREATE OR REPLACE VIEW retail.vw_product_performance AS
SELECT
    p.stock_code,
    p.description,
    SUM(f.quantity) AS total_quantity_sold,
    ROUND(SUM(f.revenue), 2) AS total_revenue,
    COUNT(DISTINCT f.invoice_no) AS total_orders,
    ROUND(
        SUM(f.revenue) /
        NULLIF(COUNT(DISTINCT f.invoice_no), 0)::NUMERIC,
        2
    ) AS revenue_per_order
FROM retail.fact_sales f
JOIN retail.dim_product p
    ON f.product_key = p.product_key
GROUP BY p.stock_code, p.description;
