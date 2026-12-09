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
               is_late::INT AS is_late, late_cause, coalesce(seller_shipped_late, false)::INT AS seller_shipped_late,
               round(days_to_carrier, 1) AS days_to_carrier,
               CASE distance_band WHEN '0-100 km' THEN 1 WHEN '100-500 km' THEN 2 WHEN '500-1,000 km' THEN 3
                    WHEN '1,000-2,000 km' THEN 4 WHEN '2,000+ km' THEN 5 END AS distance_order,
               CASE WHEN days_vs_promise <= -15 THEN 1 WHEN days_vs_promise <= -8 THEN 2 WHEN days_vs_promise <= -1 THEN 3
                    WHEN days_vs_promise = 0 THEN 4 WHEN days_vs_promise <= 3 THEN 5 WHEN days_vs_promise <= 7 THEN 6
                    WHEN days_vs_promise <= 14 THEN 7 ELSE 8 END AS delay_order,
               CASE WHEN days_vs_promise <= -15 THEN '15+ early' WHEN days_vs_promise <= -8 THEN '8-14 early'
                    WHEN days_vs_promise <= -1 THEN '1-7 early' WHEN days_vs_promise = 0 THEN 'On the day'
                    WHEN days_vs_promise <= 3 THEN '1-3 late' WHEN days_vs_promise <= 7 THEN '4-7 late'
                    WHEN days_vs_promise <= 14 THEN '8-14 late' ELSE '15+ late' END AS delay_band,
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
