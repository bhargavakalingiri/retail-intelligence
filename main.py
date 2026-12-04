
from src.etl import load_data, clean_data, save_data


def main():
    print("===================================")
    print("   RETAIL INTELLIGENCE PIPELINE")
    print("===================================")

    # Step 1: Load raw data
    df = load_data()

    # Step 2: Clean and transform data
    cleaned_df = clean_data(df)

    # Step 3: Save processed data
    save_data(cleaned_df)

    print("\nPipeline completed successfully!")

    print("\nFinal Dataset Summary:")
    print("Total Records:", len(cleaned_df))
    print("Total Revenue: £", round(cleaned_df["Revenue"].sum(), 2))
    print("Unique Transactions:", cleaned_df["InvoiceNo"].nunique())
    print("Unique Customers:", cleaned_df["CustomerID"].nunique())
    print("Unique Products:", cleaned_df["StockCode"].nunique())


if __name__ == "__main__":
    main()
