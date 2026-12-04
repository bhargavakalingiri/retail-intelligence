
CREATE SCHEMA IF NOT EXISTS retail;

CREATE TABLE IF NOT EXISTS retail.dim_product (
    product_key SERIAL PRIMARY KEY,
    stock_code VARCHAR(50) UNIQUE NOT NULL,
    description TEXT
);

CREATE TABLE IF NOT EXISTS retail.dim_customer (
    customer_key SERIAL PRIMARY KEY,
    customer_id INTEGER UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS retail.dim_country (
    country_key SERIAL PRIMARY KEY,
    country_name VARCHAR(100) UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS retail.dim_date (
    date_key INTEGER PRIMARY KEY,
    full_date DATE UNIQUE NOT NULL,
    day INTEGER,
    month INTEGER,
    month_name VARCHAR(20),
    quarter INTEGER,
    year INTEGER,
    day_of_week VARCHAR(20)
);

CREATE TABLE IF NOT EXISTS retail.fact_sales (
    sales_key BIGSERIAL PRIMARY KEY,
    invoice_no VARCHAR(20) NOT NULL,
    product_key INTEGER REFERENCES retail.dim_product(product_key),
    customer_key INTEGER REFERENCES retail.dim_customer(customer_key),
    country_key INTEGER REFERENCES retail.dim_country(country_key),
    date_key INTEGER REFERENCES retail.dim_date(date_key),
    quantity INTEGER NOT NULL,
    unit_price NUMERIC(12,3) NOT NULL,
    revenue NUMERIC(14,3) NOT NULL
);
