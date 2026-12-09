"""Delivery performance dashboard for the Olist marketplace (Streamlit).

Run from the repository root:
    streamlit run dashboard/app.py
"""
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
MARTS = ROOT / "data" / "marts"

BG, CARD, TEXT, MUTED, GRID = "#0D1218", "#161D26", "#E7ECF1", "#98A4B3", "#26303D"
ACCENT, BAD, GOOD, NEUTRAL = "#4FB3D9", "#FF6B6B", "#3DDC84", "#5B6878"

STATE_NAMES = {
    "AC": "Acre", "AL": "Alagoas", "AM": "Amazonas", "AP": "Amapá", "BA": "Bahia", "CE": "Ceará",
    "DF": "Distrito Federal", "ES": "Espírito Santo", "GO": "Goiás", "MA": "Maranhão", "MG": "Minas Gerais",
    "MS": "Mato Grosso do Sul", "MT": "Mato Grosso", "PA": "Pará", "PB": "Paraíba", "PE": "Pernambuco",
    "PI": "Piauí", "PR": "Paraná", "RJ": "Rio de Janeiro", "RN": "Rio Grande do Norte", "RO": "Rondônia",
    "RR": "Roraima", "RS": "Rio Grande do Sul", "SC": "Santa Catarina", "SE": "Sergipe", "SP": "São Paulo",
    "TO": "Tocantins",
}

st.set_page_config(page_title="Delivery Performance · Olist", page_icon="📦", layout="wide")

st.markdown(f"""
<style>
.block-container {{padding-top: 1.6rem; padding-bottom: 1rem; max-width: 1400px;}}
div[data-testid="stTabs"] button p {{font-size: 0.95rem;}}
.kpi {{background:{CARD}; border:1px solid {GRID}; border-radius:12px; padding:14px 16px; height:100%;}}
.kpi .label {{color:{MUTED}; font-size:0.72rem; letter-spacing:0.06em; text-transform:uppercase;}}
.kpi .value {{color:{TEXT}; font-size:1.75rem; font-weight:300; line-height:1.25; margin-top:2px;}}
.kpi .sub {{color:{MUTED}; font-size:0.78rem;}}
.kpi .bad {{color:{BAD};}} .kpi .good {{color:{GOOD};}}
.eyebrow {{color:{MUTED}; font-size:0.75rem; letter-spacing:0.08em; font-weight:600;}}
h1 {{margin:0 0 0.2rem 0;}}
</style>""", unsafe_allow_html=True)


# ---------- data ----------
@st.cache_data
def load() -> tuple[pd.DataFrame, pd.DataFrame]:
    orders = pd.read_parquet(MARTS / "mart_orders.parquet")
    orders["purchase_month"] = pd.to_datetime(orders["purchase_month"])
    for col in ("is_delivered", "is_late", "seller_handoff_late"):
        orders[col] = orders[col].astype("boolean").fillna(False).astype(bool)
    states = pd.read_csv(MARTS / "mart_state.csv")[["state", "latitude", "longitude"]]
    return orders, states


orders, state_geo = load()
months = sorted(orders["purchase_month"].unique())
DEFAULTS = {"months": (months[0], months[-1]), "states": [], "categories": []}
for key, value in DEFAULTS.items():
    st.session_state.setdefault(key, value)


def reset() -> None:
    for key, value in DEFAULTS.items():
        st.session_state[key] = value


# ---------- filters ----------
with st.sidebar:
    st.markdown("### Filters")
    st.select_slider("Purchase month", options=months, key="months",
                     format_func=lambda m: pd.Timestamp(m).strftime("%b %Y"))
    st.multiselect("Customer state", sorted(orders["customer_state"].unique()), key="states",
                   format_func=lambda s: f"{s} · {STATE_NAMES.get(s, s)}", placeholder="All states")
    top_categories = orders["category"].value_counts().index.tolist()
    st.multiselect("Product category", top_categories, key="categories",
                   format_func=lambda c: c.replace("_", " "), placeholder="All categories")
    st.button("Reset filters", on_click=reset, use_container_width=True)
    st.caption("Late = delivered after the promised date. Window: Jan 2017 – Aug 2018. "
               "Source: Olist Brazilian e-commerce data.")

