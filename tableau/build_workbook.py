"""Build tableau/Delivery_Performance.twbx (dark delivery dashboard) from data/exports/tableau_orders.csv.

Writes the workbook XML, a background image with the card layout, and the .hyper extract, then packages them.
Run:  python tableau/build_workbook.py [path-to-data/exports]
"""
import sys
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "exports"   # pass your local folder if different
DATA_LOCAL = ROOT / "data" / "exports"
OUT = ROOT / "tableau" / "Delivery_Performance.twb"
DS = "federated.0ecomdelivery01"
CONN = "textscan.0ecomorders01"

COLUMNS = [  # name, tableau datatype, role, type
    ("order_id", "string", "dimension", "nominal"), ("purchase_date", "date", "dimension", "ordinal"),
    ("purchase_month", "date", "dimension", "ordinal"), ("customer_state", "string", "dimension", "nominal"),
    ("seller_state", "string", "dimension", "nominal"), ("seller", "string", "dimension", "nominal"),
    ("category", "string", "dimension", "nominal"), ("distance_km", "real", "measure", "quantitative"),
    ("distance_band", "string", "dimension", "nominal"), ("delivery_days", "integer", "measure", "quantitative"),
    ("promised_days", "integer", "measure", "quantitative"), ("days_vs_promise", "integer", "measure", "quantitative"),
    ("is_late", "integer", "measure", "quantitative"), ("late_cause", "string", "dimension", "nominal"),
    ("seller_shipped_late", "integer", "measure", "quantitative"), ("days_to_carrier", "real", "measure", "quantitative"),
    ("distance_order", "integer", "dimension", "ordinal"), ("delay_order", "integer", "dimension", "ordinal"),
    ("delay_band", "string", "dimension", "nominal"), ("review_score", "real", "measure", "quantitative"),
    ("product_value", "real", "measure", "quantitative"), ("freight_value", "real", "measure", "quantitative"),
    ("payment_type", "string", "dimension", "nominal"), ("customer_lat", "real", "measure", "quantitative"),
    ("customer_lng", "real", "measure", "quantitative"), ("seller_lat", "real", "measure", "quantitative"),
    ("seller_lng", "real", "measure", "quantitative"), ("customer_region", "string", "dimension", "nominal"),
]

W, H = 1200, 900                     # dashboard size in pixels
BG, CARD, EDGE = "#0b1016", "#131a22", "#1f2a36"
TEXT, MUTED, FAINT = "#e8edf2", "#8b97a6", "#5d6a79"
TEAL, AMBER, SLATE = "#4fb3d9", "#f2a541", "#3a4757"
TIP_HEAD, TIP_BODY, TIP_ACCENT = "#1b2a41", "#5d6a79", "#c2700f"   # tooltips sit on a white panel
BOOK, SEMI = "Tableau Book", "Tableau Semibold"
OVERVIEW, SELLERS = "Delivery Performance", "Seller Detail"
IMG = {"bg_overview": "Image/bg_overview.png", "bg_sellers": "Image/bg_sellers.png",
       "tab_overview_on": "Image/tab_overview_on.png", "tab_overview_off": "Image/tab_overview_off.png",
       "tab_sellers_on": "Image/tab_sellers_on.png", "tab_sellers_off": "Image/tab_sellers_off.png",
       "filters_on": "Image/filters_on.png", "filters_off": "Image/filters_off.png"}
WINDOW_ID = {OVERVIEW: "{6B1F3C2A-9D4E-4F7A-8C21-3E5D7A9B0C11}", SELLERS: "{8E2A4D6B-1C3F-4A5E-9B70-2D4F6A8C0E22}"}

CAPTIONS = {"customer_region": "Region", "distance_band": "Distance", "delay_band": "Delivered vs promise",
            "purchase_date": "Purchase date", "category": "Category", "seller": "Seller", "seller_state": "Seller state"}
ALIASES = {"distance_band": {"0-100 km": "<100", "100-500 km": "100+", "500-1,000 km": "500+",
                             "1,000-2,000 km": "1k+", "2,000+ km": "2k+ km"}}
