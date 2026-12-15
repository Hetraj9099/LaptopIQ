"""Train three price models on the same data and save the lowest-MAE model."""

import json

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.tree import DecisionTreeRegressor

from data_utils import FEATURES, ROOT, load_data


SEED = 42


def split_data(data):
    # Two different listings can have exactly the same input specifications.
    # Keep them together so the model never sees a test configuration in training.
    groups = data.groupby(FEATURES).ngroup()
    train_ids, test_ids = train_test_split(
        groups.unique(), test_size=0.2, random_state=SEED
    )
    return data[groups.isin(train_ids)], data[groups.isin(test_ids)]


def build_model(regressor):
    # Turn text labels into 0/1 columns. Keep numeric specifications unchanged.
    categories = ["brand", "device_category", "cpu_series"]
    encoder = OneHotEncoder(handle_unknown="ignore", sparse_output=False)
    prepare = ColumnTransformer(
        [("categories", encoder, categories)], remainder="passthrough"
    )
    # The pipeline learns categories only when fit() is called on training data.
    return make_pipeline(prepare, regressor)


def train_models(data):
    train, test = split_data(data)
    regressors = {
        "Linear Regression": LinearRegression(),
        "Decision Tree Regressor": DecisionTreeRegressor(random_state=SEED),
        "Random Forest Regressor": RandomForestRegressor(n_estimators=100, random_state=SEED),
    }
    metrics = {}
    predictions = pd.DataFrame({"actual": test["price"]})
    best_name = None

    for name, regressor in regressors.items():
        model = build_model(regressor)
        model.fit(train[FEATURES], train["price"])
        predicted = model.predict(test[FEATURES])
        predictions[name] = predicted
        metrics[name] = {
            "mae": mean_absolute_error(test["price"], predicted),
            "rmse": root_mean_squared_error(test["price"], predicted),
            "r2": r2_score(test["price"], predicted),
        }
        if best_name is None or metrics[name]["mae"] < metrics[best_name]["mae"]:
            best_name = name
            best_model = model

    report = {
        "best_model": best_name,
        "train_rows": len(train),
        "test_rows": len(test),
        "total_rows": len(data),
        "random_state": SEED,
        "features": FEATURES,
        "metrics": metrics,
    }
    # Keep the held-out scores above, then use all listings for the app's model.
    best_model.fit(data[FEATURES], data["price"])
    return best_model, report, predictions


def save_models(model, report, predictions, folder=ROOT / "models"):
    folder.mkdir(exist_ok=True)
    joblib.dump(model, folder / "best_model.joblib", compress=3)
    with open(folder / "report.json", "w", encoding="utf-8") as file:
        json.dump(report, file, indent=2)
    predictions.to_csv(folder / "predictions.csv", index=False)


if __name__ == "__main__":
    model, report, predictions = train_models(load_data())
    save_models(model, report, predictions)
    print("Held-out results (MAE and RMSE in INR)")
    print(pd.DataFrame(report["metrics"]).T.round(4))
    print("Saved", report["best_model"], "to models/best_model.joblib")
