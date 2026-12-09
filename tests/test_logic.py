"""Business rules checked on a toy dataset with hand-worked answers."""


def one(con, sql):
    return con.execute(sql).fetchone()[0]


def test_late_flag_uses_dates_not_times(toy):
    late = dict(toy.execute("SELECT order_id, is_late FROM fact_order WHERE is_delivered").fetchall())
    assert late == {"o1": False, "o2": True, "o3": True, "o4": False, "o6": False}


def test_days_against_promise(toy):
    days = dict(toy.execute("SELECT order_id, days_vs_promise FROM fact_order WHERE is_delivered").fetchall())
    assert days["o1"] == -2 and days["o2"] == 4 and days["o3"] == 5 and days["o4"] == 0


def test_cancelled_orders_are_not_delivered(toy):
    assert one(toy, "SELECT is_delivered FROM fact_order WHERE order_id = 'o5'") is False


def test_analysis_window_excludes_2016(toy):
    assert one(toy, "SELECT count(*) FROM mart_orders WHERE order_id = 'o6'") == 0
    assert one(toy, "SELECT count(*) FROM mart_orders") == 5


def test_late_rate_and_reviews(toy):
    k = toy.execute("SELECT late_rate, review_late, review_on_time FROM mart_kpis").fetchone()
    assert k[0] == 0.5          # 2 of 4 delivered orders in the window
    assert k[1] == 1.5          # (1 + 2) / 2
    assert k[2] == 4.5          # (5 + 4) / 2


def test_late_cause_split(toy):
    cause = dict(toy.execute("SELECT cause, late_orders FROM mart_late_cause").fetchall())
    assert cause == {"Seller shipped late": 1, "Carrier leg too slow": 1}


def test_no_fan_out_in_order_mart(toy):
    # o2 has two items and one payment: values must not be doubled
    row = toy.execute("SELECT items, product_value, freight_value, payment_value FROM mart_orders WHERE order_id = 'o2'").fetchone()
    assert row == (2, 80, 25, 105)


def test_freight_share(toy):
    assert round(one(toy, "SELECT freight_share FROM mart_kpis"), 4) == round(61 / 360, 4)  # o1-o5: freight 10+25+16+4+6, products 100+80+80+40+60


def test_customer_is_the_person_not_the_order(toy):
    assert one(toy, "SELECT count(*) FROM dim_customer") == 3
    assert one(toy, "SELECT count(DISTINCT customer_key) FROM fact_order WHERE customer_id IN ('c1')") == 1
