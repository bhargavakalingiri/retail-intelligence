from pathlib import Path

import pandas as pd


# Project directories
PROJECT_ROOT = Path(__file__).resolve().parent.parent

RAW_DATA_PATH = PROJECT_ROOT / "data" / "raw" / "Online Retail.xlsx"

PROCESSED_DATA_PATH = (
    PROJECT_ROOT / "data" / "processed" / "retail_cleaned.csv"
)


def load_data():
    """Load the original retail dataset."""

    print("Loading raw dataset...")

    df = pd.read_excel(RAW_DATA_PATH)

    print(f"Loaded {len(df)} records.")

    return df


def clean_data(df):
    """Clean retail transaction records."""

    print("Starting data cleaning...")

    # Remove exact duplicates
    df = df.drop_duplicates().copy()

    # Exclude cancellation invoices
    df = df[
        ~df["InvoiceNo"].astype(str).str.startswith("C")
    ].copy()

    # Exclude verified original invoices that were later cancelled
    verified_cancelled_invoices = ["581483", "541431"]

    df = df[
         ~df["InvoiceNo"].astype(str).isin(verified_cancelled_invoices)
     ].copy()

    # Keep positive quantities and prices
    df = df[
        (df["Quantity"] > 0) &
        (df["UnitPrice"] > 0)
    ].copy()

    # Calculate revenue
    df["Revenue"] = df["Quantity"] * df["UnitPrice"]

    # Convert identifiers to appropriate types
    df["InvoiceNo"] = df["InvoiceNo"].astype("string")
    df["StockCode"] = df["StockCode"].astype("string")
    df["CustomerID"] = df["CustomerID"].astype("Int64")

    print(f"Cleaning completed. Remaining records: {len(df)}")

    return df


def save_data(df):
    """Save the cleaned dataset as a CSV file."""

    PROCESSED_DATA_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    df.to_csv(PROCESSED_DATA_PATH, index=False)

    print(f"Processed dataset saved to: {PROCESSED_DATA_PATH}")
DAILY_SALES_PATH = (
    PROJECT_ROOT / "data" / "processed" / "daily_sales.csv"
)
def create_daily_sales(df):
    """Aggregate transaction revenue into daily sales."""

    print("Creating daily sales dataset...")

    df = df.copy()
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])

    # Aggregate revenue by calendar date
    daily_sales = (
        df.groupby(df["InvoiceDate"].dt.normalize())["Revenue"]
        .sum()
        .reset_index()
    )

    daily_sales.columns = ["Date", "Daily_Revenue"]

    # Include dates with no transactions as zero-sales days
    all_dates = pd.date_range(
        start=daily_sales["Date"].min(),
        end=daily_sales["Date"].max(),
        freq="D"
    )

    daily_sales = (
        daily_sales.set_index("Date")
        .reindex(all_dates, fill_value=0)
        .rename_axis("Date")
        .reset_index()
    )

    DAILY_SALES_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    daily_sales.to_csv(DAILY_SALES_PATH, index=False)

    print(f"Daily sales records: {len(daily_sales)}")
    print(f"Saved to: {DAILY_SALES_PATH}")

    return daily_sales
def main():
    """Run the complete ETL pipeline."""

    raw_df = load_data()

    cleaned_df = clean_data(raw_df)

    save_data(cleaned_df)

    daily_sales = create_daily_sales(cleaned_df)

    print("\nETL pipeline completed successfully!")
    print(f"Cleaned records: {len(cleaned_df)}")
    print(f"Daily sales records: {len(daily_sales)}")


if __name__ == "__main__":
    main()