lo, hi = st.session_state["months"]
f = orders[(orders["purchase_month"] >= lo) & (orders["purchase_month"] <= hi)]
if st.session_state["states"]:
    f = f[f["customer_state"].isin(st.session_state["states"])]
if st.session_state["categories"]:
    f = f[f["category"].isin(st.session_state["categories"])]
d = f[f["is_delivered"] & f["delivery_days"].notna()]
all_d = orders[orders["is_delivered"] & orders["delivery_days"].notna()]


# ---------- helpers ----------
def pct(x: float, dp: int = 1) -> str:
    return "–" if pd.isna(x) else f"{x:.{dp}%}"


def layout(fig: go.Figure, height: int = 330, title: str | None = None) -> go.Figure:
    fig.update_layout(
        template="plotly_dark", paper_bgcolor=CARD, plot_bgcolor=CARD, height=height,
        margin=dict(l=12, r=12, t=48 if title else 16, b=12), font=dict(color=TEXT, size=12),
        title=dict(text=title, x=0.01, font=dict(size=15)) if title else None,
        showlegend=False, hoverlabel=dict(bgcolor=BG),
    )
    fig.update_xaxes(gridcolor=GRID, zeroline=False, linecolor=GRID)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, linecolor=GRID)
    return fig


def kpi(col, label: str, value: str, sub: str = "", sub_class: str = "") -> None:
    col.markdown(f'<div class="kpi"><div class="label">{label}</div><div class="value">{value}</div>'
                 f'<div class="sub {sub_class}">{sub}</div></div>', unsafe_allow_html=True)


# ---------- header ----------
st.markdown('<div class="eyebrow">OLIST MARKETPLACE · BRAZIL · 2017–2018</div>', unsafe_allow_html=True)
st.title("Delivery performance")

if d.empty:
    st.warning("No delivered orders match these filters.")
    st.stop()

late_rate = d["is_late"].mean()
base_late = all_d["is_late"].mean()
rev_late = d.loc[d["is_late"], "review_score"].mean()
rev_on = d.loc[~d["is_late"], "review_score"].mean()
freight_share = f["freight_value"].sum() / f["product_value"].sum()

c = st.columns(5)
kpi(c[0], "Orders", f"{len(f):,}", f"R$ {f['product_value'].sum() / 1e6:,.2f}M product sales")
diff = late_rate - base_late
kpi(c[1], "Late deliveries", pct(late_rate),
    "same as all orders" if abs(diff) < 0.0005 else f"{diff * 100:+.1f} pts vs all orders",
    "bad" if diff > 0.0005 else ("good" if diff < -0.0005 else ""))
kpi(c[2], "Median delivery", f"{d['delivery_days'].median():.0f} days",
    f"vs {d['promised_days'].mean():.0f} days promised")
kpi(c[3], "Review when late", f"{rev_late:.1f} ★" if pd.notna(rev_late) else "–",
    f"{rev_on:.1f} ★ when on time", "bad")
kpi(c[4], "Freight", pct(freight_share), "on top of product value")
st.write("")

tab_overview, tab_regions, tab_sellers, tab_products = st.tabs(["Overview", "Regions", "Sellers", "Products"])

