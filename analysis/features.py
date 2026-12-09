"""Features for the late-delivery model, using only what was known when the order was placed.

Every history feature (seller, route, marketplace) is built from orders that had already been
*delivered* before the new order's purchase time, so no future outcome leaks into training.
"""
import numpy as np
import pandas as pd

CATEGORICAL = ["customer_state", "seller_state", "category", "payment_type"]
NUMERIC = [
    "distance_km", "same_state", "items", "sellers", "product_value", "freight_value", "weight_g", "volume_cm3",
    "promised_days", "installments", "purchase_month", "purchase_dow", "purchase_hour",
    "seller_prior_orders", "seller_prior_late_rate", "seller_prior_shipped_late_rate",
    "route_prior_orders", "route_prior_late_rate", "route_prior_days", "promise_slack_days",
    "market_late_rate_30d",
]


def _history(df: pd.DataFrame, key: str, prefix: str, outcomes: dict[str, str], prior_weight: float = 20.0) -> pd.DataFrame:
    """Expanding mean of outcomes per key, as known at each order's purchase time (smoothed towards the overall mean)."""
    done = df.dropna(subset=["delivered_at"]).sort_values("delivered_at")
    out = done[[key, "delivered_at"]].copy()
    grp = done.groupby(key)
    out[f"{prefix}_orders"] = grp.cumcount() + 1
    for name, col in outcomes.items():
        out[f"_{name}_sum"] = grp[col].cumsum()
    events = out.sort_values("delivered_at")
    left = df[["order_id", key, "purchased_at"]].sort_values("purchased_at")
    merged = pd.merge_asof(left, events, left_on="purchased_at", right_on="delivered_at", by=key,
                           direction="backward", allow_exact_matches=False)
    n = merged[f"{prefix}_orders"].fillna(0)
    result = pd.DataFrame({"order_id": merged["order_id"], f"{prefix}_orders": n})
    for name, col in outcomes.items():
        overall = df[col].astype(float).mean()
        s = merged[f"_{name}_sum"].fillna(0)
        result[f"{prefix}_{name}"] = (s + prior_weight * overall) / (n + prior_weight)
    return result


def build(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["late"] = df["is_late"].astype(float)
    df["shipped_late"] = df["seller_shipped_late"].astype(float).fillna(0)
    df["route"] = df["seller_state"].astype(str) + ">" + df["customer_state"].astype(str)
    df["same_state"] = df["same_state"].astype(float)
    df["purchase_month"] = df["purchased_at"].dt.month
    df["purchase_dow"] = df["purchased_at"].dt.dayofweek
    df["purchase_hour"] = df["purchased_at"].dt.hour

    seller = _history(df, "seller_id", "seller_prior", {"late_rate": "late", "shipped_late_rate": "shipped_late"})
    route = _history(df, "route", "route_prior", {"late_rate": "late", "days": "delivery_days"})
    df = df.merge(seller, on="order_id", how="left").merge(route, on="order_id", how="left")
    df["promise_slack_days"] = df["promised_days"] - df["route_prior_days"]

    # marketplace late rate over deliveries completed in the 30 days before purchase
    done = df.dropna(subset=["delivered_at"]).set_index("delivered_at").sort_index()["late"]
    roll = done.rolling("30D").mean().rename("market_late_rate_30d").reset_index()
    roll = roll.groupby("delivered_at", as_index=False).last()
    df = pd.merge_asof(df.sort_values("purchased_at"), roll, left_on="purchased_at", right_on="delivered_at",
                       direction="backward", allow_exact_matches=False, suffixes=("", "_r")).drop(columns="delivered_at_r")
    df["market_late_rate_30d"] = df["market_late_rate_30d"].fillna(df["late"].mean())

    for c in CATEGORICAL:
        df[c] = df[c].astype("category")
    return df.sort_values("purchased_at").reset_index(drop=True)
