# Retail Intelligence – End-to-End Data Engineering & ML Pipeline

An end-to-end retail analytics and sales forecasting project built with Python, PostgreSQL, Machine Learning, FastAPI, and Streamlit.

## Overview

Retail Intelligence started as a project to explore how raw retail data can be turned into useful business insights.

I used the UCI Online Retail dataset and built a pipeline around it. This involved cleaning and processing transaction data with Python, designing a PostgreSQL star schema, performing business analysis using SQL, and developing a machine learning model to forecast daily sales.

I also built a FastAPI backend to expose analytical data and a Streamlit dashboard to explore the results through interactive visualizations.

The project covers the journey from raw transaction data to data processing, storage, analysis, forecasting, and visualization.

## Architecture

```mermaid
flowchart TD
    A["UCI Online Retail Dataset"] --> B["Python ETL Pipeline"]
    B --> C["Data Cleaning and Transformation"]
    C --> D["Cleaned Transaction Data"]
    D --> E[("PostgreSQL Star Schema")]

    E --> F["SQL Analytics Views"]
    F --> G["FastAPI Backend"]

    E --> H["Daily Sales Aggregation"]
    H --> I["Feature Engineering"]
    I --> J["Random Forest Model"]
    J --> K["Sales Forecast"]

    E --> L["Streamlit Dashboard"]
    K --> L

    G -. "Independent API access" .-> E
```

The FastAPI backend and Streamlit dashboard connect to PostgreSQL independently. The dashboard also loads the trained forecasting model and its supporting historical sales data.

## Technology Stack

| Category          | Technologies              |
| ----------------- | ------------------------- |
| Programming       | Python                    |
| Data Processing   | Pandas, NumPy             |
| Database          | PostgreSQL                |
| Data Analysis     | SQL                       |
| Machine Learning  | Scikit-learn              |
| Model Persistence | Joblib                    |
| Backend API       | FastAPI                   |
| Dashboard         | Streamlit, Plotly         |
| Development       | VS Code, Jupyter Notebook |
| Version Control   | Git, GitHub               |

## Dataset