# ---------- overview ----------
with tab_overview:
    m = (f.groupby("purchase_month")
         .agg(orders=("order_id", "size"))
         .join(d.groupby("purchase_month")["is_late"].mean().rename("late_rate")))
    peak = m["late_rate"].idxmax()
    fig = go.Figure()
    fig.add_bar(x=m.index, y=m["orders"], marker_color=GRID, name="Orders", yaxis="y",
                hovertemplate="%{x|%b %Y}<br>%{y:,} orders<extra></extra>")
    fig.add_scatter(x=m.index, y=m["late_rate"], mode="lines+markers", line=dict(color=BAD, width=3),
                    name="Late rate", yaxis="y2", hovertemplate="%{x|%b %Y}<br>%{y:.1%} late<extra></extra>")
    fig.update_layout(yaxis=dict(title="Orders", showgrid=False),
                      yaxis2=dict(title="Late rate", overlaying="y", side="right", tickformat=".0%", gridcolor=GRID))
    st.plotly_chart(layout(fig, 330, f"Late deliveries peaked at {m.loc[peak, 'late_rate']:.0%} in {peak:%b %Y}"),
                    use_container_width=True)

    left, right = st.columns([3, 2])
    bands = [(-999, -15, "15+ early"), (-14, -8, "8–14 early"), (-7, -1, "1–7 early"), (0, 0, "On the day"),
             (1, 3, "1–3 late"), (4, 7, "4–7 late"), (8, 14, "8–14 late"), (15, 999, "15+ late")]
    rv = d.dropna(subset=["review_score"])
    rows = []
    for a, b, name in bands:
        part = rv[(rv["days_vs_promise"] >= a) & (rv["days_vs_promise"] <= b)]
        rows.append((name, part["review_score"].mean(), len(part), a > 0))
    rb = pd.DataFrame(rows, columns=["band", "review", "orders", "late"])
    fig = go.Figure(go.Bar(x=rb["band"], y=rb["review"], marker_color=[BAD if x else ACCENT for x in rb["late"]],
                           text=rb["review"].map(lambda v: "" if pd.isna(v) else f"{v:.1f}"), textposition="outside",
                           customdata=rb["orders"], hovertemplate="%{x}<br>%{y:.2f} ★ · %{customdata:,} orders<extra></extra>"))
    fig.update_yaxes(range=[0, 5.4], title="Average review")
    left.plotly_chart(layout(fig, 330, "Reviews fall sharply after the promised date"), use_container_width=True)

    late = d[d["is_late"]]
    seller_share = late["seller_handoff_late"].mean() if len(late) else np.nan
    cause = pd.DataFrame({"cause": ["Carrier leg too slow", "Seller shipped late"],
                          "share": [1 - seller_share, seller_share], "color": [BAD, ACCENT]})
    fig = go.Figure(go.Bar(x=cause["share"], y=cause["cause"], orientation="h", marker_color=cause["color"],
                           text=cause["share"].map(pct), textposition="auto",
                           hovertemplate="%{y}: %{x:.1%} of late orders<extra></extra>"))
    fig.update_xaxes(tickformat=".0%", range=[0, 1])
    fig.update_yaxes(autorange="reversed")
    right.plotly_chart(layout(fig, 330, f"{pct(1 - seller_share, 0)} of late orders ran late in transit"),
                       use_container_width=True)