DIST = ["0-100 km", "100-500 km", "500-1,000 km", "1,000-2,000 km", "2,000+ km"]
DELAY = ["15+ early", "8-14 early", "1-7 early", "On the day", "1-3 late", "4-7 late", "8-14 late", "15+ late"]
REGIONS = ["North", "North-east", "Centre-west", "South-east", "South"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _categories():
    import pandas as pd
    return sorted(pd.read_csv(DATA_LOCAL / "tableau_orders.csv", usecols=["category"])["category"].dropna().unique())


PARAMS = {  # name: (caption, values)
    "pRegion": ("Region", ["All"] + REGIONS),
    "pDistance": ("Route length", ["All"] + DIST),
    "pDelay": ("Delivered vs promise", ["All"] + DELAY),
    "pCategory": ("Category", ["All"] + _categories()),
}
DEFAULT_SELLER = "ad781527"
METRICS = ["Late rate", "Review", "Days"]   # heatmap switch

C17 = "(YEAR([purchase_date]) = 2017 AND MONTH([purchase_date]) <= 8)"
C18 = "(YEAR([purchase_date]) = 2018 AND MONTH([purchase_date]) <= 8)"
P = lambda n: f"[Parameters].[{n}]"
KEEP = {  # which parameter conditions each filter calc applies
    "Calc_Keep": ["pRegion", "pDistance", "pDelay", "pCategory"],
    "Calc_KeepHeat": ["pDelay", "pCategory"],
    "Calc_KeepDelay": ["pRegion", "pDistance", "pCategory"],
}
FIELD_OF = {"pRegion": "customer_region", "pDistance": "distance_band", "pDelay": "delay_band", "pCategory": "category"}

# name: (caption, formula, format, datatype, role)
CALCS = {
    "Calc_Orders": ("Orders", "COUNT([order_id])", "n#,##0"),
    "Calc_LateRate": ("Late rate", "SUM([is_late]) / COUNT([order_id])", "p0.0%"),
    "Calc_ReviewLate": ("Review when late", "AVG(IF [is_late] = 1 THEN [review_score] END)", "n0.0"),
    "Calc_ReviewOnTime": ("Review when on time", "AVG(IF [is_late] = 0 THEN [review_score] END)", "n0.0"),
    "Calc_AvgReview": ("Average review", "AVG([review_score])", "n0.0"),
    "Calc_LateBand": ("Late band", "AVG(IIF([delay_order] > 4, 1, 0))", "n0"),
    "Calc_Transit": ("Late in transit", "SUM(IIF([is_late] = 1 AND [seller_shipped_late] = 0, 1, 0)) / SUM([is_late])", "p0%"),
    "Calc_MedDays": ("Median delivery days", "MEDIAN([delivery_days])", "n0"),
    "Calc_MedPromise": ("Median promised days", "MEDIAN([promised_days])", "n0"),
    # year-on-year: Jan-Aug 2018 against Jan-Aug 2017
    "Calc_dLate": ("Late rate change", f"100 * (SUM(IIF({C18}, [is_late], 0)) / SUM(IIF({C18}, 1, 0)) - SUM(IIF({C17}, [is_late], 0)) / SUM(IIF({C17}, 1, 0)))", ""),
    "Calc_dReview": ("Review change", f"AVG(IF {C18} AND [is_late] = 1 THEN [review_score] END) - AVG(IF {C17} AND [is_late] = 1 THEN [review_score] END)", ""),
    "Calc_dTransit": ("Transit share change", f"100 * (SUM(IIF({C18} AND [is_late] = 1 AND [seller_shipped_late] = 0, 1, 0)) / SUM(IIF({C18}, [is_late], 0)) - SUM(IIF({C17} AND [is_late] = 1 AND [seller_shipped_late] = 0, 1, 0)) / SUM(IIF({C17}, [is_late], 0)))", ""),
    "Calc_dDays": ("Median days change", f"MEDIAN(IF {C18} THEN [delivery_days] END) - MEDIAN(IF {C17} THEN [delivery_days] END)", ""),
    # heatmap metric switch
    "Calc_HeatColour": ("Heatmap colour", "IF COUNT([order_id]) >= 50 THEN CASE [Parameters].[pMetric] "
                        "WHEN 'Late rate' THEN SUM([is_late]) / COUNT([order_id]) WHEN 'Review' THEN 5 - AVG([review_score]) "
                        "WHEN 'Days' THEN MEDIAN([delivery_days]) END END", "n0.00"),
    "Calc_HeatText": ("Heatmap value", "IF COUNT([order_id]) >= 50 THEN CASE [Parameters].[pMetric] "
                      "WHEN 'Late rate' THEN STR(ROUND(100 * SUM([is_late]) / COUNT([order_id]), 1)) + '%' "
                      "WHEN 'Review' THEN STR(ROUND(AVG([review_score]), 1)) + ' ★' "
                      "WHEN 'Days' THEN STR(MEDIAN([delivery_days])) + ' d' END END", ""),
    "Calc_MetricPos": ("Switch position", "MIN(CASE [Calc_MetricOpt] WHEN 'Late rate' THEN 1 WHEN 'Review' THEN 2 WHEN 'Days' THEN 3 END)", "n0"),
    "Calc_MetricSel": ("Switch chosen", "MAX(IIF([Calc_MetricOpt] = [Parameters].[pMetric], 1, 0))", "n0"),
    # monthly comparison
    "Calc_Late18": ("2018", "SUM(IIF(YEAR([purchase_date]) = 2018, [is_late], 0)) / SUM(IIF(YEAR([purchase_date]) = 2018, 1, 0))", "p0.0%"),
    "Calc_Late17": ("2017", "SUM(IIF(YEAR([purchase_date]) = 2017, [is_late], 0)) / SUM(IIF(YEAR([purchase_date]) = 2017, 1, 0))", "p0.0%"),
    # sellers
    "Calc_SellerSel": ("Selected seller", f"MAX(IIF([seller] = {P('pSeller')}, 1, 0))", "n0"),
    "Calc_ShippedLate": ("Shipped after deadline", "SUM([seller_shipped_late]) / COUNT([order_id])", "p0%"),
    "Calc_MarketLate": ("Marketplace late rate", "MIN({ SUM([is_late]) / COUNT([order_id]) })", "p0.0%"),
    "Calc_MarketShipped": ("Marketplace shipped late", "MIN({ SUM([seller_shipped_late]) / COUNT([order_id]) })", "p0%"),
    "Calc_MarketReview": ("Marketplace review", "MIN({ AVG([review_score]) })", "n0.0"),
    "Calc_MarketMonth": ("Marketplace", "AVG({ FIXED DATETRUNC('month', [purchase_date]) : SUM([is_late]) / COUNT([order_id]) })", "p0.0%"),
    "Calc_MarketDist": ("Marketplace", "AVG({ FIXED [distance_band] : SUM([is_late]) / COUNT([order_id]) })", "p0.0%"),
}
UNITS = {"Calc_dLate": " pts", "Calc_dReview": " ★", "Calc_dTransit": " pts", "Calc_dDays": " d"}
for _n in UNITS:
    CALCS[_n] = CALCS[_n][:2] + ("*▲ 0.0;▼ 0.0;0.0" if _n != "Calc_dDays" else "*▲ 0;▼ 0;0",)
STRING_CALCS = {"Calc_HeatText"}   # aggregate calculations that return text
# split each change into "worse" and "better" so they can be coloured differently
WORSE_IF_UP = {"Calc_dLate": True, "Calc_dReview": False, "Calc_dTransit": True, "Calc_dDays": True}
for _n, _up in WORSE_IF_UP.items():
    cap, _, fmt = CALCS[_n]
    CALCS[_n + "Bad"] = (cap + " (worse)", f"IF [{_n}] {'>' if _up else '<'} 0 THEN [{_n}] END", fmt)
    CALCS[_n + "Good"] = (cap + " (better)", f"IF [{_n}] {'<=' if _up else '>='} 0 THEN [{_n}] END", fmt)

DIMS = {  # row-level calculated dimensions: name: (caption, formula, datatype)
    "Calc_Month": ("Month", "LEFT(DATENAME('month', [purchase_date]), 3)", "string"),
    "Calc_SellerLabel": ("Seller", "[seller] + '  ·  ' + [seller_state]", "string"),
    "Calc_Watch": ("Watch list", "{ FIXED [seller] : COUNT([order_id]) } >= 30 AND { FIXED [seller] : SUM([is_late]) / COUNT([order_id]) } >= 0.136", "boolean"),
    "Calc_IsSeller": ("Is selected seller", f"[seller] = {P('pSeller')}", "boolean"),
    "Calc_All": ("All", "'All'", "string"),
    "Calc_MetricOpt": ("Metric option", "CASE [distance_order] WHEN 1 THEN 'Late rate' WHEN 2 THEN 'Review' WHEN 3 THEN 'Days' END", "string"),
    "Calc_MetricOn": ("Metric chosen", "IIF([Calc_MetricOpt] = [Parameters].[pMetric], 'on', 'off')", "string"),
    "Calc_ResetOn": ("Reset (filters on)", "IF {ANY} THEN '↺  Reset' END", "string"),
    "Calc_ResetOff": ("Reset (nothing to clear)", "IF NOT ({ANY}) THEN '↺  Reset' END", "string"),
}
_any = " OR ".join(f"{P(p)} <> 'All'" for p in PARAMS)
for _k in ("Calc_ResetOn", "Calc_ResetOff"):
    DIMS[_k] = (DIMS[_k][0], DIMS[_k][1].replace("{ANY}", _any), "string")
for _k, _ps in KEEP.items():
    cond = " AND ".join(f"({P(p)} = 'All' OR [{FIELD_OF[p]}] = {P(p)})" for p in _ps)
    DIMS[_k] = (_k.replace("Calc_", ""), cond, "boolean")


def col(field):
    return f"[{DS}].[{field}]"


def agg(calc):
    return f"usr:{calc}:qk"


def dim(field, kind="nk"):
    return f"none:{field}:{kind}"




def agg_of(calc):
    return f"usr:{calc}:nk" if calc in STRING_CALCS else f"usr:{calc}:qk"


def calc_column(name):
    cap, formula, fmt = CALCS[name]
    f = f" default-format={quoteattr(fmt)}" if fmt else ""
    if name in STRING_CALCS:
        return (f"<column caption={quoteattr(cap)} datatype='string' name='[{name}]' role='measure' type='nominal'>"
                f"<calculation class='tableau' formula={quoteattr(formula)} /></column>")
    return (f"<column caption={quoteattr(cap)} datatype='real'{f} name='[{name}]' role='measure' type='quantitative'>"
            f"<calculation class='tableau' formula={quoteattr(formula)} /></column>")


def dim_column(name):
    cap, formula, dt = DIMS[name]
    return (f"<column caption={quoteattr(cap)} datatype='{dt}' name='[{name}]' role='dimension' type='nominal'>"
            f"<calculation class='tableau' formula={quoteattr(formula)} /></column>")


def base_column(name):
    dt, role, typ = next((d, r, t) for n, d, r, t in COLUMNS if n == name)
    cap = f" caption={quoteattr(CAPTIONS[name])}" if name in CAPTIONS else ""
    if name in ALIASES:
        al = "".join(f"<alias key={quoteattr(chr(34) + k + chr(34))} value={quoteattr(v)} />" for k, v in ALIASES[name].items())
        return f"<column{cap} datatype='{dt}' name='[{name}]' role='{role}' type='{typ}'><aliases>{al}</aliases></column>"
    return f"<column{cap} datatype='{dt}' name='[{name}]' role='{role}' type='{typ}' />"


def param_column(name):
    if name == "pMetric":
        members = "".join(f"<member value={quoteattr(chr(34) + v + chr(34))} />" for v in METRICS)
        return (f"<column caption='Heatmap metric' datatype='string' name='[pMetric]' param-domain-type='list' role='measure' "
                f"type='nominal' value='&quot;Late rate&quot;'><calculation class='tableau' formula='&quot;Late rate&quot;' />"
                f"<members>{members}</members></column>")
    if name == "pSeller":
        return (f"<column caption='Seller' datatype='string' name='[pSeller]' param-domain-type='any' role='measure' "
                f"type='nominal' value='&quot;{DEFAULT_SELLER}&quot;'><calculation class='tableau' formula='&quot;{DEFAULT_SELLER}&quot;' /></column>")
    cap, values = PARAMS[name]
    members = "".join(f"<member value={quoteattr(chr(34) + v + chr(34))} />" for v in values)
    return (f"<column caption={quoteattr(cap)} datatype='string' name='[{name}]' param-domain-type='list' role='measure' "
            f"type='nominal' value='&quot;All&quot;'><calculation class='tableau' formula='&quot;All&quot;' />"
            f"<members>{members}</members></column>")


ALL_PARAMS = list(PARAMS) + ["pSeller", "pMetric"]


def parameters_datasource():
    return ("\n    <datasource hasconnection='false' inline='true' name='Parameters' version='18.1'><aliases enabled='yes' />"
            + "".join(param_column(p) for p in ALL_PARAMS) + "</datasource>")


def datasource():
    rel_cols = "\n              ".join(
        f"<column datatype='{dt}' name='{n}' ordinal='{i}' />" for i, (n, dt, _, _) in enumerate(COLUMNS))
    columns = "\n      ".join([base_column(n) for n, *_ in COLUMNS] + [calc_column(c) for c in CALCS]
                              + [dim_column(c) for c in DIMS])
    return f"""
    <datasource caption='Delivered orders' inline='true' name='{DS}' version='18.1'>
      <connection class='federated'>
        <named-connections>
          <named-connection caption='tableau_orders' name='{CONN}'>
            <connection class='textscan' directory={quoteattr(DATA_DIR.as_posix())} filename='tableau_orders.csv' password='' server='' />
          </named-connection>
        </named-connections>
        <relation connection='{CONN}' name='tableau_orders.csv' table='[tableau_orders#csv]' type='table'>
          <columns character-set='UTF-8' header='yes' locale='en_US' separator=','>
              {rel_cols}
          </columns>
        </relation>
      </connection>
      <aliases enabled='yes' />
      {columns}
      <extract count='-1' enabled='true' units='records'>
        <connection class='hyper' dbname='Data/Extracts/delivery_orders.hyper' default-settings='yes' schema='Extract' tablename='Extract'>
          <relation name='Extract' table='[Extract].[Extract]' type='table' />
        </connection>
      </extract>
    </datasource>"""


def deps(fields=(), calcs=(), dims=(), extra=""):
    """Columns a worksheet uses. Calculations need their inputs listed too, so pull them in."""
    import re
    fields, calcs, dims = list(fields), list(calcs), list(dims)
    params, referenced = set(), []
    changed = True
    while changed:
        changed = False
        formulas = [CALCS[c][1] for c in calcs] + [DIMS[d][1] for d in dims]
        for f in formulas:
            for ref in re.findall(r"\[([A-Za-z_][A-Za-z0-9_]*)\]", f):
                if ref in CALCS and ref not in calcs:
                    calcs.append(ref); changed = True
                elif ref in DIMS and ref not in dims:
                    dims.append(ref); changed = True
                elif ref in ALL_PARAMS:
                    params.add(ref)
                elif any(ref == n for n, *_ in COLUMNS) and ref not in fields and ref not in referenced:
                    referenced.append(ref)
    lines = ([base_column(f) for f in fields + referenced] + [calc_column(c) for c in calcs]
             + [dim_column(d) for d in dims])
    for f in fields:
        typ = next(t for n, _, _, t in COLUMNS if n == f)
        kind = {"nominal": "nk", "ordinal": "ok", "quantitative": "qk"}[typ]
        lines.append(f"<column-instance column='[{f}]' derivation='None' name='[{dim(f, kind)}]' pivot='key' type='{typ}' />")
    for c in calcs:
        typ = "nominal" if c in STRING_CALCS else "quantitative"
        lines.append(f"<column-instance column='[{c}]' derivation='User' name='[{agg_of(c)}]' pivot='key' type='{typ}' />")
    for d in dims:
        lines.append(f"<column-instance column='[{d}]' derivation='None' name='[{dim(d)}]' pivot='key' type='nominal' />")
    out = (f"<datasource-dependencies datasource='{DS}'>\n            " + "\n            ".join(lines) + extra
           + "\n          </datasource-dependencies>")
    if params:
        out = (f"<datasource-dependencies datasource='Parameters'>" + "".join(param_column(p) for p in ALL_PARAMS if p in params)
               + "</datasource-dependencies>\n          " + out)
    return out, bool(params)


def runs(parts, align=None):
    """parts: (text, colour, size, font) tuples; ('\\n',) breaks the line; text starting with '@' is a field."""
    a = f" fontalignment='{align}'" if align is not None else ""
    out = []
    for p in parts:
        if p == ("\n",):
            out.append(f"<run{a}>Æ&#10;</run>")
            continue
        text, colour, size, font = p
        if text.startswith("@"):
            body = f"&lt;{col(text[1:])}&gt;"
        elif text.startswith("#"):
            body = f"&lt;[Parameters].[{text[1:]}]&gt;"
        else:
            body = escape(text)
        out.append(f"<run{a} fontcolor='{colour}' fontname='{font}' fontsize='{size}'>{body}</run>")
    return "".join(out)


def palette(field, colours, steps=None):
    st = f" num-steps='{steps}'" if steps else ""
    cs = "".join(f"<color>{c}</color>" for c in colours)
    return (f"<encoding attr='color' field='{col(field)}'{st} type='custom-interpolated'>"
            f"<color-palette custom='true' name='' type='ordered-sequential'>{cs}</color-palette></encoding>")


def hide_axis(field, scope, cls=0):
    return (f"<format attr='display' class='{cls}' field='{col(field)}' scope='{scope}' value='false' />"
            f"<format attr='title' class='{cls}' field='{col(field)}' scope='{scope}' value='' />")


def no_title(field, scope):
    return f"<format attr='title' class='0' field='{col(field)}' scope='{scope}' value='' />"


def keep_filter(name):
    lvl = f"[{dim(name)}]"
    return (f"<filter class='categorical' column='{col(dim(name))}'><groupfilter function='member' level='{lvl}' "
            f"member='true' user:ui-domain='database' user:ui-enumeration='inclusive' user:ui-marker='enumerate' /></filter>")


def drop_nulls(field):
    lvl = f"[{dim(field)}]"
    return (f"<filter class='categorical' column='{col(dim(field))}'><groupfilter function='except' "
            f"user:ui-domain='database' user:ui-enumeration='inclusive' user:ui-marker='enumerate'>"
            f"<groupfilter function='level-members' level='{lvl}' />"
            f"<groupfilter function='member' level='{lvl}' member='%null%' /></groupfilter></filter>")


def manual_sort(field, values):
    buckets = "".join(f"<bucket>&quot;{escape(v)}&quot;</bucket>" for v in values)
    return f"<sort class='manual' column='{col(dim(field))}' direction='ASC'><dictionary>{buckets}</dictionary></sort>"


def pane(mark, encodings, *, label=None, tooltip=None, style="", attrs=""):
    lab = f"<customized-label><formatted-text>{runs(label)}</formatted-text></customized-label>" if label else ""
    tip = (f"<customized-tooltip show-buttons='false'><formatted-text>{runs(tooltip)}</formatted-text></customized-tooltip>"
           if tooltip is not None else "")
    return (f"<pane{attrs} selection-relaxation-option='selection-relaxation-allow'><view><breakdown value='auto' /></view>"
            f"<mark class='{mark}' /><encodings>{encodings}</encodings>{tip}{lab}<style>{style}</style></pane>")


def mark_rule(*fmts):
    return "<style-rule element='mark'>" + "".join(f"<format attr='{a}' value='{v}' />" for a, v in fmts) + "</style-rule>"


def worksheet(name, rows, cols, panes, *, fields=(), calcs=(), dims=(), extra_deps="", view="", axis="",
              mark_style="", table_style="", background=None):
    dep, uses_params = deps(fields, calcs, dims, extra_deps)
    ds_list = f"<datasource caption='Delivered orders' name='{DS}' />" + ("<datasource name='Parameters' />" if uses_params else "")
    return f"""
    <worksheet name={quoteattr(name)}>
      <table>
        <view>
          <datasources>{ds_list}</datasources>
          {dep}
          {view}
          <aggregation value='true' />
        </view>
        <style>
          <style-rule element='axis'>
            <format attr='color' value='{MUTED}' />
            <format attr='font-size' value='9' />
            <format attr='tick-color' scope='cols' value='#00000000' />
            <format attr='tick-color' scope='rows' value='#00000000' />
            <format attr='line-visibility' scope='cols' value='off' />
            <format attr='line-visibility' scope='rows' value='off' />
            {axis}
          </style-rule>
          <style-rule element='cell'><format attr='color' value='{TEXT}' /></style-rule>
          <style-rule element='header'>
            <format attr='color' value='{MUTED}' />
            <format attr='font-size' value='9' />
            <format attr='band-color' scope='rows' value='#00000000' />
            <format attr='border-style' data-class='total' value='none' />
          </style-rule>
          <style-rule element='pane'>
            <format attr='band-color' scope='rows' value='#00000000' />
            <format attr='border-style' data-class='total' value='none' />
          </style-rule>
          <style-rule element='table'>
            <format attr='show-null-value-warning' value='false' />
            <format attr='background-color' value='{background or CARD}' />
          </style-rule>
          <style-rule element='worksheet'>
            <format attr='font-family' value='{BOOK}' />
            <format attr='color' value='{TEXT}' />
            <format attr='display-field-labels' scope='rows' value='false' />
            <format attr='display-field-labels' scope='cols' value='false' />
          </style-rule>
          <style-rule element='gridline'>
            <format attr='line-visibility' scope='cols' value='off' />
            <format attr='line-visibility' scope='rows' value='off' />
          </style-rule>
          <style-rule element='zeroline'><format attr='line-visibility' value='off' /></style-rule>
          <style-rule element='table-div'>
            <format attr='line-visibility' scope='rows' value='off' />
            <format attr='line-visibility' scope='cols' value='off' />
          </style-rule>
          <style-rule element='header-div'>
            <format attr='line-visibility' scope='rows' value='off' />
            <format attr='line-visibility' scope='cols' value='off' />
          </style-rule>
          <style-rule element='dropline'><format attr='line-visibility' value='off' /></style-rule>
          {table_style}
          <style-rule element='mark'>{mark_style}</style-rule>
        </style>
        <panes>{''.join(panes)}</panes>
        <rows>{rows}</rows>
        <cols>{cols}</cols>
      </table>
    </worksheet>"""


LABELS_ON = mark_rule(("mark-labels-show", "true"), ("mark-labels-cull", "false"))
LEFT_CELL = ("<style-rule element='cell'><format attr='text-align' value='left' />"
             "<format attr='vertical-align' value='center' /></style-rule>")
CENTER_CELL = ("<style-rule element='cell'><format attr='text-align' value='center' />"
               "<format attr='vertical-align' value='center' /></style-rule>")
MONTH_T = "tmn:purchase_date:qk"
MONTH_DEP = f"\n            <column-instance column='[purchase_date]' derivation='Month-Trunc' name='[{MONTH_T}]' pivot='key' type='quantitative' />"


def tip(*parts):
    return list(parts)


# ---------------------------------------------------------------- overview sheets
def kpi(name, label, main, colour, inline, delta, extra=()):
    calcs = [main, *extra, delta + "Bad", delta + "Good"]
    enc = "".join(f"<text column='{col(agg(c))}' />" for c in calcs)
    text = [(label, MUTED, 9, SEMI), ("\n",), ("@" + agg(main), colour, 22, SEMI), *inline, ("\n",),
            ("@" + agg(delta + "Bad"), AMBER, 9, SEMI), ("@" + agg(delta + "Good"), TEAL, 9, SEMI),
            (UNITS[delta] + " vs Jan–Aug 2017", FAINT, 9, BOOK)]
    return worksheet(name, "", "", [pane("Text", enc, label=text, tooltip=[], style=LABELS_ON + LEFT_CELL)],
                     calcs=calcs, dims=["Calc_Keep"], view=keep_filter("Calc_Keep"))


def spark(name, measure, colour):
    return worksheet(
        name, col(agg(measure)), col(MONTH_T),
        [pane("Area", f"<tooltip column='{col(agg('Calc_Orders'))}' />",
              tooltip=[("@" + MONTH_T, TIP_HEAD, 9, SEMI), ("\n",), ("@" + agg(measure), TIP_ACCENT, 9, SEMI)],
              style=mark_rule(("mark-color", colour), ("mark-transparency", "120"), ("mark-labels-show", "false")))],
        fields=["purchase_date"], calcs=[measure, "Calc_Orders"], dims=["Calc_Keep"], extra_deps=MONTH_DEP,
        view=keep_filter("Calc_Keep"),
        axis=hide_axis(agg(measure), "rows") + hide_axis(MONTH_T, "cols"))


SHEETS = [
    kpi("KPI Late", "LATE DELIVERIES", "Calc_LateRate", AMBER,
        [("   of ", FAINT, 9, BOOK), ("@" + agg("Calc_Orders"), MUTED, 9, SEMI)], "Calc_dLate", ["Calc_Orders"]),
    kpi("KPI Review", "REVIEW WHEN LATE", "Calc_ReviewLate", AMBER,
        [(" ★", AMBER, 13, SEMI), ("   vs ", FAINT, 9, BOOK), ("@" + agg("Calc_ReviewOnTime"), TEAL, 9, SEMI), (" on time", FAINT, 9, BOOK)],
        "Calc_dReview", ["Calc_ReviewOnTime"]),
    kpi("KPI Transit", "LATE IN TRANSIT", "Calc_Transit", AMBER,
        [("   of late orders", FAINT, 9, BOOK)], "Calc_dTransit"),
    kpi("KPI Days", "MEDIAN DELIVERY", "Calc_MedDays", TEAL,
        [(" days", TEAL, 13, SEMI), ("   vs ", FAINT, 9, BOOK), ("@" + agg("Calc_MedPromise"), MUTED, 9, SEMI), (" promised", FAINT, 9, BOOK)],
        "Calc_dDays", ["Calc_MedPromise"]),
    spark("Spark Late", "Calc_LateRate", AMBER),
    spark("Spark Review", "Calc_ReviewLate", AMBER),
    spark("Spark Transit", "Calc_Transit", AMBER),
    spark("Spark Days", "Calc_MedDays", TEAL),
]

HEAT_COLOURS = ["#1c2a37", "#2b3640", "#44443f", "#62523d", "#82613a", "#a36f36", "#c37e33", "#e08f35", "#f2a541"]
SHEETS.append(worksheet(
    "Heatmap", col(dim("customer_region")), col(dim("distance_band")),
    [pane("Square", f"<color column='{col(agg('Calc_HeatColour'))}' /><text column='{col(agg_of('Calc_HeatText'))}' />"
                    f"<tooltip column='{col(agg('Calc_Orders'))}' />",
          tooltip=[("@" + dim("customer_region"), TIP_HEAD, 10, SEMI), (" · ", TIP_BODY, 10, BOOK),
                   ("@" + dim("distance_band"), TIP_HEAD, 10, SEMI), ("\n",), ("#pMetric", TIP_BODY, 10, BOOK), ("  ", TIP_BODY, 10, BOOK),
                   ("@" + agg_of("Calc_HeatText"), TIP_ACCENT, 10, SEMI), (" · ", TIP_BODY, 10, BOOK),
                   ("@" + agg("Calc_Orders"), TIP_HEAD, 10, BOOK), (" orders", TIP_BODY, 10, BOOK),
                   ("\n",), ("Click to filter the page", TIP_BODY, 8, BOOK)],
          style=mark_rule(("mark-labels-show", "true"), ("mark-labels-cull", "false"), ("has-stroke", "true"),
                          ("stroke-color", CARD)) + CENTER_CELL)],
    fields=["customer_region", "distance_band"], calcs=["Calc_HeatColour", "Calc_HeatText", "Calc_Orders"], dims=["Calc_KeepHeat"],
    view=(keep_filter("Calc_KeepHeat") + drop_nulls("distance_band")
          + f"<filter class='quantitative' column='{col(agg('Calc_HeatColour'))}' included-values='non-null' />"
          + manual_sort("customer_region", REGIONS) + manual_sort("distance_band", DIST)),
    mark_style=palette(agg("Calc_HeatColour"), HEAT_COLOURS),
    table_style=(f"<style-rule element='label'><format attr='color' value='{TEXT}' /><format attr='font-size' value='11' />"
                 f"<format attr='font-weight' value='bold' /></style-rule>"
                 f"<style-rule element='header'><format attr='width' field='{col(dim('customer_region'))}' value='96' /></style-rule>")))

SHEETS.append(worksheet(
    "Reviews", col(dim("delay_band")), col(agg("Calc_AvgReview")),
    [pane("Bar", f"<color column='{col(agg('Calc_LateBand'))}' /><tooltip column='{col(agg('Calc_Orders'))}' />",
          label=[("@" + agg("Calc_AvgReview"), TEXT, 10, SEMI), (" ★", MUTED, 9, BOOK)],
          tooltip=[("@" + dim("delay_band"), TIP_HEAD, 10, SEMI), ("\n",), ("@" + agg("Calc_AvgReview"), TIP_HEAD, 10, SEMI),
                   (" ★ average · ", TIP_BODY, 10, BOOK), ("@" + agg("Calc_Orders"), TIP_HEAD, 10, BOOK), (" orders", TIP_BODY, 10, BOOK),
                   ("\n",), ("Click to filter the page", TIP_BODY, 8, BOOK)],
          style=LABELS_ON)],
    fields=["delay_band"], calcs=["Calc_AvgReview", "Calc_LateBand", "Calc_Orders"], dims=["Calc_KeepDelay"],
    view=keep_filter("Calc_KeepDelay") + drop_nulls("delay_band") + manual_sort("delay_band", DELAY),
    axis=hide_axis(agg("Calc_AvgReview"), "cols"),
    mark_style=palette(agg("Calc_LateBand"), [TEAL, AMBER], steps=2),
    table_style=f"<style-rule element='label'><format attr='color' value='{TEXT}' /><format attr='font-size' value='10' /></style-rule>"))


SHEETS.append(worksheet(  # three-way switch for the heatmap; the chosen option is teal
    "Metric switch", "", col(dim("Calc_MetricOpt")),
    [pane("Text", f"<text column='{col(dim('Calc_MetricOpt'))}' /><lod column='{col(dim('Calc_MetricOn'))}' />"
                  f"<color column='{col(agg('Calc_MetricSel'))}' />",
          label=[("@" + dim("Calc_MetricOpt"), TEXT, 9, SEMI)],
          tooltip=[("Show ", TIP_BODY, 9, BOOK), ("@" + dim("Calc_MetricOpt"), TIP_HEAD, 9, SEMI), (" on the heatmap", TIP_BODY, 9, BOOK)],
          style=LABELS_ON + CENTER_CELL)],
    calcs=["Calc_MetricSel"], dims=["Calc_MetricOpt", "Calc_MetricOn"],
    view=drop_nulls("Calc_MetricOpt") + manual_sort("Calc_MetricOpt", METRICS),
    mark_style=palette(agg("Calc_MetricSel"), [FAINT, TEAL], steps=2),
    table_style=f"<style-rule element='label'><format attr='display' field='{col(dim('Calc_MetricOpt'))}' value='false' /></style-rule>"))


def bar_vs_ticks(name, dim_field, bar, tick, bar_colour, *, dims=(), fields=(), view="", sort="", tooltip_head, keep=None,
                 calcs_extra=(), tick_colour="#d9dee4"):
    """Bars with a white tick for the comparison value, on a synchronised dual axis."""
    a, b = col(agg(bar)), col(agg(tick))
    head = ("@" + dim(dim_field)) if dim_field in DIMS or any(dim_field == n for n, *_ in COLUMNS) else tooltip_head
    tooltip = [(head, TIP_HEAD, 10, SEMI), ("\n",), ("@" + agg(bar), TIP_ACCENT, 10, SEMI), ("  ", TIP_BODY, 10, BOOK),
               (CALCS[bar][0], TIP_BODY, 10, BOOK), ("\n",), ("@" + agg(tick), TIP_HEAD, 10, SEMI), ("  ", TIP_BODY, 10, BOOK),
               (CALCS[tick][0], TIP_BODY, 10, BOOK)]
    enc = f"<tooltip column='{a}' /><tooltip column='{b}' />"
    panes = [
        pane("Automatic", enc, tooltip=tooltip),
        pane("Bar", enc, tooltip=tooltip, attrs=f" id='1' y-axis-name='{a}'",
             style=mark_rule(("mark-color", bar_colour), ("mark-labels-show", "false"), ("size", "0.55"))),
        pane("GanttBar", enc, tooltip=tooltip, attrs=f" id='2' y-axis-name='{b}'",
             style=mark_rule(("mark-color", tick_colour), ("mark-labels-show", "false"), ("size", "1"))),
    ]
    f = list(fields) + ([dim_field] if any(dim_field == n for n, *_ in COLUMNS) else [])
    d = list(dims) + ([dim_field] if dim_field in DIMS else [])
    if keep:
        d.append(keep)
        view = keep_filter(keep) + view
    axis = (no_title(agg(bar), "rows") + hide_axis(agg(tick), "rows")
            + f"<encoding attr='space' class='0' field='{b}' field-type='quantitative' fold='true' scope='rows' synchronized='true' type='space' />"
            + f"<format attr='text-format' field='{a}' value='p0%' />")
    return worksheet(name, f"({a} + {b})", col(dim(dim_field)), panes, fields=f, calcs=[bar, tick, *calcs_extra], dims=d,
                     view=view + sort, axis=axis,
                     table_style=(f"<style-rule element='gridline'><format attr='line-visibility' scope='rows' value='on' />"
                                  f"<format attr='stroke-color' scope='rows' value='{EDGE}' /><format attr='stroke-size' scope='rows' value='1' /></style-rule>"))


SHEETS.append(bar_vs_ticks("Trend", "Calc_Month", "Calc_Late18", "Calc_Late17", TEAL, keep="Calc_Keep",
                           sort=manual_sort("Calc_Month", MONTHS), tooltip_head=""))

SHEETS.append(worksheet(  # shown only while something is filtered; clicking it clears all and hides it again
    "Reset", "", "",
    [pane("Text", f"<text column='{col(dim('Calc_ResetOn'))}' /><lod column='{col(dim('Calc_All'))}' />",
          label=[("@" + dim("Calc_ResetOn"), TEXT, 10, SEMI)],
          tooltip=[("Clear every filter", TIP_HEAD, 9, BOOK)], style=LABELS_ON + CENTER_CELL)],
    dims=["Calc_ResetOn", "Calc_All"], view=drop_nulls("Calc_ResetOn"), background=BG))

# ---------------------------------------------------------------- seller sheets
SHEETS.append(worksheet(
    "Seller list", col(dim("Calc_SellerLabel")), col(agg("Calc_LateRate")),
    [pane("Bar", f"<color column='{col(agg('Calc_SellerSel'))}' /><lod column='{col(dim('seller'))}' />"
                 f"<tooltip column='{col(agg('Calc_Orders'))}' />",
          label=[("@" + agg("Calc_LateRate"), TEXT, 9, SEMI)],
          tooltip=[("Seller ", TIP_BODY, 10, BOOK), ("@" + dim("seller"), TIP_HEAD, 10, SEMI), ("\n",),
                   ("@" + agg("Calc_LateRate"), TIP_ACCENT, 10, SEMI), (" late · ", TIP_BODY, 10, BOOK),
                   ("@" + agg("Calc_Orders"), TIP_HEAD, 10, BOOK), (" orders", TIP_BODY, 10, BOOK), ("\n",),
                   ("Click to open this seller", TIP_BODY, 8, BOOK)],
          style=LABELS_ON)],
    fields=["seller"], calcs=["Calc_LateRate", "Calc_SellerSel", "Calc_Orders"], dims=["Calc_SellerLabel", "Calc_Watch"],
    view=(keep_filter("Calc_Watch")
          + f"<sort class='computed' column='{col(dim('Calc_SellerLabel'))}' direction='DESC' using='{col(agg('Calc_LateRate'))}' />"),
    axis=hide_axis(agg("Calc_LateRate"), "cols"),
    mark_style=palette(agg("Calc_SellerSel"), [SLATE, AMBER], steps=2),
    table_style=f"<style-rule element='label'><format attr='color' value='{TEXT}' /><format attr='font-size' value='9' /></style-rule>"))

SHEETS.append(worksheet(
    "Seller profile", "", "",
    [pane("Text", "".join(f"<text column='{col(agg(c))}' />" for c in
                          ["Calc_Orders", "Calc_LateRate", "Calc_MarketLate", "Calc_ShippedLate", "Calc_MarketShipped",
                           "Calc_AvgReview", "Calc_MarketReview"]) + f"<text column='{col(dim('Calc_SellerLabel'))}' />",
          label=[("SELLER", MUTED, 9, SEMI), ("\n",), ("@" + dim("Calc_SellerLabel"), TEXT, 15, SEMI), ("\n",),
                 ("@" + agg("Calc_LateRate"), AMBER, 15, SEMI), (" late    ", MUTED, 9, BOOK),
                 ("@" + agg("Calc_ShippedLate"), AMBER, 15, SEMI), (" shipped after deadline", MUTED, 9, BOOK), ("\n",),
                 ("@" + agg("Calc_AvgReview"), TEXT, 15, SEMI), (" ★ review    ", MUTED, 9, BOOK),
                 ("@" + agg("Calc_Orders"), TEXT, 15, SEMI), (" orders", MUTED, 9, BOOK), ("\n",),
                 ("Marketplace  ", FAINT, 9, BOOK), ("@" + agg("Calc_MarketLate"), MUTED, 9, SEMI), (" late · ", FAINT, 9, BOOK),
                 ("@" + agg("Calc_MarketShipped"), MUTED, 9, SEMI), (" shipped after deadline · ", FAINT, 9, BOOK),
                 ("@" + agg("Calc_MarketReview"), MUTED, 9, SEMI), (" ★", FAINT, 9, BOOK)],
          tooltip=[], style=LABELS_ON + LEFT_CELL)],
    calcs=["Calc_Orders", "Calc_LateRate", "Calc_MarketLate", "Calc_ShippedLate", "Calc_MarketShipped", "Calc_AvgReview",
           "Calc_MarketReview"], dims=["Calc_SellerLabel", "Calc_IsSeller"], view=keep_filter("Calc_IsSeller")))

SHEETS.append(bar_vs_ticks("Seller months", "Calc_Month", "Calc_LateRate", "Calc_MarketMonth", AMBER, keep="Calc_IsSeller",
                           sort=manual_sort("Calc_Month", MONTHS), tooltip_head=""))
SHEETS.append(bar_vs_ticks("Seller routes", "distance_band", "Calc_LateRate", "Calc_MarketDist", AMBER, keep="Calc_IsSeller",
                           view=drop_nulls("distance_band"), sort=manual_sort("distance_band", DIST), tooltip_head=""))


# ---------------------------------------------------------------- images
M, GAP = 24, 16
KPI_Y, KPI_H = 92, 128
KPI_W = (W - 2 * M - 3 * GAP) // 4
R2_Y, R2_H = KPI_Y + KPI_H + GAP, 316
R3_Y = R2_Y + R2_H + GAP
R3_H = H - 44 - R3_Y
OV_CARDS = ([(M + i * (KPI_W + GAP), KPI_Y, KPI_W, KPI_H) for i in range(4)]
            + [(M, R2_Y, 600, R2_H), (M + 600 + GAP, R2_Y, W - 2 * M - 600 - GAP, R2_H), (M, R3_Y, W - 2 * M, R3_H)])
LIST_W = 380
SD_CARDS = [(M, KPI_Y, LIST_W, H - 44 - KPI_Y),
            (M + LIST_W + GAP, KPI_Y, W - 2 * M - LIST_W - GAP, 150)]
_rx = M + LIST_W + GAP
_rw = W - M - _rx
_ry = KPI_Y + 150 + GAP
_rh = (H - 44 - _ry - GAP) // 2
SD_CARDS += [(_rx, _ry, _rw, _rh), (_rx, _ry + _rh + GAP, _rw, H - 44 - (_ry + _rh + GAP))]
KPI_ACCENT = [AMBER, AMBER, AMBER, TEAL]


def _rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def _icon(draw, kind, cx, cy, colour, s):
    """Simple line icons, 22 px, drawn at scale s."""
    from math import cos, pi, sin
    c, w, r = _rgb(colour), 2 * s, 10 * s
    if kind == "clock":
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=c, width=w)
        draw.line([cx, cy, cx, cy - 6 * s], fill=c, width=w)
        draw.line([cx, cy, cx + 5 * s, cy + 2 * s], fill=c, width=w)
    elif kind == "star":
        pts = []
        for k in range(10):
            ang = -pi / 2 + k * pi / 5
            rr = r if k % 2 == 0 else r * 0.45
            pts.append((cx + rr * cos(ang), cy + rr * sin(ang)))
        draw.polygon(pts, outline=c, width=w)
    elif kind == "truck":
        draw.rounded_rectangle([cx - 11 * s, cy - 7 * s, cx + 3 * s, cy + 4 * s], radius=2 * s, outline=c, width=w)
        draw.line([cx + 3 * s, cy - 3 * s, cx + 8 * s, cy - 3 * s, cx + 11 * s, cy + 1 * s, cx + 11 * s, cy + 4 * s, cx + 3 * s, cy + 4 * s],
                  fill=c, width=w, joint="curve")
        for wx in (cx - 6 * s, cx + 6 * s):
            draw.ellipse([wx - 3 * s, cy + 3 * s, wx + 3 * s, cy + 9 * s], outline=c, width=w, fill=_rgb(CARD))
    elif kind == "calendar":
        draw.rounded_rectangle([cx - 10 * s, cy - 8 * s, cx + 10 * s, cy + 10 * s], radius=3 * s, outline=c, width=w)
        draw.line([cx - 10 * s, cy - 2 * s, cx + 10 * s, cy - 2 * s], fill=c, width=w)
        for kx in (cx - 5 * s, cx + 5 * s):
            draw.line([kx, cy - 12 * s, kx, cy - 6 * s], fill=c, width=w)
        draw.rectangle([cx + 2 * s, cy + 3 * s, cx + 6 * s, cy + 7 * s], fill=c)


