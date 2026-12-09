"""Promise-date simulation.

A quantile model predicts the 95th percentile of delivery time for each order from what is known at purchase,
and that becomes the promised date. It is trained on 2017 orders and compared with the promise Olist
actually gave on every 2018 order.

Run:  python -m analysis.promise
"""
import json

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from analysis import features as F
from analysis.data import EXPORTS, delivery_orders

SPLIT, QUANTILE = "2018-01-01", 0.95
FEATURES = [c for c in F.NUMERIC if c not in ("promised_days", "promise_slack_days")] + F.CATEGORICAL


def summarise(d: pd.DataFrame) -> pd.Series:
    return pd.Series({
        "orders": len(d),
        "current_promise_days": d["promised_days"].mean(), "model_promise_days": d["model_promise"].mean(),
        "current_late_rate": (d["delivery_days"] > d["promised_days"]).mean(),
        "model_late_rate": (d["delivery_days"] > d["model_promise"]).mean(),
    })


def run() -> dict:
    df = F.build(delivery_orders())
    train, test = df["purchased_at"] < SPLIT, df["purchased_at"] >= SPLIT
    reg = HistGradientBoostingRegressor(loss="quantile", quantile=QUANTILE, categorical_features="from_dtype",
                                        max_iter=300, learning_rate=0.05, random_state=0)
    reg.fit(df.loc[train, FEATURES], df.loc[train, "delivery_days"])
    t = df.loc[test].copy()
    t["model_promise"] = np.ceil(reg.predict(t[FEATURES]))
    t["period"] = np.where(t["purchased_at"] < "2018-04-01", "Jan-Mar 2018 (disrupted)", "Apr-Aug 2018 (normal)")
    overall = summarise(t)
    by_period = t.groupby("period").apply(summarise, include_groups=False)
    by_distance = t.groupby("distance_band").apply(summarise, include_groups=False)
    EXPORTS.mkdir(parents=True, exist_ok=True)
    by_distance.to_csv(EXPORTS / "promise_by_distance.csv", float_format="%.4f")
    by_period.to_csv(EXPORTS / "promise_by_period.csv", float_format="%.4f")
    result = {"quantile": QUANTILE, "overall": overall.to_dict(), "by_period": by_period.to_dict(orient="index")}
    (EXPORTS / "promise_simulation.json").write_text(json.dumps(result, indent=2, default=float))
    return result


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, default=float))
