"""The model may only use history that existed when an order was placed."""
import pandas as pd

from analysis import features as F


def toy():
    t = pd.Timestamp
    return pd.DataFrame({
        "order_id": ["a", "b", "c", "d"],
        "seller_id": ["s1", "s1", "s1", "s2"],
        "seller_state": ["SP", "SP", "SP", "RJ"],
        "customer_state": ["SP", "SP", "RJ", "SP"],
        "category": ["x", "x", "y", "y"],
        "payment_type": ["credit_card"] * 4,
        "purchased_at": [t("2017-01-01"), t("2017-01-03"), t("2017-01-20"), t("2017-01-21")],
        "delivered_at": [t("2017-01-10"), t("2017-01-25"), t("2017-01-30"), t("2017-01-29")],
        "is_late": [True, False, False, True],
        "seller_shipped_late": [True, False, False, False],
        "same_state": [True, True, False, False],
        "delivery_days": [9, 22, 10, 8],
        "promised_days": [8, 25, 15, 10],
        "distance_km": [10.0, 10.0, 400.0, 400.0],
        "items": [1] * 4, "sellers": [1] * 4, "product_value": [10.0] * 4, "freight_value": [2.0] * 4,
        "weight_g": [100.0] * 4, "volume_cm3": [1000.0] * 4, "installments": [1] * 4,
    })


def test_seller_history_ignores_orders_not_yet_delivered():
    f = F.build(toy()).set_index("order_id")
    # when b was bought (3 Jan) nothing had been delivered yet
    assert f.loc["b", "seller_prior_orders"] == 0
    # when c was bought (20 Jan) only a had been delivered (b arrives 25 Jan)
    assert f.loc["c", "seller_prior_orders"] == 1


def test_seller_late_rate_is_smoothed_towards_the_average():
    f = F.build(toy()).set_index("order_id")
    overall = 0.5
    expected = (1 + 20 * overall) / (1 + 20)   # one late order seen, prior weight 20
    assert abs(f.loc["c", "seller_prior_late_rate"] - expected) < 1e-9


def test_no_future_outcome_columns_are_model_features():
    forbidden = {"is_late", "late", "delivery_days", "delivered_at", "days_vs_promise", "review_score"}
    assert forbidden.isdisjoint(F.NUMERIC + F.CATEGORICAL)
