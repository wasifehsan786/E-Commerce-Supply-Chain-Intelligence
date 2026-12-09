"""Write the flat files the Tableau Public workbook is built on (data/exports/tableau_*.csv).

Run after `dbt build` and the analysis scripts:  python -m analysis.export_tableau
"""
from analysis.data import EXPORTS, query

REGION = {
    **dict.fromkeys(["AC", "AM", "AP", "PA", "RO", "RR", "TO"], "North"),
    **dict.fromkeys(["AL", "BA", "CE", "MA", "PB", "PE", "PI", "RN", "SE"], "North-east"),
    **dict.fromkeys(["DF", "GO", "MS", "MT"], "Centre-west"),
    **dict.fromkeys(["ES", "MG", "RJ", "SP"], "South-east"),
    **dict.fromkeys(["PR", "RS", "SC"], "South"),
}


def run() -> None:
    EXPORTS.mkdir(parents=True, exist_ok=True)
    orders = query("""
        SELECT order_id, purchase_date, purchase_month, customer_state, seller_state, left(seller_id, 8) AS seller,
               category, distance_km, distance_band, delivery_days, promised_days, days_vs_promise,
               is_late, late_cause, seller_shipped_late, round(days_to_carrier, 1) AS days_to_carrier,
               review_score, product_value, freight_value, payment_type,
               round(customer_lat, 3) AS customer_lat, round(customer_lng, 3) AS customer_lng,
               round(seller_lat, 3) AS seller_lat, round(seller_lng, 3) AS seller_lng
        FROM delivery.delivery_orders
        ORDER BY purchase_date, order_id
    """)
    orders["customer_region"] = orders["customer_state"].map(REGION)
    orders["category"] = orders["category"].str.replace("_", " ")
    orders.to_csv(EXPORTS / "tableau_orders.csv", index=False, float_format="%.2f")
    query("SELECT * FROM delivery.delivery_by_seller").assign(seller_id=lambda d: d["seller_id"].str[:8]) \
        .to_csv(EXPORTS / "tableau_sellers.csv", index=False, float_format="%.4f")
    query("SELECT * FROM delivery.review_by_delay ORDER BY band_order").to_csv(EXPORTS / "tableau_review_by_delay.csv", index=False, float_format="%.4f")
    print("exports:", sorted(p.name for p in EXPORTS.iterdir()))


if __name__ == "__main__":
    run()
