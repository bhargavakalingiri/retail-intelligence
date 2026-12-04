# Retail Intelligence – End-to-End Data Engineering & ML Pipeline

An end-to-end retail analytics and sales forecasting project built with Python, PostgreSQL, Machine Learning, FastAPI, and Streamlit.

## Overview

Retail Intelligence started as a project to explore how raw retail data can be turned into useful business insights.

I used the UCI Online Retail dataset and built a complete pipeline around it. This involved cleaning and processing transaction data with Python, designing a PostgreSQL star schema, performing business analysis using SQL, and developing a machine learning model to forecast daily sales.

I also built a FastAPI backend to serve analytical data and a Streamlit dashboard to bring the results together in an interactive interface.

The project covers the journey from raw transaction data to data processing, storage, analysis, forecasting, and visualization.

## Architecture

```mermaid
flowchart TD
    A[UCI Online Retail Dataset] --> B[Python ETL Pipeline]
    B --> C[Data Cleaning and Transformation]
    C --> D[Processed Daily Sales Data]
    C --> E[PostgreSQL Database]
    E --> F[Star Schema]
    F --> G[SQL Analytics Views]
    G --> H[FastAPI Backend]
    H --> I[Streamlit Dashboard]
    D --> J[Feature Engineering]
    J --> K[Random Forest Model]
    K --> L[Sales Forecast]
    L --> I
```

## Technology Stack

| Category | Technologies |
|---|---|
| Programming | Python |
| Data Processing | Pandas, NumPy |
| Database | PostgreSQL |
| Data Analysis | SQL |
| Machine Learning | Scikit-learn |
| Model Persistence | Joblib |
| Backend API | FastAPI |
| Dashboard | Streamlit, Plotly |
| Development | VS Code, Jupyter Notebook |
| Version Control | Git, GitHub |

## Dataset

