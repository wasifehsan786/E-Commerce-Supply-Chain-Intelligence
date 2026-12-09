"""What do unhappy customers write about? Keyword themes on the Portuguese review comments.

Themes are transparent regular expressions (accents removed), so every match can be checked by eye.
Run:  python -m analysis.review_themes
"""
import re
import unicodedata

import pandas as pd

from analysis.data import EXPORTS, query

THEMES = {
    "Not received yet": r"nao (recebi|chegou|foi entregue|entregaram|recebemos)|ainda nao (recebi|chegou|foi entregue)|nunca chegou|aguardando (o produto|a entrega)",
    "Late or slow": r"atras|demor|prazo|lent[oa]|esperando",
    "Wrong or different item": r"errad|diferente|trocad|outro produto|nao era o|veio outro",
    "Missing items": r"falt|incomplet|so (veio|recebi|chegou) (um|uma|1)|apenas (um|uma|1) ",
    "Damaged or defective": r"defeit|quebrad|danific|amassad|rasgad|nao funciona|estragad",
}


def normalise(text: str) -> str:
    return unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()


def tag(text: str) -> dict[str, bool]:
    t = normalise(text)
    return {theme: re.search(pattern, t) is not None for theme, pattern in THEMES.items()}


def run() -> pd.DataFrame:
    r = query("""
        SELECT r.order_id, r.review_score, r.comment_message, r.created_at, d.delivered_at, d.is_late
        FROM delivery.delivery_orders d JOIN staging.stg_reviews r USING (order_id)
        WHERE r.comment_message IS NOT NULL
    """)
    tags = pd.DataFrame([tag(m) for m in r["comment_message"]], index=r.index)
    r = pd.concat([r, tags], axis=1)
    r["group"] = r["is_late"].map({True: "Late", False: "On time"})
    negative = r[r["review_score"] <= 2]
    shares = negative.groupby("group")[list(THEMES)].mean().T
    shares["negative_reviews_late"] = (negative["group"] == "Late").sum()
    shares["negative_reviews_on_time"] = (negative["group"] == "On time").sum()
    EXPORTS.mkdir(parents=True, exist_ok=True)
    shares.to_csv(EXPORTS / "review_themes.csv", index_label="theme", float_format="%.4f")
    late = r[r["is_late"]]
    before = (late["created_at"] < late["delivered_at"]).mean()
    (EXPORTS / "review_timing.txt").write_text(f"{before:.4f}\n")
    return shares


if __name__ == "__main__":
    print(run().round(3))
