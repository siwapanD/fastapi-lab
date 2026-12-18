import csv
from pathlib import Path
from statistics import median

from sklearn.ensemble import RandomForestRegressor
from sklearn.feature_extraction import DictVectorizer
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import make_pipeline


DATASET = Path(__file__).parent / "data" / "flight_dataset.csv"


def load_rows():
    with DATASET.open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))

    features = [
        {
            "source": row["Source"],
            "destination": row["Destination"],
            "airline": row["Airline"],
            "stops": int(row["Total_Stops"]),
            "duration_minutes": int(row["Duration_hours"]) * 60 + int(row["Duration_min"]),
        }
        for row in rows
    ]
    prices = [int(row["Price"]) for row in rows]
    return features, prices


def new_model():
    # DictVectorizer converts city and airline names into numeric features.
    return make_pipeline(
        DictVectorizer(),
        RandomForestRegressor(n_estimators=60, max_depth=14, random_state=42),
    )


def train_model():
    features, prices = load_rows()
    return new_model().fit(features, prices)


if __name__ == "__main__":
    features, prices = load_rows()
    # Keep identical feature combinations on the same side of the split.
    groups = [repr(tuple(row.values())) for row in features]
    split = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
    train, test = next(split.split(features, groups=groups))
    model = new_model().fit([features[i] for i in train], [prices[i] for i in train])
    actual = [prices[i] for i in test]
    predicted = model.predict([features[i] for i in test])
    baseline = [median([prices[i] for i in train])] * len(test)
    print(f"Train: {len(train):,} rows | Test: {len(test):,} rows")
    print(f"Model MAE: {mean_absolute_error(actual, predicted):,.0f} INR")
    print(f"Median baseline MAE: {mean_absolute_error(actual, baseline):,.0f} INR")