# ---------- regions ----------
with tab_regions:
    s = (d.groupby("customer_state")
         .agg(orders=("order_id", "size"), late_rate=("is_late", "mean"), median_days=("delivery_days", "median"),
              promised=("promised_days", "mean"), review=("review_score", "mean"),
              freight=("freight_value", "sum"), product=("product_value", "sum"))
         .reset_index().rename(columns={"customer_state": "state"}))
    s["freight_share"] = s["freight"] / s["product"]
    s["name"] = s["state"].map(STATE_NAMES)
    s = s.merge(state_geo, on="state", how="left")
    worst = s[s["orders"] >= 100].sort_values("late_rate", ascending=False).head(1)

    left, right = st.columns([1, 1])
    fig = go.Figure(go.Scattergeo(
        lat=s["latitude"], lon=s["longitude"], text=s["state"], mode="markers+text", textposition="middle center",
        textfont=dict(color=BG, size=9), customdata=s[["name", "orders", "late_rate", "median_days"]],
        marker=dict(size=np.sqrt(s["orders"]) / 2.2 + 8, color=s["late_rate"], cmin=0, cmax=0.2,
                    colorscale=[[0, ACCENT], [0.35, "#9AA7B4"], [1, BAD]], line=dict(color=BG, width=1),
                    colorbar=dict(title="Late", tickformat=".0%", len=0.7, thickness=10)),
        hovertemplate="%{customdata[0]}<br>%{customdata[1]:,} orders · %{customdata[2]:.1%} late"
                      "<br>median %{customdata[3]:.0f} days<extra></extra>"))
    fig.update_geos(scope="south america", showcountries=True, countrycolor=GRID, showland=True, landcolor=BG,
                    showocean=False, bgcolor=CARD, lataxis_range=[-34, 6], lonaxis_range=[-75, -33],
                    showframe=False, showcoastlines=False)
    title = (f"{worst.iloc[0]['name']} has the most late deliveries ({pct(worst.iloc[0]['late_rate'], 0)})"
             if len(worst) else "Late rate by customer state")
    left.plotly_chart(layout(fig, 470, title), use_container_width=True)

    bar = s[s["orders"] >= 100].sort_values("late_rate")
    fig = go.Figure(go.Bar(
        x=bar["late_rate"], y=bar["state"], orientation="h",
        marker_color=[BAD if v > 1.5 * base_late else NEUTRAL for v in bar["late_rate"]],
        customdata=bar[["name", "orders", "median_days", "promised"]],
        hovertemplate="%{customdata[0]}<br>%{x:.1%} late · %{customdata[1]:,} orders"
                      "<br>%{customdata[2]:.0f} days actual vs %{customdata[3]:.0f} promised<extra></extra>"))
    fig.add_vline(x=base_late, line_dash="dash", line_color=ACCENT)
    fig.update_xaxes(tickformat=".0%")
    event = right.plotly_chart(layout(fig, 470, "Click a bar to filter the dashboard by state"),
                               use_container_width=True, on_select="rerun", selection_mode="points", key="state_bar")
    picked = [p["y"] for p in (event.selection.points if event and event.selection else [])]
    if picked and picked != st.session_state["states"]:
        st.session_state["states"] = picked
        st.rerun()

    table = s.sort_values("orders", ascending=False)[["state", "name", "orders", "late_rate", "median_days",
                                                      "promised", "freight_share", "review"]]
    st.dataframe(table, hide_index=True, use_container_width=True, column_config={
        "state": "State", "name": "Name", "orders": st.column_config.NumberColumn("Orders", format="%d"),
        "late_rate": st.column_config.ProgressColumn("Late", format="percent", min_value=0, max_value=0.25),
        "median_days": st.column_config.NumberColumn("Median days", format="%.0f"),
        "promised": st.column_config.NumberColumn("Promised days", format="%.0f"),
        "freight_share": st.column_config.NumberColumn("Freight share", format="percent"),
        "review": st.column_config.NumberColumn("Review", format="%.2f ★")})

