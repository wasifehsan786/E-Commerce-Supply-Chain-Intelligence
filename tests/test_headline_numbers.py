"""Locks the numbers quoted in the README, notebook and dashboards to the real data."""
import pytest


def test_all_hard_checks_pass(real):
    failed = real.execute("SELECT check_name FROM data_checks WHERE severity = 'error' AND NOT passed").fetchall()
    assert failed == []


def test_known_source_flags(real):
    flags = dict(real.execute("SELECT check_name, affected FROM data_checks WHERE severity = 'flag'").fetchall())
    assert flags["carrier handoff not before purchase"] == 166
    assert flags["delivery not before carrier handoff"] == 23
    assert flags["every order has at least one item"] == 775


def test_row_counts_match_raw(real):
    assert real.execute("SELECT count(*) FROM fact_order").fetchone()[0] == 99_441
    assert real.execute("SELECT count(*) FROM fact_order_item").fetchone()[0] == 112_650


def test_headline_kpis(real):
    k = real.execute("SELECT * FROM mart_kpis").df().iloc[0]
    assert k.orders == 98_353
    assert k.delivered_orders == 96_203
    assert k.late_rate == pytest.approx(0.0679, abs=0.0005)
    assert k.median_delivery_days == 10
    assert k.review_late == pytest.approx(2.27, abs=0.01)
    assert k.review_on_time == pytest.approx(4.29, abs=0.01)
    assert k.freight_share == pytest.approx(0.166, abs=0.001)


def test_late_cause_shares(real):
    share = dict(real.execute("SELECT cause, share FROM mart_late_cause").fetchall())
    assert share["Carrier leg too slow"] == pytest.approx(0.723, abs=0.002)


def test_worst_state_is_alagoas(real):
    top = real.execute("SELECT state FROM mart_state WHERE delivered_orders >= 300 ORDER BY late_rate DESC LIMIT 1").fetchone()[0]
    assert top == "AL"
