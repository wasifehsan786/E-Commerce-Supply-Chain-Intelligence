"""Read the dbt marts from the local DuckDB warehouse (build it first: `cd dbt && dbt build --profiles-dir .`)."""
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
WAREHOUSE = ROOT / "data" / "warehouse.duckdb"
EXPORTS = ROOT / "data" / "exports"


def query(sql: str) -> pd.DataFrame:
    with duckdb.connect(str(WAREHOUSE), read_only=True) as con:
        return con.execute(sql).df()


def delivery_orders() -> pd.DataFrame:
    df = query("SELECT * FROM delivery.delivery_orders ORDER BY purchased_at")
    for col in ("is_late", "seller_shipped_late", "same_state", "has_comment"):
        df[col] = df[col].astype("boolean")
    return df
