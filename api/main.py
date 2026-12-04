
from fastapi import FastAPI, HTTPException
from sqlalchemy import text

from config.database import engine

app = FastAPI(
    title="Retail Intelligence API",
    description="API for retail sales forecasting and analytics",
    version="1.0.0"
)

@app.get("/")
def home():
    return {
        "message": "Welcome to Retail Intelligence API!",
        "status": "Running"
    }

@app.get("/health/database")
def database_health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "database": "PostgreSQL",
            "status": "Connected"
        }

    except Exception as error:
        return {
            "database": "PostgreSQL",
            "status": "Connection failed",
            "error": str(error)
        }
@app.get("/sales/summary")
def sales_summary():
    try:
        with engine.connect() as connection:
            result = connection.execute(
                text("SELECT * FROM retail.vw_business_kpis")
            )

            row = result.mappings().first()

            if row is None:
                return {"message": "No sales data available"}

            return dict(row)

    except Exception as error:
        return {
            "error": str(error)
        }

@app.get("/sales/daily")
def daily_sales():
    try:
        with engine.connect() as connection:
            result = connection.execute(
                text("""
                    SELECT
                        full_date,
                        day_of_week,
                        total_quantity_sold,
                        total_revenue,
                        total_orders
                    FROM retail.vw_daily_sales
                    ORDER BY full_date
                """)
            )

            rows = result.mappings().all()

            return [dict(row) for row in rows]

    except Exception as error:
        return {"error": str(error)}

@app.get("/sales/countries")
def country_performance():
    try:
        with engine.connect() as connection:
            result = connection.execute(
                text("""
                    SELECT
                        country_name,
                        total_revenue,
                        total_orders,
                        unique_customers,
                        total_quantity_sold
                    FROM retail.vw_country_performance
                    ORDER BY total_revenue DESC
                """)
            )

            rows = result.mappings().all()

            return [dict(row) for row in rows]

    except Exception as error:
        return {"error": str(error)}
@app.get("/sales/products")
def product_performance():
    query = """
        SELECT *
        FROM retail.vw_product_performance
        ORDER BY total_revenue DESC
        LIMIT 20;
    """

    try:
        with engine.connect() as connection:
            result = connection.execute(text(query))
            return [dict(row._mapping) for row in result]

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))