def draw_cards(path: Path, cards, accents=(), icons=()):
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
    s = 2
    img = Image.new("RGBA", (W * s, H * s), BG)
    for n, (x, y, w, h) in enumerate(cards):
        box = [x * s, y * s, (x + w) * s - 1, (y + h) * s - 1]
        ImageDraw.Draw(img).rounded_rectangle(box, radius=14 * s, fill=CARD, outline=EDGE, width=s)
        if n < len(accents):
            rgb = _rgb(accents[n])
            edge = Image.new("L", img.size, 0)
            ImageDraw.Draw(edge).rounded_rectangle(box, radius=14 * s, outline=255, width=s)
            fade = Image.new("L", img.size, 0)
            ImageDraw.Draw(fade).ellipse([box[2] - 170 * s, box[1] - 90 * s, box[2] + 40 * s, box[1] + 80 * s], fill=230)
            fade = ImageChops.multiply(fade.filter(ImageFilter.GaussianBlur(25 * s)), edge)
            img = Image.composite(Image.new("RGBA", img.size, rgb + (255,)), img, fade)
        if n < len(icons):
            _icon(ImageDraw.Draw(img), icons[n], box[2] - 26 * s, box[1] + 24 * s, accents[n], s)
    img.convert("RGB").save(path, optimize=True)


