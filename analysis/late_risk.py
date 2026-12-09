"""Late-delivery risk model.

Two moments are compared:
  * at purchase  - only what is known when the customer pays;
  * at handoff   - adds what is known when the parcel reaches the carrier (how long the seller took,
                   whether it missed the shipping limit, days left before the promised date).
Training uses orders bought in 2017; the test set is every order bought in 2018 (a time split, as in real use).

Run:  python -m analysis.late_risk
"""
import json

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.metrics import average_precision_score, roc_auc_score

from analysis import features as F
from analysis.data import EXPORTS, delivery_orders

SPLIT = "2018-01-01"
HANDOFF = ["days_to_carrier", "shipped_late", "days_left_at_handoff", "slack_at_handoff"]
LABELS = {
    "days_left_at_handoff": "Days left to the promise at handoff", "slack_at_handoff": "Slack vs usual route time at handoff",
    "days_to_carrier": "Days the seller took to ship", "shipped_late": "Seller missed the shipping limit",
    "market_late_rate_30d": "Marketplace late rate, last 30 days", "route_prior_days": "Usual delivery days on the route",
    "promised_days": "Promised days", "promise_slack_days": "Promise minus usual route time", "distance_km": "Distance (km)",
    "customer_state": "Customer state", "seller_state": "Seller state", "route_prior_late_rate": "Route late rate so far",
    "seller_prior_late_rate": "Seller late rate so far", "purchase_month": "Purchase month", "category": "Category",
    "freight_value": "Freight value", "product_value": "Product value", "weight_g": "Weight",
}


def add_handoff_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["days_left_at_handoff"] = (pd.to_datetime(df["estimated_date"]) - df["carrier_at"]).dt.total_seconds() / 86400
    df["slack_at_handoff"] = df["days_left_at_handoff"] - df["route_prior_days"]
    return df


def model() -> HistGradientBoostingClassifier:
    return HistGradientBoostingClassifier(categorical_features="from_dtype", max_iter=400, learning_rate=0.04,
                                          l2_regularization=1.0, random_state=0)


def evaluate(y: np.ndarray, p: np.ndarray, top: float = 0.10) -> dict:
    k = int(len(p) * top)
    idx = np.argsort(-p)[:k]
    caught = y[idx].sum() / y.sum()
    return {"auc": roc_auc_score(y, p), "average_precision": average_precision_score(y, p), "base_rate": y.mean(),
            "top10_share_of_late_caught": caught, "top10_precision": y[idx].mean(), "top10_lift": caught / top}


def run() -> dict:
    df = add_handoff_features(F.build(delivery_orders()))
    y = df["late"].astype(int).to_numpy()
    train, test = (df["purchased_at"] < SPLIT).to_numpy(), (df["purchased_at"] >= SPLIT).to_numpy()
    results, scores = {"train_orders": int(train.sum()), "test_orders": int(test.sum()), "split": SPLIT}, {}
    for name, cols in (("at_purchase", F.NUMERIC + F.CATEGORICAL), ("at_handoff", F.NUMERIC + HANDOFF + F.CATEGORICAL)):
        X = df[cols]
        clf = model().fit(X[train], y[train])
        p = clf.predict_proba(X[test])[:, 1]
        results[name] = evaluate(y[test], p)
        scores[name] = p
        if name == "at_handoff":
            sample = np.random.default_rng(0).choice(np.flatnonzero(test), size=8000, replace=False)
            imp = permutation_importance(clf, X.iloc[sample], y[sample], scoring="roc_auc", n_repeats=5, random_state=0)
            top = pd.Series(imp.importances_mean, index=cols).sort_values(ascending=False).head(8)
            results["drivers"] = [{"feature": LABELS.get(f, f.replace("_", " ")), "auc_drop": round(v, 4)} for f, v in top.items()]
    EXPORTS.mkdir(parents=True, exist_ok=True)
    out = df.loc[test, ["order_id", "purchased_at", "customer_state", "seller_state", "distance_band", "is_late"]].copy()
    out["risk_at_purchase"], out["risk_at_handoff"] = scores["at_purchase"], scores["at_handoff"]
    out["risk_decile_at_handoff"] = pd.qcut(out["risk_at_handoff"].rank(method="first", ascending=False), 10, labels=range(1, 11)).astype(int)
    out.to_csv(EXPORTS / "late_risk_scores.csv", index=False, float_format="%.4f")
    (EXPORTS / "late_risk_metrics.json").write_text(json.dumps(results, indent=2, default=float))
    return results


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, default=float))