**Source:** [UCI Online Retail Dataset](https://archive.ics.uci.edu/dataset/352/online+retail)

The dataset contains transactions from a UK-based online retail business between December 2010 and December 2011.

Original dataset:
- 541,909 transaction records
- 8 original columns
- Customer, product, invoice, quantity, price, date, and country information

After data cleaning:
- 524,876 records retained
- 3,921 distinct products
- 38 countries
- 4,337 identified customers
- 374 daily sales records

## Data Engineering Pipeline

The ETL pipeline performs the following operations:

1. Loads the original Excel dataset using Pandas.
2. Removes exact duplicate records.
3. Excludes cancellation invoices.
4. Excludes two verified original invoices associated with matching cancellation records.
5. Removes non-positive quantities and unit prices.
6. Calculates transaction revenue using quantity multiplied by unit price.
7. Generates daily sales aggregates.
8. Loads transformed data into PostgreSQL.

**Note:** The cleaned dataset represents retained positive transaction records after the documented exclusions. It should not be interpreted as a fully reconciled net-sales ledger.

## Database Design

The project uses a PostgreSQL star schema.

### Dimension tables
- `dim_product`
- `dim_customer`
- `dim_country`
- `dim_date`

### Fact table
- `fact_sales`

The fact table stores transaction-level sales information and connects to the dimension tables through foreign keys.

SQL views are used to simplify business analysis and provide reusable analytical queries.

## Business Analytics

The project includes SQL-based analysis of:

- Overall business KPIs
- Country-wise revenue performance
- Top-performing products
- Customer segmentation
- Monthly revenue trends
- Daily sales performance

### Selected findings

- Total recorded revenue: approximately £10.40 million.
- Total orders: 19,958.
- The United Kingdom contributes approximately 84.22% of recorded revenue.
- November 2011 has the highest monthly revenue in the dataset.

Customer segmentation uses an RFM-based approach (Recency, Frequency, Monetary).

## Machine Learning – Daily Sales Forecasting

I built a Random Forest regression model to forecast daily retail revenue using historical sales patterns.

### Data Preparation

Daily sales data is extracted from PostgreSQL by joining the date dimension with the sales fact table. A `LEFT JOIN` ensures that dates without transactions are retained, with their revenue set to zero.

The resulting dataset contains 374 calendar-day records and is exported to `data/processed/daily_sales.csv`.

### Feature Engineering

The model uses 10 features:

- Calendar features: day of the week, month and Saturday indicator
- Lag features: previous 1, 7, 14, 21 and 28 days of revenue
- Rolling features: 7-day and 28-day rolling average revenue

Rolling averages are calculated using previous days only, avoiding the use of the current day's revenue when predicting that day.

### Model Training

I used `RandomForestRegressor` with 200 trees and a maximum depth of 8.

The dataset is split chronologically:
- 80% for training
- 20% for testing

This preserves the time order of the data rather than randomly shuffling observations.

### Model Evaluation

The model was evaluated using a chronological 80/20 train-test split, with 276 training records and 70 testing records.

I compared the Random Forest model against three baseline forecasting approaches:

- Previous day's revenue
- Same day of the previous week
- Average revenue from the previous four weeks

| Model | MAE | RMSE |
|---|---:|---:|
| Previous day | £25,119.50 | £31,538.68 |
| Previous week | £12,474.86 | £17,528.58 |
| Four-week average | £11,591.56 | £15,583.87 |
| Random Forest | £11,229.72 | £15,764.24 |
| Random Forest + Saturday rule | £11,217.55 | £15,764.21 |

The hybrid model achieved approximately 3.23% lower MAE than the four-week average baseline. Its RMSE was slightly higher, indicating that the improvement was not consistent across both error metrics.

The Random Forest model achieved an R² score of 0.6202.

### Saturday Rule Validation

During training, all 39 Saturdays in the training dataset had zero revenue. The pattern was also consistent in the test period, where actual Saturday revenue was zero.

Based on this validation, I implemented a Saturday zero-sales rule that overrides the Random Forest prediction when the forecast date falls on a Saturday.

### Next-Day Prediction

The prediction script loads the trained model, historical sales data and model metadata to forecast the next calendar day's revenue.

It also calculates a four-week average baseline for comparison. A Saturday zero-sales rule is applied only when the training process has validated that pattern in the training data.

The trained model and its metadata are saved under `models/` for reuse.

## SQL Business Analytics

After loading the cleaned transaction data into PostgreSQL, I created analytical views to explore overall business performance, sales trends, country performance, product performance and customer behaviour.

### Analytical Views

| View | Purpose |
|---|---|
| `vw_business_kpis` | Overall business KPIs, including orders, revenue, products and customers |
| `vw_country_performance` | Revenue, orders and customer distribution by country |
| `vw_customer_segments` | RFM-based customer segmentation |
| `vw_daily_sales` | Daily revenue, quantity and order analysis |
| `vw_monthly_sales` | Monthly revenue, orders and quantity analysis |
| `vw_product_performance` | Product revenue, quantity, orders and revenue per order |

### Key Business Metrics

| Metric | Result |
|---|---:|
| Total orders | 19,958 |
| Unique products | 3,921 |
| Countries | 38 |
| Identified customers | 4,337 |
| Total quantity sold | 5,417,210 |
| Total revenue | £10,396,457.60 |
| Average transaction-line revenue | £19.81 |

### Customer Segmentation Using RFM

I implemented customer segmentation using Recency, Frequency and Monetary (RFM) analysis.

- **Recency:** Number of days since the customer's most recent purchase.
- **Frequency:** Number of distinct invoices associated with the customer.
- **Monetary:** Total revenue generated by the customer.

Each RFM metric is assigned a score from 1 to 5 using PostgreSQL's `NTILE(5)` window function. The three scores are added to produce an overall RFM score between 3 and 15.

The reference date for recency calculations is December 10, 2011.

| RFM Score | Segment |
|---|---|
| 13–15 | Champions |
| 10–12 | Loyal Customers |
| 8–9 | Potential Loyalists |
| 5–7 | At Risk |
| 3–4 | Others |

### Customer Segmentation Results

| Segment | Customers | Revenue |
|---|---:|---:|
| Champions | 937 | £6,082,187.45 |
| Loyal Customers | 1,007 | £1,506,687.27 |
| Potential Loyalists | 707 | £523,381.95 |
| At Risk | 1,175 | £440,532.30 |
| Others | 511 | £887,666.72 |

Unidentified customers are excluded from RFM segmentation.

### Additional Business Findings

- The United Kingdom accounts for approximately 84.22% of total revenue.
- November 2011 recorded the highest monthly revenue at £1,503,866.78.
- The product performance analysis identifies the products and transaction items generating the highest revenue.

## FastAPI Backend

I developed a REST API using FastAPI to expose retail analytics stored in PostgreSQL.

The API uses SQLAlchemy to connect to the database and execute queries against the analytical views.

### Available Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Returns the API welcome message and status |
| GET | `/health/database` | Checks the PostgreSQL database connection |
| GET | `/sales/summary` | Returns overall business KPIs |
| GET | `/sales/daily` | Returns daily sales information |
| GET | `/sales/countries` | Returns country-wise performance |
| GET | `/sales/products` | Returns the top 20 products by revenue |

The endpoints return analytical results in JSON format.

## Interactive Streamlit Dashboard

The Streamlit dashboard brings the retail analytics and forecasting results together in one interface. It connects directly to PostgreSQL and uses the trained machine learning model to generate a historical next-day sales forecast.

### Dashboard Features

- **Business Overview:** Displays total revenue, orders, unique customers, unique products, countries, quantity sold, and average line revenue.
- **Country Filtering:** Allows users to explore country-specific KPIs, daily sales, product performance, and monthly revenue.
- **Daily Sales Trend:** Visualizes daily revenue with a selectable date range.
- **Country Performance:** Compares revenue across the top-performing countries.
- **Product Performance:** Displays the top 10 items ranked by revenue.
- **Customer Segmentation:** Analyzes customer distribution and spending across RFM-based segments.
- **Sales Forecasting:** Compares the Random Forest prediction with a four-week average baseline and displays the selected forecast.
- **Monthly Revenue Analysis:** Shows monthly revenue trends, order counts, and quantities sold.

The country filter applies to the relevant sales sections. Country comparison, customer segmentation, and the machine learning forecast remain global.

The forecasting section uses the historical dataset ending in December 2011. It demonstrates the model's next-day prediction workflow rather than providing a forecast for current retail sales.

## Project Structure

Retail_Intelligence/
├── api/
├── config/
├── dashboard/
├── data/
│   └── processed/
│       └── daily_sales.csv
├── models/
├── notebooks/
├── sql/
├── src/
├── .gitignore
├── main.py
└── README.md

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/bhargavakalingiri/retail-intelligence.git
cd retail-intelligence
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

Install the required Python packages:

```bash
pip install pandas numpy openpyxl sqlalchemy psycopg2-binary python-dotenv scikit-learn joblib fastapi uvicorn streamlit plotly matplotlib jupyter
```

### 4. Download the dataset

Download the UCI Online Retail dataset and place `Online Retail.xlsx` inside:

```text
data/raw/
```

### 5. Configure PostgreSQL

Create a PostgreSQL database named:

```text
retail_intelligence
```

Configure your database connection variables in a local `.env` file. Refer to the database configuration module for the required variable names.

Never commit database passwords or other secrets to GitHub.

### 6. Run the ETL pipeline

```bash
python -m src.etl
```

### 7. Load data into PostgreSQL

```bash
python -m src.load_to_database
```

### 8. Train the machine learning model

```bash
python -m src.train_model
```

### 9. Start the FastAPI application

```bash
uvicorn api.main:app --reload
```

Open the interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

### 10. Launch the Streamlit dashboard

Open another terminal and run:

```bash
streamlit run dashboard/app.py
```

## Future Improvements

- Docker containerization
- Apache Airflow orchestration
- Automated model retraining
- Improved forecasting models
- Cloud deployment
- Additional business intelligence metrics

## Author

**Bhargava Siddharth Kalingiri**

B.Tech – Artificial Intelligence and Machine Learning

GitHub: [@bhargavakalingiri](https://github.com/bhargavakalingiri)

---

*This project was developed as a practical implementation of data engineering, database management, business analytics, and machine learning concepts.*