def draw_button(path: Path, text, active, w, h=28, icon=None):
    from PIL import Image, ImageDraw, ImageFont
    s = 1  # buttons are shown at their real pixel size
    img = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    fill = _rgb("#1c2733") if active else _rgb(BG)
    outline = _rgb(TEAL) if active else _rgb(EDGE)
    d.rounded_rectangle([0, 0, w * s - 1, h * s - 1], radius=h * s // 2, fill=fill + (255,), outline=outline + (255,), width=s)
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 11 * s)
    except OSError:
        font = ImageFont.load_default()
    colour = _rgb(TEXT) if active else _rgb(MUTED)
    tw = d.textlength(text, font=font)
    x0 = (w * s - tw) / 2 + (7 * s if icon else 0)
    if icon == "funnel":
        fx, fy = x0 - 16 * s, h * s / 2
        d.polygon([(fx - 6 * s, fy - 5 * s), (fx + 6 * s, fy - 5 * s), (fx + 1.5 * s, fy + 1 * s), (fx + 1.5 * s, fy + 5 * s),
                   (fx - 1.5 * s, fy + 6 * s), (fx - 1.5 * s, fy + 1 * s)], fill=colour + (255,))
    d.text((x0, h * s / 2), text, font=font, fill=colour + (255,), anchor="lm")
    img.save(path)


