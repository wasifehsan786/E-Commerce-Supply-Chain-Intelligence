import gzip
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.ecom import pipeline  # noqa: E402


@pytest.fixture(scope="session")
def real():
    """Warehouse built in memory from the real raw files."""
    return pipeline.build(":memory:", export=False)


TOY = {
    "olist_orders_dataset.csv": [
        "order_id,customer_id,order_status,order_purchase_timestamp,order_approved_at,order_delivered_carrier_date,order_delivered_customer_date,order_estimated_delivery_date",
        # o1: on time (delivered 2 days before the promise)
        "o1,c1,delivered,2017-03-01 10:00:00,2017-03-01 11:00:00,2017-03-02 09:00:00,2017-03-08 15:00:00,2017-03-10 00:00:00",
        # o2: late, seller handed over after the shipping limit
        "o2,c2,delivered,2017-03-01 10:00:00,2017-03-01 11:00:00,2017-03-09 09:00:00,2017-03-14 15:00:00,2017-03-10 00:00:00",
        # o3: late, seller on time, carrier slow
        "o3,c3,delivered,2017-03-05 10:00:00,2017-03-05 11:00:00,2017-03-06 09:00:00,2017-03-20 15:00:00,2017-03-15 00:00:00",
        # o4: delivered on the promised day, late time of day: counts as on time
        "o4,c1,delivered,2017-04-01 10:00:00,2017-04-01 11:00:00,2017-04-02 09:00:00,2017-04-10 23:00:00,2017-04-10 00:00:00",
        # o5: cancelled, outside delivery metrics
        "o5,c2,canceled,2017-04-02 10:00:00,,,,2017-04-20 00:00:00",
        # o6: outside the analysis window
        "o6,c3,delivered,2016-10-05 10:00:00,2016-10-05 11:00:00,2016-10-06 09:00:00,2016-10-20 15:00:00,2016-10-25 00:00:00",
    ],
    "olist_order_items_dataset.csv": [
        "order_id,order_item_id,product_id,seller_id,shipping_limit_date,price,freight_value",
        "o1,1,p1,s1,2017-03-03 10:00:00,100.00,10.00",
        "o2,1,p1,s2,2017-03-03 10:00:00,50.00,20.00",
        "o2,2,p2,s2,2017-03-03 10:00:00,30.00,5.00",
        "o3,1,p2,s1,2017-03-07 10:00:00,80.00,16.00",
        "o4,1,p1,s1,2017-04-03 10:00:00,40.00,4.00",
        "o5,1,p2,s2,2017-04-04 10:00:00,60.00,6.00",
        "o6,1,p1,s1,2016-10-07 10:00:00,10.00,1.00",
    ],
    "olist_order_payments_dataset.csv": [
        "order_id,payment_sequential,payment_type,payment_installments,payment_value",
        "o1,1,credit_card,3,110.00", "o2,1,boleto,1,105.00", "o3,1,credit_card,2,96.00",
        "o4,1,voucher,1,44.00", "o5,1,credit_card,1,66.00", "o6,1,boleto,1,11.00",
    ],
    "olist_order_reviews_dataset.csv": [
        "review_id,order_id,review_score,review_comment_title,review_comment_message,review_creation_date,review_answer_timestamp",
        "r1,o1,5,,,2017-03-09 00:00:00,2017-03-10 00:00:00",
        "r2,o2,1,,slow,2017-03-15 00:00:00,2017-03-16 00:00:00",
        "r3,o3,2,,,2017-03-21 00:00:00,2017-03-22 00:00:00",
        "r4,o4,4,,,2017-04-11 00:00:00,2017-04-12 00:00:00",
    ],
    "olist_customers_dataset.csv": [
        "customer_id,customer_unique_id,customer_zip_code_prefix,customer_city,customer_state",
        "c1,u1,01000,sao paulo,SP", "c2,u2,57000,maceio,AL", "c3,u3,20000,rio de janeiro,RJ",
    ],
    "olist_sellers_dataset.csv": [
        "seller_id,seller_zip_code_prefix,seller_city,seller_state",
        "s1,01000,sao paulo,SP", "s2,80000,curitiba,PR",
    ],
    "olist_products_dataset.csv": [
        "product_id,product_category_name,product_name_lenght,product_description_lenght,product_photos_qty,product_weight_g,product_length_cm,product_height_cm,product_width_cm",
        "p1,beleza_saude,10,100,1,500,10,10,10", "p2,moveis_decoracao,10,100,1,5000,50,50,50",
    ],
    "product_category_name_translation.csv": [
        "product_category_name,product_category_name_english",
        "beleza_saude,health_beauty", "moveis_decoracao,furniture_decor",
    ],
    "olist_geolocation_dataset.csv": [
        "geolocation_zip_code_prefix,geolocation_lat,geolocation_lng,geolocation_city,geolocation_state",
        "01000,-23.55,-46.63,sao paulo,SP", "01000,-23.56,-46.64,sao paulo,SP", "57000,-9.66,-35.73,maceio,AL",
    ],
}


@pytest.fixture(scope="session")
def toy(tmp_path_factory):
    """Warehouse built from a six-order dataset whose answers were worked out by hand."""
    raw = tmp_path_factory.mktemp("raw")
    for name, rows in TOY.items():
        with gzip.open(raw / f"{name}.gz", "wt", encoding="utf-8") as f:
            f.write("\n".join(rows) + "\n")
    return pipeline.build(":memory:", export=False, raw_dir=raw)