**Source:** [UCI Online Retail Dataset](https://archive.ics.uci.edu/dataset/352/online+retail)

The dataset contains transactions from a UK-based online retail business between December 2010 and December 2011.

**Original dataset:**

- 541,909 transaction records
- 8 original columns
- Customer, product, invoice, quantity, price, date, and country information

**After data cleaning:**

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
8. Loads transformed transaction data into PostgreSQL.

**Data handling notes:**

- The cleaned dataset represents retained positive transaction records after the documented exclusions. It should not be interpreted as a fully reconciled net-sales ledger.
- Missing customer IDs are retained and mapped to an Unknown customer record in the database.

## Database Design

The project uses a PostgreSQL star schema to organize transaction data for analytical queries.

### Dimension tables

- `dim_product`
- `dim_customer`
- `dim_country`
- `dim_date`

### Fact table

- `fact_sales`

The fact table stores transaction-level sales information and connects to the dimension tables through foreign keys.

SQL views are used to simplify business analysis and provide reusable analytical queries.

## SQL Business Analytics

After loading the cleaned transaction data into PostgreSQL, I created analytical views to explore overall business performance, sales trends, country performance, product performance, and customer behaviour.

### Analytical Views

| View                     | Purpose                                                                   |
| ------------------------ | ------------------------------------------------------------------------- |
| `vw_business_kpis`       | Overall business KPIs, including orders, revenue, products, and customers |
| `vw_country_performance` | Revenue, orders, and customer distribution by country                     |
| `vw_customer_segments`   | RFM-based customer segmentation                                           |
| `vw_daily_sales`         | Daily revenue, quantity, and order analysis                               |
| `vw_monthly_sales`       | Monthly revenue, orders, and quantity analysis                            |
| `vw_product_performance` | Product revenue, quantity, orders, and revenue per order                  |

### Key Business Metrics

| Metric                           |         Result |
| -------------------------------- | -------------: |
| Total orders                     |         19,958 |
| Unique products                  |          3,921 |
| Countries                        |             38 |
| Identified customers             |          4,337 |
| Total quantity sold              |      5,417,210 |
| Total revenue                    | £10,396,457.60 |
| Average transaction-line revenue |         £19.81 |

### Customer Segmentation Using RFM

I implemented customer segmentation using Recency, Frequency, and Monetary (RFM) analysis.

- **Recency:** Number of days since the customer's most recent purchase.
- **Frequency:** Number of distinct invoices associated with the customer.
- **Monetary:** Total revenue generated by the customer.

Each RFM metric is assigned a score from 1 to 5 using PostgreSQL's `NTILE(5)` window function. The three scores are added to produce an overall RFM score between 3 and 15.

The reference date for recency calculations is December 10, 2011.

| RFM Score | Segment             |
| --------- | ------------------- |
| 13–15     | Champions           |
| 10–12     | Loyal Customers     |
| 8–9       | Potential Loyalists |
| 5–7       | At Risk             |
| 3–4       | Others              |

### Customer Segmentation Results

| Segment             | Customers |       Revenue |
| ------------------- | --------: | ------------: |
| Champions           |       937 | £6,082,187.45 |
| Loyal Customers     |     1,007 | £1,506,687.27 |
| Potential Loyalists |       707 |   £523,381.95 |
| At Risk             |     1,175 |   £440,532.30 |
| Others              |       511 |   £887,666.72 |

Unidentified customers are excluded from RFM segmentation.

### Additional Business Findings

- The United Kingdom accounts for approximately 84.22% of total recorded revenue.
- November 2011 recorded the highest monthly revenue at £1,503,866.78.
- Product performance analysis identifies the products and transaction items generating the highest revenue.

## Machine Learning – Daily Sales Forecasting

I built a Random Forest regression model to forecast daily retail revenue using historical sales patterns.

### Data Preparation

Daily sales data is extracted from PostgreSQL by joining the date dimension with the sales fact table. A `LEFT JOIN` ensures that dates without transactions are retained, with their revenue set to zero.

The resulting dataset contains 374 calendar-day records and is exported to:

`data/processed/daily_sales.csv`

### Feature Engineering

The model uses 10 features:

- **Calendar features:** Day of the week, month, and Saturday indicator.
- **Lag features:** Revenue from the previous 1, 7, 14, 21, and 28 days.
- **Rolling features:** 7-day and 28-day rolling average revenue.

Rolling averages are calculated using previous days only, avoiding the use of the current day's revenue when predicting that day.

### Model Training

I used `RandomForestRegressor` with the following configuration:

- Number of estimators: 200
- Maximum depth: 8
- Random state: 42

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

| Model                         |        MAE |       RMSE |
| ----------------------------- | ---------: | ---------: |
| Previous day                  | £25,119.50 | £31,538.68 |
| Previous week                 | £12,474.86 | £17,528.58 |
| Four-week average             | £11,591.56 | £15,583.87 |
| Random Forest                 | £11,229.72 | £15,764.24 |
| Random Forest + Saturday rule | £11,217.55 | £15,764.21 |

The hybrid model achieved approximately 3.23% lower MAE than the four-week average baseline. However, its RMSE was slightly higher, indicating that the improvement was not consistent across both error metrics.

The Random Forest model achieved an R² score of 0.6202.

These results represent one-step-ahead evaluation: actual historical observations from earlier test-period dates are available when calculating lag features for later test dates.

### Saturday Rule Validation

During training, all 39 Saturdays in the training dataset had zero revenue. The pattern was also consistent in the test period, where actual Saturday revenue was zero.

Based on this dataset-specific pattern, I implemented a Saturday zero-sales rule that overrides the Random Forest prediction when the forecast date falls on a Saturday.

The rule is applied only when the training process has validated the Saturday pattern.

### Next-Day Prediction

The prediction script loads the trained model, historical sales data, and model metadata to forecast the next calendar day's revenue.

It also calculates a four-week average baseline for comparison. The selected forecast uses the validated Saturday rule when applicable; otherwise, it uses the Random Forest prediction.

The trained model and its metadata are saved under `models/` for reuse.

**Forecasting note:** The historical dataset ends on December 9, 2011. The next-day prediction demonstrates the forecasting workflow using historical data; it is not a forecast of current retail sales.

## FastAPI Backend

I developed a REST API using FastAPI to expose retail analytics stored in PostgreSQL.

The API uses SQLAlchemy to connect to the database and execute queries against the analytical views.

### Available Endpoints

| Method | Endpoint           | Description                                |
| ------ | ------------------ | ------------------------------------------ |
| GET    | `/`                | Returns the API welcome message and status |
| GET    | `/health/database` | Checks the PostgreSQL database connection  |
| GET    | `/sales/summary`   | Returns overall business KPIs              |
| GET    | `/sales/daily`     | Returns daily sales information            |
| GET    | `/sales/countries` | Returns country-wise performance           |
| GET    | `/sales/products`  | Returns the top 20 products by revenue     |

The endpoints return analytical results in JSON format.

FastAPI also provides interactive API documentation through its `/docs` endpoint.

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


## Dashboard Screenshots

### Business Overview
![Business Overview](screenshots/business_overview.png)

### Revenue Analysis
![Revenue Analysis](screenshots/revenue_analysis.png)

### Customer Segmentation
![Customer Segmentation](screenshots/customer_segmentation.png)

### Sales Forecast
![Sales Forecast](screenshots/sales_forecast.png)

### Monthly Sales Details
![Monthly Sales Details](screenshots/Monthly%20Sales%20Details%20table.png)


## Project Structure

```text
Retail_Intelligence/
│
├── api/
│   └── main.py
│
├── config/
│   └── database.py
│
├── dashboard/
│   └── app.py
│
├── data/
│   ├── raw/
│   └── processed/
│       └── daily_sales.csv
│
├── models/
│   ├── sales_forecast_metadata.json
│   └── sales_forecast_model.pkl
│
├── notebooks/
│   └── 01_data_exploration.ipynb
│
├── sql/
│   ├── 01_create_tables.sql
│   ├── 02_create_views.sql
│   └── 03_analysis_queries.sql
│
├── src/
│   ├── __init__.py
│   ├── etl.py
│   ├── load_to_database.py
│   ├── predict_next_day.py
│   ├── prepare_ml_data.py
│   └── train_model.py
│
├── .gitignore
├── main.py
├── requirements.txt
└── README.md
```

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/bhargavakalingiri/retail-intelligence.git
cd retail-intelligence
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Download the Dataset

Download the [UCI Online Retail Dataset](https://archive.ics.uci.edu/dataset/352/online+retail).

Place the original Excel file in the `data/raw/` directory.

### 5. Configure Environment Variables

Create a `.env` file in the project root with your PostgreSQL credentials:

```env
DB_USER=your_postgres_username
DB_PASSWORD=your_postgres_password
DB_HOST=localhost
DB_PORT=5432
DB_NAME=retail_intelligence
```

Do not commit your `.env` file or expose your database credentials.

### 6. Set Up PostgreSQL

Create the `retail_intelligence` database in PostgreSQL.

Execute the table creation script:

```text
sql/01_create_tables.sql
```

### 7. Run the Data Pipeline

Run the ETL pipeline to load, clean, and transform the original dataset:

```bash
python main.py
```

Load the processed transaction data into PostgreSQL:

```bash
python -m src.load_to_database
```

After loading the data, create the analytical views:

```text
sql/02_create_views.sql
```

You can then execute the additional SQL analysis queries in:

```text
sql/03_analysis_queries.sql
```

### 8. Prepare and Train the Forecasting Model

Generate the daily sales dataset:

```bash
python -m src.prepare_ml_data
```

Train and evaluate the model:

```bash
python -m src.train_model
```

### 9. Run the FastAPI Backend

```bash
uvicorn api.main:app --reload
```

API documentation:

```text
http://127.0.0.1:8000/docs
```

### 10. Launch the Streamlit Dashboard

Open another terminal with the virtual environment activated:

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

**Bhargava Siddartha Kalingiri**

B.Tech – Artificial Intelligence and Machine Learning

GitHub: [@bhargavakalingiri](https://github.com/bhargavakalingiri)