def draw_images(folder: Path):
    folder.mkdir(parents=True, exist_ok=True)
    draw_cards(folder / "bg_overview.png", OV_CARDS, KPI_ACCENT, ["clock", "star", "truck", "calendar"])
    draw_cards(folder / "bg_sellers.png", SD_CARDS)
    draw_button(folder / "tab_overview_on.png", "Overview", True, 96)
    draw_button(folder / "tab_overview_off.png", "Overview", False, 96)
    draw_button(folder / "tab_sellers_on.png", "Sellers", True, 96)
    draw_button(folder / "tab_sellers_off.png", "Sellers", False, 96)
    draw_button(folder / "filters_on.png", "Filters", True, 96, icon="funnel")
    draw_button(folder / "filters_off.png", "Filters", False, 96, icon="funnel")


# ---------------------------------------------------------------- dashboards
def u(px, total):
    return round(px / total * 100000)


NONE = ("<zone-style><format attr='background-color' value='#00000000' /><format attr='border-color' value='#000000' />"
        "<format attr='border-style' value='none' /><format attr='border-width' value='0' /><format attr='margin' value='0' /></zone-style>")


class Layout:
    def __init__(self, start):
        self.ids = iter(range(start, start + 400))
        self.text_ids = []
        self.zones = []
        self.phone = []        # (id, height px) in phone order

    def box(self, x, y, w, h):
        return f"h='{u(h, H)}' w='{u(w, W)}' x='{u(x, W)}' y='{u(y, H)}'"

    def sheet(self, name, x, y, w, h, phone_h=None):
        zid = next(self.ids)
        self.zones.append(f"<zone {self.box(x, y, w, h)} id='{zid}' name={quoteattr(name)} show-title='false'>{NONE}</zone>")
        if phone_h:
            self.phone.append(("sheet", zid, phone_h, name))
        return zid

    def text(self, x, y, w, h, parts, align=0, phone_h=None):
        zid = next(self.ids)
        self.text_ids.append(zid)
        body = f"<formatted-text>{runs(parts, align)}</formatted-text>"
        self.zones.append(f"<zone forceUpdate='true' {self.box(x, y, w, h)} id='{zid}' type-v2='text'>{body}{NONE}</zone>")
        if phone_h:
            self.phone.append(("text", zid, phone_h, body))
        return zid

    def nav(self, target, image, x, y, w=96, h=28, tooltip=""):
        zid = next(self.ids)
        self.zones.append(
            f"<zone {self.box(x, y, w, h)} id='{zid}' type-v2='dashboard-object'>"
            f"<button action='tabdoc:goto-sheet window-id=&quot;{WINDOW_ID[target]}&quot;'><button-visual-state>"
            f"<image-path>{image}</image-path><tooltip-text>{escape(tooltip)}</tooltip-text></button-visual-state></button>{NONE}</zone>")
        return zid

    def toggle(self, window, target_zone, x, y, w=96, h=28):
        zid = next(self.ids)
        self.zones.append(
            f"<zone {self.box(x, y, w, h)} id='{zid}' type-v2='dashboard-object'><button action='' active-visual-state-index='1'>"
            f"<toggle-action>tabdoc:toggle-button-click-action window-id=&quot;{WINDOW_ID[window]}&quot; zone-id=&quot;{zid}&quot; "
            f"zone-ids=[{target_zone}]</toggle-action>"
            f"<button-visual-state><image-path>{IMG['filters_on']}</image-path><tooltip-text>Hide filters</tooltip-text></button-visual-state>"
            f"<button-visual-state><image-path>{IMG['filters_off']}</image-path><tooltip-text>Show filters</tooltip-text></button-visual-state>"
            f"</button>{NONE}</zone>")
        return zid


