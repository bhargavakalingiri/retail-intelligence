
import pandas as pd
from sqlalchemy import text
from config.database import engine

query = """
SELECT
    d.full_date,
    COALESCE(SUM(f.revenue), 0) AS daily_revenue
FROM retail.dim_date d
LEFT JOIN retail.fact_sales f
    ON d.date_key = f.date_key
GROUP BY d.full_date
ORDER BY d.full_date;
"""

with engine.connect() as connection:
    daily_sales = pd.read_sql(
        text(query),
        connection
    )

daily_sales["full_date"] = pd.to_datetime(
    daily_sales["full_date"]
)
daily_sales = daily_sales.rename(
    columns={
        "full_date": "Date",
        "daily_revenue": "Daily_Revenue"
    }
)

output_path = "data/processed/daily_sales.csv"

daily_sales.to_csv(output_path, index=False)

print("Daily sales dataset prepared!")
print("Total days:", len(daily_sales))
print(daily_sales.head())
print("\nDataset information:")
print(daily_sales.info())
