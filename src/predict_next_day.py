import json
import joblib
import pandas as pd

from pathlib import Path


# --------------------------------------------------
# 1. PROJECT PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_PATH = PROJECT_ROOT / "data" / "processed" / "daily_sales.csv"
MODEL_PATH = PROJECT_ROOT / "models" / "sales_forecast_model.pkl"
METADATA_PATH = PROJECT_ROOT / "models" / "sales_forecast_metadata.json"


# --------------------------------------------------
# 2. CHECK REQUIRED FILES
# --------------------------------------------------

for file_path in [DATA_PATH, MODEL_PATH, METADATA_PATH]:

    if not file_path.exists():
        raise FileNotFoundError(
            f"Required file not found: {file_path}\n"
            "Run the training script first if the model metadata is missing."
        )


# --------------------------------------------------
# 3. LOAD DATA, MODEL AND METADATA
# --------------------------------------------------

df = pd.read_csv(DATA_PATH, parse_dates=["Date"])

rf_model = joblib.load(MODEL_PATH)

with open(METADATA_PATH, "r", encoding="utf-8") as file:
    metadata = json.load(file)

df = df.sort_values("Date").reset_index(drop=True)

if len(df) < 28:
    raise ValueError("At least 28 days of historical data are required.")

if df["Date"].isna().any() or df["Daily_Revenue"].isna().any():
    raise ValueError("Historical dataset contains missing values.")

if df["Date"].duplicated().any():
    raise ValueError("Duplicate dates found in historical data.")


# --------------------------------------------------
# 4. DETERMINE FORECAST DATE
# --------------------------------------------------

last_date = df["Date"].iloc[-1]

next_date = last_date + pd.Timedelta(days=1)

history = df["Daily_Revenue"].tolist()


# --------------------------------------------------
# 5. CALCULATE FOUR-WEEK BASELINE
# --------------------------------------------------

four_week_prediction = sum([
    history[-7],
    history[-14],
    history[-21],
    history[-28]
]) / 4


# --------------------------------------------------
# 6. PREPARE RANDOM FOREST FEATURES
# --------------------------------------------------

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
    "rolling_mean_28": sum(history[-28:]) / 28
}

feature_names = metadata["feature_names"]

input_df = pd.DataFrame(
    [[features[name] for name in feature_names]],
    columns=feature_names
)


# --------------------------------------------------
# 7. GENERATE RANDOM FOREST PREDICTION
# --------------------------------------------------

raw_rf_prediction = float(
    rf_model.predict(input_df)[0]
)

raw_rf_prediction = max(0, raw_rf_prediction)


# --------------------------------------------------
# 8. APPLY VALIDATED SATURDAY RULE
# --------------------------------------------------

saturday_rule_supported = metadata.get(
    "saturday_rule_supported",
    False
)

if next_date.dayofweek == 5 and saturday_rule_supported:

    final_prediction = 0

    selected_model = "Saturday zero-sales rule"

else:

    final_prediction = raw_rf_prediction

    selected_model = "Random Forest"


# --------------------------------------------------
# 9. DISPLAY FORECAST
# --------------------------------------------------

print("\nRETAIL INTELLIGENCE - SALES FORECAST")
print("------------------------------------")

print("Last historical date:", last_date.date())
print("Forecast date:", next_date.date())

print("\nBASELINE COMPARISON")
print("-------------------")

print(
    f"Four-Week Average: £{four_week_prediction:,.2f}"
)

print(
    f"Raw Random Forest: £{raw_rf_prediction:,.2f}"
)

print("\nSELECTED FORECAST")
print("-----------------")

print(
    f"Predicted revenue: £{final_prediction:,.2f}"
)

print("Selected method:", selected_model)

print(
    "Saturday rule validated during training:",
    saturday_rule_supported
)