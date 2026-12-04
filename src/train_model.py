import json
import joblib
import pandas as pd

from pathlib import Path
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)


# --------------------------------------------------
# 1. PROJECT PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_PATH = PROJECT_ROOT / "data" / "processed" / "daily_sales.csv"
MODEL_PATH = PROJECT_ROOT / "models" / "sales_forecast_model.pkl"
METADATA_PATH = PROJECT_ROOT / "models" / "sales_forecast_metadata.json"

MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# 2. LOAD AND VALIDATE DATA
# --------------------------------------------------

df = pd.read_csv(DATA_PATH, parse_dates=["Date"])

required_columns = ["Date", "Daily_Revenue"]

if not all(column in df.columns for column in required_columns):
    raise ValueError("Dataset is missing required columns.")

df = df.sort_values("Date").reset_index(drop=True)

if df["Date"].isna().any() or df["Daily_Revenue"].isna().any():
    raise ValueError("Dataset contains missing dates or revenue values.")

if len(df) < 100:
    raise ValueError("Not enough historical data to train the model.")

if df["Date"].duplicated().any():
    raise ValueError("Duplicate dates found in daily sales data.")

if (df["Daily_Revenue"] < 0).any():
    raise ValueError("Negative daily revenue values found.")

print("\nDATASET INFORMATION")
print("-------------------")
print("Total daily records:", len(df))
print("Date range:", df["Date"].min().date(), "to", df["Date"].max().date())


# --------------------------------------------------
# 3. FEATURE ENGINEERING
# --------------------------------------------------

df["day_of_week"] = df["Date"].dt.dayofweek
df["month"] = df["Date"].dt.month

df["is_saturday"] = (
    df["Date"].dt.dayofweek == 5
).astype(int)

# Historical lag features
for lag in [1, 7, 14, 21, 28]:
    df[f"lag_{lag}"] = df["Daily_Revenue"].shift(lag)

# Rolling averages using previous days only
df["rolling_mean_7"] = (
    df["Daily_Revenue"]
    .shift(1)
    .rolling(window=7)
    .mean()
)

df["rolling_mean_28"] = (
    df["Daily_Revenue"]
    .shift(1)
    .rolling(window=28)
    .mean()
)

df = df.dropna().reset_index(drop=True)


# --------------------------------------------------
# 4. DEFINE FEATURES AND TARGET
# --------------------------------------------------

features = [
    "day_of_week",
    "month",
    "is_saturday",
    "lag_1",
    "lag_7",
    "lag_14",
    "lag_21",
    "lag_28",
    "rolling_mean_7",
    "rolling_mean_28"
]

X = df[features]
y = df["Daily_Revenue"]


# --------------------------------------------------
# 5. CHRONOLOGICAL TRAIN-TEST SPLIT
# --------------------------------------------------

split_index = int(len(df) * 0.8)

X_train = X.iloc[:split_index]
X_test = X.iloc[split_index:]

y_train = y.iloc[:split_index]
y_test = y.iloc[split_index:]

if len(X_train) == 0 or len(X_test) == 0:
    raise ValueError("Training or testing dataset is empty.")

print("\nTRAINING INFORMATION")
print("--------------------")
print("Usable records:", len(df))
print("Training records:", len(X_train))
print("Testing records:", len(X_test))


# --------------------------------------------------
# 6. TRAIN RANDOM FOREST
# --------------------------------------------------

model = RandomForestRegressor(
    n_estimators=200,
    max_depth=8,
    random_state=42,
    n_jobs=-1
)

model.fit(X_train, y_train)

rf_predictions = model.predict(X_test)

# Revenue cannot be negative
rf_predictions = rf_predictions.clip(min=0)


# --------------------------------------------------
# 7. VALIDATE SATURDAY ZERO-SALES RULE
# --------------------------------------------------

training_saturdays = y_train[
    X_train["is_saturday"] == 1
]

saturday_rule_supported = (
    len(training_saturdays) > 0
    and (training_saturdays == 0).all()
)

hybrid_predictions = rf_predictions.copy()

test_saturday_mask = X_test["is_saturday"] == 1
test_weekday_mask = ~test_saturday_mask

if saturday_rule_supported:
    hybrid_predictions[test_saturday_mask] = 0