def header(L, title, sub, active):
    L.text(M, 14, 640, 76, [(title, TEXT, 20, SEMI), ("\n",), (sub, MUTED, 10, BOOK)], phone_h=70)
    L.nav(OVERVIEW, IMG["tab_overview_on" if active == OVERVIEW else "tab_overview_off"], 752, 30, tooltip="Go to the overview")
    L.nav(SELLERS, IMG["tab_sellers_on" if active == SELLERS else "tab_sellers_off"], 856, 30, tooltip="Go to seller detail")


def card_title(L, card, parts, legend=None, phone_h=40, legend_w=140):
    x, y, w, h = card
    L.text(x + 18, y + 14, w - 36 - (legend_w if legend else 0), 26, parts, phone_h=phone_h)
    if legend:
        L.text(x + w - 18 - legend_w, y + 16, legend_w, 22, legend, align=2)


def footer(L, text):
    L.text(M, H - 36, W - 2 * M, 24, [(text, FAINT, 8, BOOK)])
    L.phone.append(("text", L.text_ids[-1], 40,
                    f"<formatted-text>{runs([('Source: Olist (CC BY-NC-SA 4.0)  ·  Wasif Ehsan', FAINT, 8, BOOK)])}</formatted-text>"))


def overview():
    L = Layout(100)
    header(L, "Delivery Performance", "Olist · Brazil · Jan 2017 – Aug 2018", OVERVIEW)
    reset = L.sheet("Reset", 1072, 30, 104, 28)
    for n, (k, s) in enumerate(zip(["KPI Late", "KPI Review", "KPI Transit", "KPI Days"],
                                   ["Spark Late", "Spark Review", "Spark Transit", "Spark Days"])):
        x, y, w, h = OV_CARDS[n]
        L.sheet(k, x + 12, y + 4, w - 50, 92, phone_h=104)
        L.sheet(s, x + 8, y + 96, w - 16, h - 100, phone_h=40)
    legend_bars = [("■ ", TEAL, 10, BOOK), ("on time   ", MUTED, 9, BOOK), ("■ ", AMBER, 10, BOOK), ("late", MUTED, 9, BOOK)]
    legend_ticks = [("■ ", TEAL, 10, BOOK), ("2018   ", MUTED, 9, BOOK), ("▬ ", "#d9dee4", 10, BOOK), ("2017", MUTED, 9, BOOK)]
    for card, name, title, legend, ph in [
        (OV_CARDS[4], "Heatmap", None, None, 300),
        (OV_CARDS[5], "Reviews", "A late order costs about two stars", legend_bars, 300),
        (OV_CARDS[6], "Trend", "2018 ran later than 2017", legend_ticks, 260),
    ]:
        x, y, w, h = card
        if name == "Heatmap":
            L.text(x + 18, y + 14, w - 36 - 250, 26, [("#pMetric", TEXT, 12, SEMI), (" by region and distance", TEXT, 12, SEMI)],
                   phone_h=40)
            L.sheet("Metric switch", x + w - 250, y + 10, 236, 30, phone_h=34)
        else:
            card_title(L, card, [(title, TEXT, 12, SEMI)], legend)
        if legend:
            L.phone.append(("text", L.text_ids[-1], 24, None))
        L.sheet(name, x + 10, y + 46, w - 20, h - 56, phone_h=ph)
    footer(L, "Click a cell or bar to filter  ·  Late = delivered after the promised date  ·  "
              "Source: Olist (CC BY-NC-SA 4.0)  ·  Wasif Ehsan")
    # filter panel last, so it floats above everything; hidden until the button is pressed
    px, py, pw = 900, 64, 276
    ctrl_ids = []
    inner = []
    ids = L.ids
    yy = py + 12
    for p in ["pRegion", "pDistance", "pDelay", "pCategory"]:
        tid, cid = next(ids), next(ids)
        L.text_ids.append(tid)
        inner.append(f"<zone forceUpdate='true' {L.box(px + 14, yy, pw - 28, 20)} hidden-by-user='true' id='{tid}' type-v2='text'>"
                     f"<formatted-text>{runs([(PARAMS[p][0].upper(), MUTED, 8, SEMI)])}</formatted-text>{NONE}</zone>")
        inner.append(f"<zone {L.box(px + 14, yy + 20, pw - 28, 30)} hidden-by-user='true' id='{cid}' mode='compact' "
                     f"param='[Parameters].[{p}]' show-title='false' type-v2='paramctrl'>{NONE}</zone>")
        ctrl_ids.append(cid)
        yy += 58
    panel_h = yy - py + 8
    pid = next(ids)
    panel_style = (f"<zone-style><format attr='background-color' value='#1a2330' /><format attr='border-color' value='{EDGE}' />"
                   f"<format attr='border-style' value='solid' /><format attr='border-width' value='1' /><format attr='margin' value='0' />"
                   f"<format attr='padding' value='4' /></zone-style>")
    L.zones.append(f"<zone {L.box(px, py, pw, panel_h)} hidden-by-user='true' id='{pid}' param='vert' type-v2='layout-flow'>"
                   + "".join(inner) + panel_style + "</zone>")
    L.toggle(OVERVIEW, pid, 960, 30)
    # the filter button sits left of Reset; tabs move left to make room
    return L, reset, ctrl_ids


