import pandas as pd
from sqlalchemy import text

from config.database import engine

# Load the cleaned retail dataset
DATA_PATH = "data/processed/retail_cleaned.csv"

df = pd.read_csv(
    DATA_PATH,
    dtype={
        "InvoiceNo": "string",
        "StockCode": "string"
    },
    low_memory=False
)

print("Dataset loaded successfully!")
print("Total records:", len(df))
print(df.head())
print(df.columns.tolist())

def load_products(df):
    products = df[["StockCode", "Description"]].drop_duplicates(
       subset=["StockCode"]
    )

    products = products.rename(columns={
        "StockCode": "stock_code",
        "Description": "description"
    })

    with engine.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO retail.dim_product (stock_code, description)
                VALUES (:stock_code, :description)
                ON CONFLICT (stock_code) DO NOTHING
            """),
            products.where(pd.notna(products), None).to_dict("records")
        )

    print(f"Products processed: {len(products)}")

def load_countries(df):
    countries = df[["Country"]].drop_duplicates()

    countries = countries.rename(columns={
        "Country": "country_name"
    })

    with engine.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO retail.dim_country (country_name)
                VALUES (:country_name)
                ON CONFLICT (country_name) DO NOTHING
            """),
            countries.to_dict("records")
        )

    print(f"Countries processed: {len(countries)}") 

def load_customers(df):
    customers = df[["CustomerID"]].dropna().drop_duplicates()

    customers["CustomerID"] = customers["CustomerID"].astype("int64")

    customers = customers.rename(columns={
        "CustomerID": "customer_id"
    })

    with engine.begin() as connection:
        # Load actual customers
        connection.execute(
            text("""
                INSERT INTO retail.dim_customer (customer_id)
                VALUES (:customer_id)
                ON CONFLICT (customer_id) DO NOTHING
            """),
            customers.to_dict("records")
        )

        # Add one special record for unknown customers
        connection.execute(
            text("""
                INSERT INTO retail.dim_customer (customer_id)
                VALUES (-1)
                ON CONFLICT (customer_id) DO NOTHING
            """)
        )

    print(f"Customers processed: {len(customers)}")
    print("Unknown customer record added.")

def load_dates(df):
    # Convert InvoiceDate into datetime format
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])

    # Get the first and last dates
    start_date = df["InvoiceDate"].min().date()
    end_date = df["InvoiceDate"].max().date()

    # Generate every calendar date in the range
    date_range = pd.date_range(
        start=start_date,
        end=end_date,
        freq="D"
    )

    dates = pd.DataFrame({
        "full_date": date_range
    })

    # Create date attributes
    dates["date_key"] = dates["full_date"].dt.strftime("%Y%m%d").astype(int)
    dates["day"] = dates["full_date"].dt.day
    dates["month"] = dates["full_date"].dt.month
    dates["month_name"] = dates["full_date"].dt.month_name()
    dates["quarter"] = dates["full_date"].dt.quarter
    dates["year"] = dates["full_date"].dt.year
    dates["day_of_week"] = dates["full_date"].dt.day_name()

    # Convert Timestamp into Python date objects
    dates["full_date"] = dates["full_date"].dt.date

    with engine.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO retail.dim_date (
                    date_key,
                    full_date,
                    day,
                    month,
                    month_name,
                    quarter,
                    year,
                    day_of_week
                )
                VALUES (
                    :date_key,
                    :full_date,
                    :day,
                    :month,
                    :month_name,
                    :quarter,
                    :year,
                    :day_of_week
                )
                ON CONFLICT (date_key) DO NOTHING
            """),
            dates.to_dict("records")
        )

    print(f"Dates processed: {len(dates)}")

def load_fact_sales(df):

    # Retrieve dimension key mappings
    products = pd.read_sql(
        text("SELECT product_key, stock_code FROM retail.dim_product"),
        engine
    )

    customers = pd.read_sql(
        text("SELECT customer_key, customer_id FROM retail.dim_customer"),
        engine
    )

    countries = pd.read_sql(
        text("SELECT country_key, country_name FROM retail.dim_country"),
        engine
    )

    dates = pd.read_sql(
        text("SELECT date_key, full_date FROM retail.dim_date"),
        engine
    )

    # Create lookup dictionaries
    product_map = dict(zip(products["stock_code"], products["product_key"]))
    customer_map = dict(zip(customers["customer_id"], customers["customer_key"]))
    country_map = dict(zip(countries["country_name"], countries["country_key"]))
    # Prepare sales data
    sales = df.copy()

    # Standardise values before mapping
    sales["StockCode"] = sales["StockCode"].astype(str)

    sales["CustomerID"] = (
        pd.to_numeric(sales["CustomerID"], errors="coerce")
        .fillna(-1)
        .astype("int64")
    )

    sales["InvoiceDate"] = pd.to_datetime(
        sales["InvoiceDate"]
    ).dt.date

    # Standardise date lookup keys
    dates["full_date"] = pd.to_datetime(
        dates["full_date"]
    ).dt.date

    date_map = dict(zip(dates["full_date"], dates["date_key"]))
    print("Dimension key mappings loaded!")
    print("Products:", len(product_map))
    print("Customers:", len(customer_map))
    print("Countries:", len(country_map))
    print("Dates:", len(date_map))

    # Map original values to dimension keys
    sales["product_key"] = sales["StockCode"].map(product_map)
    sales["customer_key"] = sales["CustomerID"].map(customer_map)
    sales["country_key"] = sales["Country"].map(country_map)
    sales["date_key"] = sales["InvoiceDate"].map(date_map)


    # Check for unsuccessful mappings
    mapping_columns = [
        "product_key",
        "customer_key",
        "country_key",
        "date_key"
    ]

    print("\nMissing dimension mappings:")
    print(sales[mapping_columns].isna().sum())

    # Stop if any dimension mapping is missing
    if sales[mapping_columns].isna().any().any():
        raise ValueError("Some sales records have missing dimension mappings!")

    # Prepare columns for the fact table
    fact_data = sales[[
        "InvoiceNo",
        "product_key",
        "customer_key",
        "country_key",
        "date_key",
        "Quantity",
        "UnitPrice",
        "Revenue"
    ]].copy()

    # Rename columns to match PostgreSQL
    fact_data = fact_data.rename(columns={
        "InvoiceNo": "invoice_no",
        "Quantity": "quantity",
        "UnitPrice": "unit_price",
        "Revenue": "revenue"
    })

    print("Fact table records prepared:", len(fact_data))

    
    # Refresh fact table and insert records in batches
    batch_size = 5000

    insert_query = text("""
        INSERT INTO retail.fact_sales (
            invoice_no,
            product_key,
            customer_key,
            country_key,
            date_key,
            quantity,
            unit_price,
            revenue
    )
        VALUES (
            :invoice_no,
            :product_key,
            :customer_key,
            :country_key,
            :date_key,
            :quantity,
            :unit_price,
            :revenue
    )
""")

    with engine.begin() as connection:

         # Remove old fact records
         connection.execute(
             text("DELETE FROM retail.fact_sales")
         )

         print("Old fact records removed.")

         # Insert corrected records
         for start in range(0, len(fact_data), batch_size):

             batch = fact_data.iloc[
                 start:start + batch_size
             ].to_dict("records")

             connection.execute(insert_query, batch)

             print(
                 f"Inserted {min(start + batch_size, len(fact_data))}"
                 f" / {len(fact_data)} records"
             )

    print("Fact sales refresh completed successfully!")
load_products(df)
load_countries(df)
load_customers(df)
load_dates(df)
load_fact_sales(df)