print("\nSATURDAY RULE VALIDATION")
print("------------------------")
print("Training Saturdays:", len(training_saturdays))
print("All training Saturdays had zero revenue:", saturday_rule_supported)

if test_saturday_mask.any():
    actual_test_saturdays = y_test[test_saturday_mask]

    print(
        "Actual test Saturday revenue:",
        f"£{actual_test_saturdays.sum():,.2f}"
    )

    print(
        "Random Forest Saturday MAE:",
        f"£{mean_absolute_error(y_test[test_saturday_mask], rf_predictions[test_saturday_mask]):,.2f}"
    )

    print(
        "Hybrid Saturday MAE:",
        f"£{mean_absolute_error(y_test[test_saturday_mask], hybrid_predictions[test_saturday_mask]):,.2f}"
    )


# --------------------------------------------------
# 8. BASELINE PREDICTIONS
# --------------------------------------------------

yesterday_predictions = X_test["lag_1"].to_numpy()

last_week_predictions = X_test["lag_7"].to_numpy()

four_week_predictions = X_test[
    ["lag_7", "lag_14", "lag_21", "lag_28"]
].mean(axis=1).to_numpy()

# --------------------------------------------------
# 9. EVALUATION FUNCTION
# --------------------------------------------------

def evaluate_model(name, actual, predictions):

    mae = mean_absolute_error(actual, predictions)

    rmse = mean_squared_error(
        actual,
        predictions
    ) ** 0.5

    print(f"{name:<25} MAE: £{mae:,.2f} | RMSE: £{rmse:,.2f}")


# --------------------------------------------------
# 10. OVERALL MODEL EVALUATION
# --------------------------------------------------

print("\nOVERALL MODEL PERFORMANCE")
print("--------------------------")

evaluate_model(
    "Yesterday Baseline",
    y_test,
    yesterday_predictions
)

evaluate_model(
    "Last Week Baseline",
    y_test,
    last_week_predictions
)

evaluate_model(
    "Four-Week Average",
    y_test,
    four_week_predictions
)

evaluate_model(
    "Random Forest",
    y_test,
    rf_predictions
)

evaluate_model(
    "RF + Saturday Rule",
    y_test,
    hybrid_predictions
)

print(
    f"\nRandom Forest R2 Score: {r2_score(y_test, rf_predictions):.4f}"
)


# --------------------------------------------------
# 11. NON-SATURDAY PERFORMANCE
# --------------------------------------------------

if test_weekday_mask.any():

    print("\nNON-SATURDAY PERFORMANCE")
    print("------------------------")

    actual_weekdays = y_test[test_weekday_mask]

    evaluate_model(
        "Yesterday Baseline",
        actual_weekdays,
        yesterday_predictions[test_weekday_mask]
    )

    evaluate_model(
        "Last Week Baseline",
        actual_weekdays,
        last_week_predictions[test_weekday_mask]
    )

    evaluate_model(
        "Four-Week Average",
        actual_weekdays,
        four_week_predictions[test_weekday_mask]
    )

    evaluate_model(
        "Random Forest",
        actual_weekdays,
        rf_predictions[test_weekday_mask]
    )

    evaluate_model(
        "RF + Saturday Rule",
        actual_weekdays,
        hybrid_predictions[test_weekday_mask]
    )


# --------------------------------------------------
# 12. SAVE MODEL
# --------------------------------------------------

joblib.dump(model, MODEL_PATH)

# Store rule validation separately so the dashboard
# can continue loading the normal Random Forest model.

metadata = {
    "model_name": "RandomForestRegressor",
    "saturday_rule_supported": bool(saturday_rule_supported),
    "training_saturday_count": int(len(training_saturdays)),
    "feature_names": features,
    "evaluation_method": "Chronological 80/20 one-step-ahead split",
    "training_records": int(len(X_train)),
    "testing_records": int(len(X_test)),
    "last_training_date": str(df["Date"].iloc[split_index - 1].date())
}

with open(METADATA_PATH, "w", encoding="utf-8") as file:
    json.dump(metadata, file, indent=4)


print("\nMODEL SAVED SUCCESSFULLY")
print("------------------------")
print("Model:", MODEL_PATH)
print("Metadata:", METADATA_PATH)