def sellers():
    L = Layout(600)
    header(L, "Seller Detail", "30+ orders and 2× the usual late rate", SELLERS)
    lx, ly, lw, lh = SD_CARDS[0]
    card_title(L, SD_CARDS[0], [("Watch list · late rate", TEXT, 12, SEMI)])
    L.sheet("Seller list", lx + 8, ly + 46, lw - 16, lh - 54, phone_h=420)
    x, y, w, h = SD_CARDS[1]
    L.sheet("Seller profile", x + 14, y + 4, w - 28, h - 8, phone_h=180)
    legend = [("■ ", AMBER, 10, BOOK), ("seller   ", MUTED, 9, BOOK), ("▬ ", "#d9dee4", 10, BOOK), ("marketplace", MUTED, 9, BOOK)]
    for card, name, title in [(SD_CARDS[2], "Seller months", "Late rate by purchase month"),
                              (SD_CARDS[3], "Seller routes", "Late rate by route length")]:
        x, y, w, h = card
        card_title(L, card, [(title, TEXT, 12, SEMI)], legend, legend_w=200)
        L.phone.append(("text", L.text_ids[-1], 24, None))
        L.sheet(name, x + 10, y + 46, w - 20, h - 56, phone_h=250)
    footer(L, "Click a seller to open it  ·  Seller codes are anonymised in the public data  ·  Source: Olist (CC BY-NC-SA 4.0)  ·  Wasif Ehsan")
    return L


def phone_layout(L):
    """Single column for phones: every zone stacked, fixed heights, vertical scrolling."""
    pid = next(L.ids)
    out, y = [], 0
    total = sum(h for _, _, h, _ in L.phone) + 20
    for kind, zid, h, extra in L.phone:
        if kind == "sheet":
            out.append(f"<zone fixed-size='{h}' h='{round(h / total * 100000)}' id='{zid}' is-fixed='true' name={quoteattr(extra)} "
                       f"show-title='false' w='96000' x='2000' y='{round(y / total * 100000)}'>{NONE}</zone>")
        else:
            if extra:
                body = extra
            else:
                body = next(z for z in L.zones if f"id='{zid}' type-v2='text'" in z)
                body = body[body.index("<formatted-text>"):body.index("</formatted-text>") + len("</formatted-text>")]
            out.append(f"<zone fixed-size='{h}' forceUpdate='true' h='{round(h / total * 100000)}' id='{zid}' is-fixed='true' "
                       f"type-v2='text' w='96000' x='2000' y='{round(y / total * 100000)}'>{body}{NONE}</zone>")
        y += h
    return (f"<devicelayouts><devicelayout name='Phone'>"
            f"<size maxheight='{total}' minheight='{total}' sizing-mode='vscroll' />"
            f"<zones><zone h='100000' id='{pid}' type-v2='layout-basic' w='100000' x='0' y='0'>"
            f"<zone h='100000' id='{pid + 1}' param='vert' type-v2='layout-flow' w='100000' x='0' y='0'>"
            + "".join(out) + "</zone></zone></zones></devicelayout></devicelayouts>")


