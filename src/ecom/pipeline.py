"""Build the DuckDB warehouse from data/raw and export the analysis marts.

Run from the repository root:
    python -m src.ecom.pipeline
"""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
SQL = ROOT / "sql"
DB = ROOT / "data" / "ecommerce.duckdb"
MARTS = ROOT / "data" / "marts"

SQL_FILES = ["01_staging.sql", "02_star_schema.sql", "03_data_checks.sql", "04_marts.sql"]
EXPORTS = [
    "mart_orders", "mart_kpis", "mart_monthly", "mart_state", "mart_delay_reviews",
    "mart_late_cause", "mart_sellers", "mart_categories", "mart_payments", "data_checks",
]


def build(db_path: Path | str = DB, export: bool = True, raw_dir: Path = RAW) -> duckdb.DuckDBPyConnection:
    """Run the SQL files in order and return the open connection.

    db_path=":memory:" builds in memory (used by the tests).
    """
    if db_path != ":memory:":
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(db_path))
    raw = Path(raw_dir).as_posix()
    for name in SQL_FILES:
        con.execute((SQL / name).read_text(encoding="utf-8").replace("{raw}", raw))
    failed = con.execute(
        "SELECT check_name, affected FROM data_checks WHERE severity = 'error' AND NOT passed"
    ).fetchall()
    if failed:
        raise RuntimeError(f"Data checks failed: {failed}")
    if export:
        MARTS.mkdir(parents=True, exist_ok=True)
        for table in EXPORTS:
            target = (MARTS / table).as_posix()
            if table == "mart_orders":  # the large order-level table is stored as Parquet
                con.execute(f"COPY (SELECT * FROM {table} ORDER BY order_id) TO '{target}.parquet' (FORMAT parquet, COMPRESSION snappy)")
            else:
                con.execute(f"COPY {table} TO '{target}.csv' (HEADER)")
    return con


if __name__ == "__main__":
    con = build()
    print(con.execute("SELECT * FROM data_checks").df().to_string(index=False))
    print(con.execute("SELECT * FROM mart_kpis").df().T.to_string())