# ---------- sellers ----------
with tab_sellers:
    min_orders = 30
    sel = (d.groupby(["seller_id", "seller_state"])
           .agg(orders=("order_id", "size"), late_rate=("is_late", "mean"),
                shipped_late=("seller_handoff_late", "mean"), review=("review_score", "mean"),
                sales=("product_value", "sum"))
           .reset_index())
    sel = sel[sel["orders"] >= min_orders]
    watch = sel[sel["late_rate"] >= 2 * base_late].sort_values("orders", ascending=False)

    if sel.empty:
        st.info(f"No seller has {min_orders}+ delivered orders under these filters.")
    else:
        fig = go.Figure()
        ok = sel[sel["late_rate"] < 2 * base_late]
        for part, color in ((ok, NEUTRAL), (watch, BAD)):
            fig.add_scatter(x=part["orders"], y=part["late_rate"], mode="markers",
                            marker=dict(color=color, size=8, opacity=0.8),
                            customdata=part[["seller_id", "seller_state", "shipped_late"]],
                            hovertemplate="Seller %{customdata[0]:.8s}… (%{customdata[1]})<br>%{x:,} orders · "
                                          "%{y:.1%} late<br>shipped late %{customdata[2]:.0%}<extra></extra>")
        fig.add_hline(y=2 * base_late, line_dash="dash", line_color=BAD)
        fig.update_xaxes(type="log", title="Delivered orders (log scale)", tickvals=[30, 50, 100, 200, 500, 1000, 2000])
        fig.update_yaxes(tickformat=".0%", title="Late rate")
        st.plotly_chart(layout(fig, 380, f"{len(watch)} of {len(sel)} sellers are late at least twice the usual rate"),
                        use_container_width=True)
        st.markdown("**Watch list**")
        show = watch.assign(seller=watch["seller_id"].str[:12] + "…")[
            ["seller", "seller_state", "orders", "late_rate", "shipped_late", "review", "sales"]]
        st.dataframe(show, hide_index=True, use_container_width=True, column_config={
            "seller": "Seller", "seller_state": "State", "orders": st.column_config.NumberColumn("Orders", format="%d"),
            "late_rate": st.column_config.ProgressColumn("Late", format="percent", min_value=0, max_value=0.4),
            "shipped_late": st.column_config.NumberColumn("Shipped after limit", format="percent"),
            "review": st.column_config.NumberColumn("Review", format="%.2f ★"),
            "sales": st.column_config.NumberColumn("Sales (R$)", format="compact")})

# ---------- products ----------
with tab_products:
    cat = (f.groupby("category")
           .agg(orders=("order_id", "size"), sales=("product_value", "sum"), freight=("freight_value", "sum"),
                review=("review_score", "mean"))
           .join(d.groupby("category")["is_late"].mean().rename("late_rate")))
    cat["freight_share"] = cat["freight"] / cat["sales"]
    top = cat.sort_values("sales", ascending=False).head(15).sort_values("freight_share")
    top.index = top.index.str.replace("_", " ")
    left, right = st.columns([3, 2])
    hi_f = top["freight_share"].idxmax()
    fig = go.Figure(go.Bar(x=top["freight_share"], y=top.index, orientation="h",
                           marker_color=[BAD if v > freight_share * 1.25 else ACCENT for v in top["freight_share"]],
                           customdata=top[["sales", "late_rate"]],
                           hovertemplate="%{y}<br>freight %{x:.1%} of value<br>R$ %{customdata[0]:,.0f} sales · "
                                         "%{customdata[1]:.1%} late<extra></extra>"))
    fig.add_vline(x=freight_share, line_dash="dash", line_color=MUTED)
    fig.update_xaxes(tickformat=".0%")
    left.plotly_chart(layout(fig, 460, f"Freight costs most for {hi_f} ({pct(top.loc[hi_f, 'freight_share'], 0)})"),
                      use_container_width=True)

    pay = f.dropna(subset=["payment_type"]).groupby("payment_type").agg(orders=("order_id", "size"),
                                                                        inst=("installments", "mean"))
    pay = pay.sort_values("orders")
    pay.index = pay.index.str.replace("_", " ")
    share_card = pay.loc["credit card", "orders"] / pay["orders"].sum() if "credit card" in pay.index else np.nan
    fig = go.Figure(go.Bar(x=pay["orders"], y=pay.index, orientation="h", marker_color=ACCENT,
                           customdata=pay["inst"], text=pay["orders"].map("{:,}".format), textposition="auto",
                           hovertemplate="%{y}<br>%{x:,} orders · %{customdata:.1f} instalments<extra></extra>"))
    right.plotly_chart(layout(fig, 460, f"{pct(share_card, 0)} of orders are paid by credit card"),
                       use_container_width=True)