def dashboard_xml(name, L, bg):
    valign = "".join(f"<format attr='vertical-align' id='dash-text_{t}' value='top' />" for t in L.text_ids)
    phone = phone_layout(L)
    return f"""
    <dashboard name='{name}'>
      <style>
        <style-rule element='table'><format attr='background-color' value='{CARD}' /></style-rule>
        <style-rule element='dash-text'>{valign}</style-rule>
      </style>
      <size maxheight='{H}' maxwidth='{W}' minheight='{H}' minwidth='{W}' sizing-mode='fixed' />
      <datasources><datasource caption='Delivered orders' name='{DS}' /><datasource name='Parameters' /></datasources>
      <zones>
        <zone h='100000' id='{L.text_ids[0] - 90}' type-v2='layout-basic' w='100000' x='0' y='0'>
          <zone h='100000' id='{L.text_ids[0] - 89}' is-scaled='1' param='{bg}' type-v2='bitmap' w='100000' x='0' y='0'>{NONE}</zone>
        </zone>
        {''.join(L.zones)}
      </zones>
      {phone}
    </dashboard>"""


OV_LAYOUT, RESET_ZONE, CTRL_IDS = overview()
SD_LAYOUT = sellers()


def dashboards():
    return ("<dashboards>" + dashboard_xml(OVERVIEW, OV_LAYOUT, IMG["bg_overview"])
            + dashboard_xml(SELLERS, SD_LAYOUT, IMG["bg_sellers"]) + "\n  </dashboards>")


def uuid_hex(name):
    import uuid
    return uuid.uuid5(uuid.NAMESPACE_URL, "ecom-tableau/" + name).hex.upper()


def param_action(caption, dashboard, sheet, field, param, clear="assign-fixed-value", clear_value="All"):
    cv = f"s:LROOT:{clear_value}" if clear == "assign-fixed-value" else "s:LROOT:"
    return f"""
    <edit-parameter-action caption={quoteattr(caption)} name='[Action_{uuid_hex(caption)}]'>
      <activation type='on-select' />
      <source dashboard={quoteattr(dashboard)} type='sheet' worksheet={quoteattr(sheet)} />
      <agg-type type='attr' />
      <clear-option type='{clear}' value='{cv}' />
      <params>
        <param name='source-field' value='{col(field)}' />
        <param name='target-parameter' value='[Parameters].[{param}]' />
      </params>
    </edit-parameter-action>"""


def actions():
    out = [
        param_action("Heatmap sets region", OVERVIEW, "Heatmap", dim("customer_region"), "pRegion"),
        param_action("Heatmap sets route length", OVERVIEW, "Heatmap", dim("distance_band"), "pDistance"),
        param_action("Reviews set delivery timing", OVERVIEW, "Reviews", dim("delay_band"), "pDelay"),
        param_action("Seller list sets seller", SELLERS, "Seller list", dim("seller"), "pSeller", clear="do-nothing"),
        param_action("Switch heatmap metric", OVERVIEW, "Metric switch", dim("Calc_MetricOpt"), "pMetric", clear="do-nothing"),
    ]
    for p in ["pRegion", "pDistance", "pDelay", "pCategory"]:
        out.append(param_action(f"Reset {PARAMS[p][0].lower()}", OVERVIEW, "Reset", dim("Calc_All"), p))
    return "<actions>" + "".join(out) + "\n  </actions>"


CARDS = ("<cards><edge name='left'><strip size='160'><card type='pages' /><card type='filters' /><card type='marks' /></strip></edge>"
         "<edge name='top'><strip size='2147483647'><card type='columns' /></strip><strip size='2147483647'><card type='rows' /></strip>"
         "<strip size='30'><card type='title' /></strip></edge></cards>")


def sheet_names():
    return [s.split("<worksheet name=")[1].split(">")[0].strip("'\"") for s in SHEETS]


FIT_WIDTH = {"Seller list"}


def windows():
    w = [f"<window class='worksheet' hidden='true' name={quoteattr(n)}>{CARDS}</window>" for n in sheet_names()]
    for dash in (OVERVIEW, SELLERS):
        vps = "".join(f"<viewpoint name={quoteattr(n)}><zoom type='{'fit-width' if n in FIT_WIDTH else 'entire-view'}' /></viewpoint>"
                      for n in sheet_names())
        maxi = " maximized='true'" if dash == OVERVIEW else ""
        w.append(f"<window class='dashboard'{maxi} name='{dash}'><viewpoints>{vps}</viewpoints><active id='-1' />"
                 f"<simple-id uuid='{WINDOW_ID[dash]}' /></window>")
    return "<windows source-height='30'>" + "".join(w) + "</windows>"


def build_hyper(path: Path) -> None:
    """Write the Tableau extract (.hyper) from the CSV export, so the workbook works in Tableau Public."""
    import pandas as pd
    from tableauhyperapi import (Connection, CreateMode, HyperProcess, Inserter, SqlType, TableDefinition,
                                 TableName, Telemetry)
    types = {"string": SqlType.text(), "date": SqlType.date(), "real": SqlType.double(), "integer": SqlType.big_int()}
    df = pd.read_csv(DATA_LOCAL / "tableau_orders.csv", dtype={n: "string" for n, dt, _, _ in COLUMNS if dt == "string"})
    for n, dt, _, _ in COLUMNS:
        if dt == "date":
            df[n] = pd.to_datetime(df[n]).dt.date
        elif dt == "integer":
            df[n] = df[n].astype("Int64")
    table = TableDefinition(TableName("Extract", "Extract"), [TableDefinition.Column(n, types[dt]) for n, dt, _, _ in COLUMNS])
    path.parent.mkdir(parents=True, exist_ok=True)
    with HyperProcess(Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU) as hyper:
        with Connection(hyper.endpoint, str(path), CreateMode.CREATE_AND_REPLACE) as con:
            con.catalog.create_schema("Extract")
            con.catalog.create_table(table)
            rows = [[None if pd.isna(v) else v for v in r] for r in df[[n for n, *_ in COLUMNS]].itertuples(index=False)]
            with Inserter(con, table) as ins:
                ins.add_rows(rows)
                ins.execute()


def package(twb: Path) -> Path:
    """Bundle workbook, images and extract as a packaged workbook (.twbx) for Tableau Public."""
    import tempfile
    import zipfile
    tmp = Path(tempfile.mkdtemp())
    build_hyper(tmp / "delivery_orders.hyper")
    draw_images(tmp / "Image")
    out = twb.with_suffix(".twbx")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(twb, twb.name)
        for png in sorted((tmp / "Image").glob("*.png")):
            z.write(png, f"Image/{png.name}")
        z.write(tmp / "delivery_orders.hyper", "Data/Extracts/delivery_orders.hyper")
    return out


MANIFEST = "  <document-format-change-manifest>\n    <BasicButtonObject />\n    <CollapsiblePane />\n    <NavigationAction />\n    <ParameterAction />\n    <ParameterActionClearSelection />\n    <ParameterDefaultValues />\n    <WindowsPersistSimpleIdentifiers />\n    <WorksheetBackgroundTransparency />\n    <ZoneBackgroundTransparency />\n    <ZoneFriendlyName />\n    <ZoneVisibilityControl />\n  </document-format-change-manifest>\n"


def build():
    doc = f"""<?xml version='1.0' encoding='utf-8' ?>
<workbook source-build='2025.1.0 (20251.25.0520.1641)' source-platform='win' version='18.1' xmlns:user='http://www.tableausoftware.com/xml/user'>
{MANIFEST}  <preferences>
    <preference name='ui.encoding.shelf.height' value='24' />
    <preference name='ui.shelf.height' value='26' />
  </preferences>
  <datasources>{parameters_datasource()}{datasource()}
  </datasources>
  {actions()}
  <worksheets>{''.join(SHEETS)}
  </worksheets>
  {dashboards()}
  {windows()}
</workbook>
"""
    OUT.write_text(doc, encoding="utf-8")
    import xml.dom.minidom
    xml.dom.minidom.parseString(OUT.read_bytes())  # fails loudly if the XML is malformed
    print("written", package(OUT))


if __name__ == "__main__":
    build()
