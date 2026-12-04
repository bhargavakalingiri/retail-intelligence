import sys
from pathlib import Path

import joblib
import pandas as pd
import plotly.express as px
import streamlit as st
from sqlalchemy import text

# Make the project root importable when Streamlit is launched from the root folder.
PROJECT_ROOT = Path(__file__).resolve().parent
if PROJECT_ROOT.name == "dashboard":
    PROJECT_ROOT = PROJECT_ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config.database import engine


st.set_page_config(
    page_title="Retail Intelligence",
    page_icon="📊",
    layout="wide",
)


@st.cache_data(ttl=300)
def get_country_names():
    query = """
        SELECT country_name
        FROM retail.dim_country
        ORDER BY country_name
    """
    with engine.connect() as connection:
        df = pd.read_sql(text(query), connection)
    return df["country_name"].tolist()


@st.cache_resource
def load_model(model_path):
    return joblib.load(model_path)


@st.cache_data
def load_sales_data(data_path):
    return pd.read_csv(data_path, parse_dates=["Date"])


st.title("📊 Retail Intelligence Dashboard")
st.markdown("Retail Sales Analytics & Forecasting")

try:
    # Country selector used by country-aware dashboard sections.
    country_options = ["All Countries"] + get_country_names()
    selected_country = st.sidebar.selectbox(
        "Select Country",
        country_options,
        key="country_filter",
    )
    st.sidebar.caption(
        "Country filtering applies to KPIs, daily sales, products and monthly sales. "
        "Country comparison, customer segmentation and the forecast remain global."
    )

    # ---------------------------------------------------------------------
    # 1. Business overview KPIs
    # ---------------------------------------------------------------------
    st.subheader("Business Overview")

    if selected_country == "All Countries":
        kpi_query = "SELECT * FROM retail.vw_business_kpis"
        with engine.connect() as connection:
            kpis = connection.execute(text(kpi_query)).mappings().first()
    else:
        kpi_query = """
            SELECT
                COALESCE(SUM(f.revenue), 0) AS total_revenue,
                COUNT(DISTINCT f.invoice_no) AS total_orders,
                COUNT(DISTINCT CASE WHEN cu.customer_id <> -1 THEN cu.customer_id END)
                    AS unique_customers,
                COUNT(DISTINCT p.product_key) AS unique_products,
                1 AS total_countries,
                COALESCE(SUM(f.quantity), 0) AS total_quantity_sold,
                COALESCE(AVG(f.revenue), 0) AS average_line_revenue
            FROM retail.fact_sales f
            JOIN retail.dim_country c ON f.country_key = c.country_key
            JOIN retail.dim_customer cu ON f.customer_key = cu.customer_key
            JOIN retail.dim_product p ON f.product_key = p.product_key
            WHERE c.country_name = :country
        """
        with engine.connect() as connection:
            kpis = connection.execute(
                text(kpi_query), {"country": selected_country}
            ).mappings().first()

    if kpis is None:
        st.warning("No sales data available.")
        st.stop()

    st.success(f"Showing data for: {selected_country}")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Revenue", f"£{kpis['total_revenue']:,.2f}")
    col2.metric("Total Orders", f"{kpis['total_orders']:,}")
    col3.metric("Unique Customers", f"{kpis['unique_customers']:,}")
    col4.metric("Unique Products", f"{kpis['unique_products']:,}")

    col5, col6, col7 = st.columns(3)
    col5.metric("Countries", f"{kpis['total_countries']:,}")
    col6.metric("Quantity Sold", f"{kpis['total_quantity_sold']:,}")
    col7.metric("Average Line Revenue", f"£{kpis['average_line_revenue']:,.2f}")
    st.divider()

    # ---------------------------------------------------------------------
    # 2. Daily sales trend
    # ---------------------------------------------------------------------
    st.subheader("Daily Sales Trend")
    daily_query = """
        SELECT d.full_date, SUM(f.revenue) AS total_revenue
        FROM retail.fact_sales f
        JOIN retail.dim_date d ON f.date_key = d.date_key
        JOIN retail.dim_country c ON f.country_key = c.country_key
        WHERE (:country = 'All Countries' OR c.country_name = :country)
        GROUP BY d.full_date
        ORDER BY d.full_date
    """
    with engine.connect() as connection:
        daily_df = pd.read_sql(
            text(daily_query), connection, params={"country": selected_country}
        )

    if daily_df.empty:
        st.info("No daily sales data is available for this country.")
    else:
        daily_df["full_date"] = pd.to_datetime(daily_df["full_date"])
        min_date = daily_df["full_date"].min().date()
        max_date = daily_df["full_date"].max().date()
        selected_dates = st.date_input(
            "Filter sales data",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date,
        )

        if isinstance(selected_dates, (tuple, list)) and len(selected_dates) == 2:
            start_date, end_date = selected_dates
            filtered_daily_df = daily_df[
                (daily_df["full_date"].dt.date >= start_date)
                & (daily_df["full_date"].dt.date <= end_date)
            ]
            st.line_chart(
                filtered_daily_df,
                x="full_date",
                y="total_revenue",
                x_label="Date",
                y_label="Revenue (£)",
            )
        else:
            st.info("Select both a start date and an end date to display the chart.")
    st.divider()

    # ---------------------------------------------------------------------
    # 3. Revenue by country (always global for comparison)
    # ---------------------------------------------------------------------
    st.subheader("Revenue by Country")
    country_performance_query = """
        SELECT country_name, total_revenue, total_orders, unique_customers
        FROM retail.vw_country_performance
        ORDER BY total_revenue DESC
        LIMIT 10
    """
    with engine.connect() as connection:
        country_performance_df = pd.read_sql(
            text(country_performance_query), connection
        )
    if not country_performance_df.empty:
        st.bar_chart(
            country_performance_df,
            x="country_name",
            y="total_revenue",
            x_label="Country",
            y_label="Revenue (£)",
            horizontal=True,
        )
    st.divider()

    # ---------------------------------------------------------------------
    # 4. Top products (filtered by selected country)
    # ---------------------------------------------------------------------
    st.subheader("Top 10 Products by Revenue")
    product_query = """
        SELECT
            p.description,
            SUM(f.revenue) AS total_revenue,
            SUM(f.quantity) AS total_quantity_sold
        FROM retail.fact_sales f
        JOIN retail.dim_product p ON f.product_key = p.product_key
        JOIN retail.dim_country c ON f.country_key = c.country_key
        WHERE (:country = 'All Countries' OR c.country_name = :country)
        GROUP BY p.description
        ORDER BY total_revenue DESC
        LIMIT 10
    """
    with engine.connect() as connection:
        product_df = pd.read_sql(
            text(product_query), connection, params={"country": selected_country}
        )
    if not product_df.empty:
        st.bar_chart(
            product_df,
            x="description",
            y="total_revenue",
            x_label="Product",
            y_label="Revenue (£)",
            horizontal=True,
        )
        with st.expander("View top product data"):
            st.dataframe(product_df, use_container_width=True, hide_index=True)
    else:
        st.info("No product data is available for this selection.")
    st.divider()

    # ---------------------------------------------------------------------
    # 5. Customer segmentation (global RFM view)
    # ---------------------------------------------------------------------
    st.subheader("Customer Segmentation")
    segment_query = """
        SELECT
            customer_segment,
            COUNT(*) AS customer_count,
            SUM(monetary) AS total_revenue,
            AVG(monetary) AS average_spending
        FROM retail.vw_customer_segments
        GROUP BY customer_segment
        ORDER BY customer_count DESC
    """
    with engine.connect() as connection:
        segment_df = pd.read_sql(text(segment_query), connection)

    if not segment_df.empty:
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("#### Customer Distribution")
            st.bar_chart(
                segment_df,
                x="customer_segment",
                y="customer_count",
                horizontal=True,
            )
        with col2:
            st.markdown("#### Revenue by Segment")
            st.bar_chart(
                segment_df,
                x="customer_segment",
                y="total_revenue",
                horizontal=True,
            )
        st.markdown("#### Segment Details")
        st.dataframe(segment_df, use_container_width=True, hide_index=True)
    else:
        st.info("No customer segmentation data is available.")
    st.divider()

    # ---------------------------------------------------------------------
    # 6. Machine learning forecast (historical dataset forecast)
    # ---------------------------------------------------------------------
    st.subheader("🤖 Machine Learning - Sales Forecast")
    model_path = PROJECT_ROOT / "models" / "sales_forecast_model.pkl"
    data_path = PROJECT_ROOT / "data" / "processed" / "daily_sales.csv"

    if not model_path.exists() or not data_path.exists():
        st.warning("The trained model or daily sales CSV could not be found.")
    else:
        model = load_model(str(model_path))
        history_df = load_sales_data(str(data_path))
        history_df = history_df.sort_values("Date").reset_index(drop=True)

        if len(history_df) < 28:
            st.warning("At least 28 days of historical sales are required for forecasting.")
        else:
            last_date = history_df["Date"].iloc[-1]
            next_date = last_date + pd.Timedelta(days=1)
            history = history_df["Daily_Revenue"].tolist()

            four_week_prediction = (
                history[-7] + history[-14] + history[-21] + history[-28]
            ) / 4

            features = {
                "day_of_week": next_date.dayofweek,
                "month": next_date.month,
                "is_saturday": int(next_date.dayofweek == 5),
                "lag_1": history[-1],
                "lag_7": history[-7],
                "lag_14": history[-14],
                "lag_21": history[-21],
                "lag_28": history[-28],
                "rolling_mean_7": sum(history[-7:]) / 7,
                "rolling_mean_28": sum(history[-28:]) / 28,
            }
            input_df = pd.DataFrame([features], columns=model.feature_names_in_)
            raw_prediction = max(0, float(model.predict(input_df)[0]))

            if next_date.dayofweek == 5:
                final_prediction = 0
                prediction_method = "Saturday zero-sales rule"
            else:
                final_prediction = raw_prediction
                prediction_method = "Random Forest"

            st.markdown(f"**Forecast date:** {next_date.strftime('%d %B %Y')}")
            col1, col2, col3 = st.columns(3)
            col1.metric("Predicted Revenue", f"£{final_prediction:,.2f}")
            col2.metric("Random Forest Prediction", f"£{raw_prediction:,.2f}")
            col3.metric("Four-Week Average", f"£{four_week_prediction:,.2f}")
            st.info(f"Prediction method: {prediction_method}")
            st.caption(
                "This is a historical next-day forecast based on the dataset's final date, "
                "not a forecast for today's retail sales. The Saturday rule reflects the "
                "historical dataset pattern."
            )
    st.divider()

    # ---------------------------------------------------------------------
    # 7. Monthly revenue analysis (filtered by selected country)
    # ---------------------------------------------------------------------
    st.subheader("Monthly Revenue Analysis")
    monthly_query = """
        SELECT
            EXTRACT(YEAR FROM d.full_date)::int AS year,
            EXTRACT(MONTH FROM d.full_date)::int AS month,
            TO_CHAR(d.full_date, 'FMMonth') AS month_name,
            SUM(f.revenue) AS total_revenue,
            COUNT(DISTINCT f.invoice_no) AS total_orders,
            SUM(f.quantity) AS total_quantity_sold
        FROM retail.fact_sales f
        JOIN retail.dim_date d ON f.date_key = d.date_key
        JOIN retail.dim_country c ON f.country_key = c.country_key
        WHERE (:country = 'All Countries' OR c.country_name = :country)
        GROUP BY
            EXTRACT(YEAR FROM d.full_date),
            EXTRACT(MONTH FROM d.full_date),
            TO_CHAR(d.full_date, 'FMMonth')
        ORDER BY year, month
    """
    with engine.connect() as connection:
        monthly_df = pd.read_sql(
            text(monthly_query), connection, params={"country": selected_country}
        )

    if not monthly_df.empty:
        # Enforce chronological order before creating the chart.
        monthly_df = monthly_df.sort_values(["year", "month"]).reset_index(drop=True)
        monthly_df["month_label"] = (
            monthly_df["month_name"].str.strip()
            + " "
            + monthly_df["year"].astype(str)
        )

        # Plotly category_orders keeps month labels in calendar order,
        # rather than sorting them alphabetically.
        monthly_fig = px.bar(
            monthly_df,
            x="month_label",
            y="total_revenue",
            category_orders={"month_label": monthly_df["month_label"].tolist()},
            labels={
                "month_label": "Month",
                "total_revenue": "Revenue (£)",
            },
            title="Monthly Revenue",
        )
        monthly_fig.update_layout(xaxis_tickangle=-45)
        st.plotly_chart(monthly_fig, use_container_width=True)

        st.markdown("#### Monthly Sales Details")
        st.dataframe(
            monthly_df.drop(columns=["month_label"]),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No monthly sales data is available for this selection.")

except Exception as error:
    st.error(f"Dashboard error: {error}")
