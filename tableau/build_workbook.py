"""Write tableau/Delivery_Performance.twb from data/exports/tableau_orders.csv.

The workbook is a starting point for Tableau Public: open it, check the layout, then File > Save to Tableau Public.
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

BG, CARD, TEXT, MUTED, GRID = "#0d1218", "#161d26", "#e7ecf1", "#98a4b3", "#26303d"
ACCENT, ALERT, NEUTRAL, MID = "#4fb3d9", "#f2a541", "#5b6878", "#8a97ab"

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
CAPTIONS = {"customer_state": "Customer state", "customer_region": "Region", "distance_band": "Distance",
            "delay_band": "Days against promise", "category": "Category", "late_cause": "Late cause",
            "seller": "Seller", "purchase_date": "Purchase date"}

FLAGS = {  # string calculations used for colour: name -> (caption, formula, {value: colour})
    "Flag_Delay": ("Delivery timing", "IF [delay_order] > 4 THEN 'Late' ELSE 'On time or early' END",
                   {"Late": ALERT, "On time or early": ACCENT}),
    "Flag_Route": ("Route length", "IF [distance_order] >= 4 THEN 'Over 1,000 km' ELSE 'Under 1,000 km' END",
                   {"Over 1,000 km": ALERT, "Under 1,000 km": ACCENT}),
    "Flag_Seller": ("Seller status", "IF SUM([is_late]) / COUNT([order_id]) >= 0.136 THEN 'Late at least twice the usual rate' ELSE 'Other sellers' END",
                    {"Late at least twice the usual rate": ALERT, "Other sellers": NEUTRAL}),
    "Flag_State": ("State late rate", "IF SUM([is_late]) / COUNT([order_id]) >= 0.10 THEN '10% or more late' ELSEIF SUM([is_late]) / COUNT([order_id]) >= 0.07 THEN '7-10% late' ELSE 'Under 7% late' END",
                   {"10% or more late": ALERT, "7-10% late": MID, "Under 7% late": ACCENT}),
}
AGG_FLAGS = {"Flag_Seller", "Flag_State"}

CALCS = {  # internal name: (caption, formula, format)
    "Calc_Orders": ("Orders", "COUNT([order_id])", "n#,##0"),
    "Calc_LateRate": ("Late rate", "SUM([is_late]) / COUNT([order_id])", "p0.0%"),
    "Calc_ReviewLate": ("Review when late", "AVG(IF [is_late] = 1 THEN [review_score] END)", "n0.0"),
    "Calc_ReviewOnTime": ("Review when on time", "AVG(IF [is_late] = 0 THEN [review_score] END)", "n0.0"),
    "Calc_AvgReview": ("Average review", "AVG([review_score])", "n0.0"),
    "Calc_FreightShare": ("Freight share", "SUM([freight_value]) / SUM([product_value])", "p0.0%"),
    "Calc_ShippedLate": ("Shipped after limit", "SUM([seller_shipped_late]) / COUNT([order_id])", "p0%"),
    "Calc_SellerOrders": ("Seller orders", "{ FIXED [seller] : COUNT([order_id]) }", "n#,##0"),
    "Calc_WeekEarly": ("Arrived a week early", "SUM(IIF([days_vs_promise] <= -7, 1, 0)) / COUNT([order_id])", "p0%"),
}


def col(field):            # fully qualified column reference
    return f"[{DS}].[{field}]"


def ci_agg(calc):          # aggregate calculation used as a measure
    return f"usr:{calc}:qk"


def ci_dim(field, kind="nk"):
    return f"none:{field}:{kind}"


def column_defs():
    out = []
    for name, dt, role, typ in COLUMNS:
        cap = f" caption={quoteattr(CAPTIONS[name])}" if name in CAPTIONS else ""
        sem = {"customer_lat": " semantic-role='[Geographical].[Latitude]'", "customer_lng": " semantic-role='[Geographical].[Longitude]'"}.get(name, "")
        out.append(f"<column{cap} datatype='{dt}' name='[{name}]' role='{role}' type='{typ}'{sem} />")
    for name, (cap, formula, fmt) in CALCS.items():
        role, typ, dt = ("measure", "quantitative", "real")
        if name == "Calc_SellerOrders":
            dt = "integer"
        out.append(f"<column caption={quoteattr(cap)} datatype='{dt}' default-format={quoteattr(fmt)} name='[{name}]' role='{role}' type='{typ}'>"
                   f"<calculation class='tableau' formula={quoteattr(formula)} /></column>")
    for name, (cap, formula, _) in FLAGS.items():
        out.append(f"<column caption={quoteattr(cap)} datatype='string' name='[{name}]' role='dimension' type='nominal'>"
                   f"<calculation class='tableau' formula={quoteattr(formula)} /></column>")
    return "\n        ".join(out)


def flag_ref(name):
    return f"{'usr' if name in AGG_FLAGS else 'none'}:{name}:nk"


def palettes():
    rules = []
    for name, (_, _, colours) in FLAGS.items():
        maps = "".join(f"<map to='{c}'><bucket>&quot;{escape(v)}&quot;</bucket></map>" for v, c in colours.items())
        rules.append(f"<encoding attr='color' field='[{flag_ref(name)}]' type='palette'>{maps}</encoding>")
    return "<style><style-rule element='mark'>" + "".join(rules) + "</style-rule></style>"


def datasource():
    rel_cols = "\n              ".join(
        f"<column datatype='{dt}' name='{n}' ordinal='{i}' />" for i, (n, dt, _, _) in enumerate(COLUMNS))
    directory = DATA_DIR.as_posix()
    return f"""
    <datasource caption='Delivered orders' inline='true' name='{DS}' version='18.1'>
      <connection class='federated'>
        <named-connections>
          <named-connection caption='tableau_orders' name='{CONN}'>
            <connection class='textscan' directory={quoteattr(directory)} filename='tableau_orders.csv' password='' server='' />
          </named-connection>
        </named-connections>
        <relation connection='{CONN}' name='tableau_orders.csv' table='[tableau_orders#csv]' type='table'>
          <columns character-set='UTF-8' header='yes' locale='en_US' separator=','>
              {rel_cols}
          </columns>
        </relation>
      </connection>
      <aliases enabled='yes' />
        {column_defs()}
      <extract count='-1' enabled='true' units='records'>
        <connection class='hyper' dbname='Data/Extracts/delivery_orders.hyper' default-settings='yes' schema='Extract' tablename='Extract'>
          <relation name='Extract' table='[Extract].[Extract]' type='table' />
        </connection>
      </extract>
      {palettes()}
    </datasource>"""


def deps(fields, calcs, extra_instances="", flags=()):
    lines = []
    for f in flags:
        cap, formula, _ = FLAGS[f]
        lines.append(f"<column caption={quoteattr(cap)} datatype='string' name='[{f}]' role='dimension' type='nominal'>"
                     f"<calculation class='tableau' formula={quoteattr(formula)} /></column>")
        lines.append(f"<column-instance column='[{f}]' derivation='{'User' if f in AGG_FLAGS else 'None'}' name='[{flag_ref(f)}]' pivot='key' type='nominal' />")
    for name, dt, role, typ in COLUMNS:
        if name in fields:
            cap = f" caption={quoteattr(CAPTIONS[name])}" if name in CAPTIONS else ""
            sem = {"customer_lat": " semantic-role='[Geographical].[Latitude]'", "customer_lng": " semantic-role='[Geographical].[Longitude]'"}.get(name, "")
            lines.append(f"<column{cap} datatype='{dt}' name='[{name}]' role='{role}' type='{typ}'{sem} />")
    for c in calcs:
        cap, formula, fmt = CALCS[c]
        dt = "integer" if c == "Calc_SellerOrders" else "real"
        lines.append(f"<column caption={quoteattr(cap)} datatype='{dt}' default-format={quoteattr(fmt)} name='[{c}]' role='measure' type='quantitative'>"
                     f"<calculation class='tableau' formula={quoteattr(formula)} /></column>")
    for f in fields:
        typ = dict((n, t) for n, _, _, t in COLUMNS)[f]
        kind = {"nominal": "nk", "ordinal": "ok", "quantitative": "qk"}[typ]
        lines.append(f"<column-instance column='[{f}]' derivation='None' name='[{ci_dim(f, kind)}]' pivot='key' type='{typ}' />")
    for c in calcs:
        lines.append(f"<column-instance column='[{c}]' derivation='User' name='[{ci_agg(c)}]' pivot='key' type='quantitative' />")
    return f"<datasource-dependencies datasource='{DS}'>\n            " + "\n            ".join(lines) + extra_instances + "\n          </datasource-dependencies>"


def ref(instance):
    """A field reference inside formatted text (labels, tooltips)."""
    return f"<![CDATA[<{col(instance)}>]]>"


def runs(parts):
    """parts: list of (text_or_field, colour, size, bold); ('\n',) is a line break; fields start with '@'."""
    out = []
    for p in parts:
        if p == ("\n",):
            out.append("<run>Æ&#10;</run>")
            continue
        text, colour, size, bold = p
        body = ref(text[1:]) if text.startswith("@") else escape(text)
        out.append(f"<run bold='{str(bold).lower()}' fontcolor='{colour}' fontname='Tableau Book' fontsize='{size}'>{body}</run>")
    return "".join(out)


def worksheet(name, title, fields, calcs, rows, cols, mark, encodings="", extra_view="", style="", extra_instances="",
              flags=(), tooltip=None, label=None, mark_size=None):
    t = (f"<layout-options><title><formatted-text>{runs([(title, TEXT, 12, True)])}</formatted-text></title></layout-options>"
         if title else "")
    tip = f"<customized-tooltip><formatted-text>{runs(tooltip)}</formatted-text></customized-tooltip>" if tooltip else ""
    lab = f"<customized-label><formatted-text>{runs(label)}</formatted-text></customized-label>" if label else ""
    return f"""
    <worksheet name={quoteattr(name)}>
      {t}
      <table>
        <view>
          <datasources>
            <datasource caption='Delivered orders' name='{DS}' />
          </datasources>
          {deps(fields, calcs, extra_instances, flags)}
          {extra_view}
          <aggregation value='true' />
        </view>
        <style>
          <style-rule element='table'>
            <format attr='background-color' value='#00000000' />
          </style-rule>
          <style-rule element='worksheet'>
            <format attr='font-family' value='Tableau Book' />
            <format attr='color' value='{TEXT}' />
            <format attr='display-field-labels' scope='rows' value='false' />
            <format attr='display-field-labels' scope='cols' value='false' />
          </style-rule>
          <style-rule element='axis'>
            <format attr='color' value='{MUTED}' />
          </style-rule>
          <style-rule element='header'>
            <format attr='color' value='{MUTED}' />
          </style-rule>
          <style-rule element='label'>
            <format attr='color' value='{TEXT}' />
          </style-rule>
          <style-rule element='gridline'>
            <format attr='line-visibility' value='off' />
          </style-rule>
          <style-rule element='zeroline'>
            <format attr='line-visibility' value='off' />
          </style-rule>
          {style}
        </style>
        <panes>
          <pane selection-relaxation-option='selection-relaxation-allow'>
            <view><breakdown value='auto' /></view>
            <mark class='{mark}' />
            <encodings>{encodings}</encodings>
            {tip}{lab}
            <style>
              <style-rule element='mark'>
                <format attr='mark-color' value='{ACCENT}' />{f"<format attr='size' value='{mark_size}' />" if mark_size else ""}
                <format attr='mark-labels-show' value='{"true" if mark in ("Bar", "Text") else "false"}' />
              </style-rule>
            </style>
          </pane>
        </panes>
        <rows>{rows}</rows>
        <cols>{cols}</cols>
      </table>
    </worksheet>"""


def manual_sort(field, values):
    buckets = "".join(f"<bucket>&quot;{escape(v)}&quot;</bucket>" for v in values)
    return f"<sort class='manual' column='{col(ci_dim(field))}' direction='ASC'><dictionary>{buckets}</dictionary></sort>"


DIST = ["0-100 km", "100-500 km", "500-1,000 km", "1,000-2,000 km", "2,000+ km"]
DELAY = ["15+ early", "8-14 early", "1-7 early", "On the day", "1-3 late", "4-7 late", "8-14 late", "15+ late"]


def uuid_for(name):
    import uuid
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "ecom-tableau/" + name)).upper()


def kpi(name, label, main, compare_calcs, sub_parts, unit=""):
    calcs = [main] + list(compare_calcs)
    enc = "".join(f"<lod column='{col(ci_agg(c))}' />" for c in calcs)
    title = ([(label.upper(), MUTED, 9, True), ("\n",), ("@" + ci_agg(main), TEXT, 26, False)]
             + ([(unit, TEXT, 18, False)] if unit else []) + [("\n",)] + sub_parts)
    ws = worksheet(name, None, [], calcs, "", "", "Text", enc)
    head = f"<layout-options><title><formatted-text>{runs(title)}</formatted-text></title></layout-options>"
    return ws.replace(f"<worksheet name={quoteattr(name)}>", f"<worksheet name={quoteattr(name)}>\n      {head}", 1)


M = lambda c: "@" + ci_agg(c)
SHEETS = []
SHEETS.append(kpi("KPI Orders", "Orders", "Calc_Orders", [], [("delivered · Jan 2017 – Aug 2018", MUTED, 9, False)]))
SHEETS.append(kpi("KPI Late rate", "Late deliveries", "Calc_LateRate", ["Calc_WeekEarly"],
                  [("yet ", MUTED, 9, False), (M("Calc_WeekEarly"), ACCENT, 9, True), (" arrive a week early", MUTED, 9, False)]))
SHEETS.append(kpi("KPI Review when late", "Review when late", "Calc_ReviewLate", ["Calc_ReviewOnTime"],
                  [("vs ", MUTED, 9, False), (M("Calc_ReviewOnTime"), ACCENT, 9, True), (" ★ when on time", MUTED, 9, False)], unit=" ★"))
SHEETS.append(kpi("KPI Freight share", "Freight", "Calc_FreightShare", [], [("added on top of product value", MUTED, 9, False)]))

TIP_LATE = [("@" + ci_dim("distance_band"), TEXT, 10, True), ("\n",), (M("Calc_LateRate"), ALERT, 10, True),
            (" of orders late · ", MUTED, 10, False), (M("Calc_Orders"), TEXT, 10, False), (" orders", MUTED, 10, False)]
SHEETS.append(worksheet(
    "Late by distance", "Late rate nearly triples beyond 1,000 km", ["distance_band"], ["Calc_LateRate", "Calc_Orders"],
    col(ci_dim("distance_band")), col(ci_agg("Calc_LateRate")), "Bar",
    encodings=f"<color column='{col(flag_ref('Flag_Route'))}' /><tooltip column='{col(ci_agg('Calc_Orders'))}' />",
    extra_view=(f"<filter class='categorical' column='{col(ci_dim('distance_band'))}'>"
                f"<groupfilter function='except' user:ui-domain='database' user:ui-enumeration='inclusive' user:ui-marker='enumerate'>"
                f"<groupfilter function='level-members' level='[{ci_dim('distance_band')}]' />"
                f"<groupfilter function='member' level='[{ci_dim('distance_band')}]' member='%null%' /></groupfilter></filter>"
                + manual_sort("distance_band", DIST)),
    flags=("Flag_Route",), tooltip=TIP_LATE))

SHEETS.append(worksheet(
    "Reviews by delay", "A late order loses about two stars", ["delay_band"], ["Calc_AvgReview", "Calc_Orders"],
    col(ci_dim("delay_band")), col(ci_agg("Calc_AvgReview")), "Bar",
    encodings=f"<color column='{col(flag_ref('Flag_Delay'))}' /><tooltip column='{col(ci_agg('Calc_Orders'))}' />",
    extra_view=manual_sort("delay_band", DELAY), flags=("Flag_Delay",),
    tooltip=[("@" + ci_dim("delay_band"), TEXT, 10, True), ("\n",), ("Average review ", MUTED, 10, False),
             (M("Calc_AvgReview"), TEXT, 10, True), (" ★ · ", MUTED, 10, False), (M("Calc_Orders"), TEXT, 10, False),
             (" orders", MUTED, 10, False)]))

GEO = ("\n            <column datatype='real' name='[customer_lat]' role='measure' semantic-role='[Geographical].[Latitude]' type='quantitative' />"
       "\n            <column datatype='real' name='[customer_lng]' role='measure' semantic-role='[Geographical].[Longitude]' type='quantitative' />"
       "\n            <column-instance column='[customer_lat]' derivation='Avg' name='[avg:customer_lat:qk]' pivot='key' type='quantitative' />"
       "\n            <column-instance column='[customer_lng]' derivation='Avg' name='[avg:customer_lng:qk]' pivot='key' type='quantitative' />")
VIZ_IN_TOOLTIP = ("<run>Æ&#10;</run><run>&lt;Sheet name=&quot;Monthly late rate&quot; maxwidth=&quot;300&quot; "
                  "maxheight=&quot;160&quot; filter=&quot;&lt;All Fields&gt;&quot;&gt;</run>")
map_sheet = worksheet(
    "State map", "The north-east and Rio de Janeiro wait longest", ["customer_state"],
    ["Calc_LateRate", "Calc_Orders"],
    col("avg:customer_lat:qk"), col("avg:customer_lng:qk"), "Circle",
    encodings=(f"<lod column='{col(ci_dim('customer_state'))}' />"
               f"<color column='{col(flag_ref('Flag_State'))}' />"
               f"<size column='{col(ci_agg('Calc_Orders'))}' />"
               f"<tooltip column='{col(ci_agg('Calc_LateRate'))}' />"),
    extra_instances=GEO, flags=("Flag_State",), mark_size=3,
    tooltip=[("@" + ci_dim("customer_state"), TEXT, 11, True), ("\n",), (M("Calc_LateRate"), ALERT, 10, True),
             (" late · ", MUTED, 10, False), (M("Calc_Orders"), TEXT, 10, False), (" orders", MUTED, 10, False)])
SHEETS.append(map_sheet.replace("</formatted-text></customized-tooltip>", VIZ_IN_TOOLTIP + "</formatted-text></customized-tooltip>"))

MONTH = "\n            <column-instance column='[purchase_date]' derivation='Month-Trunc' name='[tmn:purchase_date:qk]' pivot='key' type='quantitative' />"
SHEETS.append(worksheet(
    "Monthly late rate", "Two spikes: Black Friday 2017 and Feb–Mar 2018", ["purchase_date"], ["Calc_LateRate"],
    col(ci_agg("Calc_LateRate")), col("tmn:purchase_date:qk"), "Line", extra_instances=MONTH,
    style=f"<style-rule element='mark'><format attr='mark-color' value='{ALERT}' /></style-rule>",
    tooltip=[("@tmn:purchase_date:qk", TEXT, 10, True), ("\n",), (M("Calc_LateRate"), ALERT, 10, True), (" of orders late", MUTED, 10, False)]))

SHEETS.append(worksheet(
    "Sellers", "Sellers who ship late arrive late: watch list in amber", ["seller"],
    ["Calc_ShippedLate", "Calc_LateRate", "Calc_Orders", "Calc_SellerOrders"],
    col(ci_agg("Calc_LateRate")), col(ci_agg("Calc_ShippedLate")), "Circle",
    encodings=(f"<lod column='{col(ci_dim('seller'))}' />"
               f"<color column='{col(flag_ref('Flag_Seller'))}' />"
               f"<size column='{col(ci_agg('Calc_Orders'))}' />"),
    extra_view=(f"<filter class='quantitative' column='{col('sum:Calc_SellerOrders:qk')}' included-values='in-range'>"
                f"<min>30</min></filter>"),
    extra_instances=f"\n            <column-instance column='[Calc_SellerOrders]' derivation='Sum' name='[sum:Calc_SellerOrders:qk]' pivot='key' type='quantitative' />",
    flags=("Flag_Seller",),
    tooltip=[("Seller ", MUTED, 10, False), ("@" + ci_dim("seller"), TEXT, 10, True), ("\n",),
             (M("Calc_LateRate"), ALERT, 10, True), (" late · ", MUTED, 10, False), (M("Calc_ShippedLate"), TEXT, 10, True),
             (" shipped after the limit · ", MUTED, 10, False), (M("Calc_Orders"), TEXT, 10, False), (" orders", MUTED, 10, False)]))


CARD_STYLE = (f"<zone-style><format attr='background-color' value='{CARD}' /><format attr='border-color' value='{GRID}' />"
              f"<format attr='border-style' value='solid' /><format attr='border-width' value='1' /><format attr='margin' value='8' /></zone-style>")
PLAIN = "<zone-style><format attr='border-style' value='none' /><format attr='margin' value='4' /></zone-style>"


def zone(zid, name, x, y, w, h):
    return (f"<zone h='{h}' id='{zid}' name={quoteattr(name)} show-title='true' "
            f"w='{w}' x='{x}' y='{y}'>{CARD_STYLE}</zone>")


def text_zone(zid, x, y, w, h, parts, card=False):
    return (f"<zone h='{h}' id='{zid}' type-v2='text' w='{w}' x='{x}' y='{y}'><formatted-text>{runs(parts)}</formatted-text>"
            f"{CARD_STYLE if card else PLAIN}</zone>")


def dashboard():
    z, i = [], 10
    z.append(text_zone(i, 0, 0, 100000, 8000, [
        ("OLIST MARKETPLACE · BRAZIL · 96,203 DELIVERED ORDERS · JAN 2017 – AUG 2018", MUTED, 9, True), ("\n",),
        ("Where are late deliveries costing us customers' trust?", TEXT, 20, True), ("\n",),
        ("Mostly on long routes and in transit, and the review request arrives before the parcel does.", MUTED, 11, False)]))
    kpis = [("KPI Orders", "Orders"), ("KPI Late rate", "Late deliveries"),
            ("KPI Review when late", "Review when late"), ("KPI Freight share", "Freight")]
    for n, (sheet, label) in enumerate(kpis):
        i += 1
        z.append(zone(i, sheet, n * 25000, 8000, 25000, 8000))
    rows = [(16000, 30000, [("State map", 42000), ("Late by distance", 58000)]),
            (46000, 25000, [("Reviews by delay", 50000), ("Monthly late rate", 50000)]),
            (71000, 25000, [("Sellers", 60000)])]
    for y, h, items in rows:
        x = 0
        for name, w in items:
            i += 1
            z.append(zone(i, name, x, y, w, h))
            x += w
    i += 1
    z.append(text_zone(i, 60000, 71000, 40000, 25000, [
        ("WHAT TO DO", ALERT, 9, True), ("\n",), ("\n",),
        ("1  Send the review request after delivery.", TEXT, 10, True), ("\n",),
        ("88% of late orders are reviewed before they arrive.", MUTED, 9, False), ("\n",), ("\n",),
        ("2  Promise by route, not one fixed estimate.", TEXT, 10, True), ("\n",),
        ("Same average promise, 37% fewer late orders in normal months.", MUTED, 9, False), ("\n",), ("\n",),
        ("3  Score shipments at carrier handoff.", TEXT, 10, True), ("\n",),
        ("The riskiest 10% hold 37% of late orders.", MUTED, 9, False), ("\n",), ("\n",),
        ("4  Hold carriers to account on routes over 1,000 km.", TEXT, 10, True)], card=True))
    i += 1
    z.append(text_zone(i, 0, 96000, 100000, 4000, [
        ("Click any state, bar or seller to filter everything · hover a state for its monthly trend · "
         "Late = delivered after the promised date · Data: Olist (CC BY-NC-SA 4.0) · Wasif Ehsan", MUTED, 8, False)]))
    return f"""
  <dashboards>
    <dashboard name='Delivery Performance'>
      <style>
        <style-rule element='table'><format attr='background-color' value='{BG}' /></style-rule>
      </style>
      <size maxheight='1400' maxwidth='1200' minheight='1400' minwidth='1200' sizing-mode='fixed' />
      <datasources><datasource caption='Delivered orders' name='{DS}' /></datasources>
      <zones>
        <zone h='100000' id='1' type-v2='layout-basic' w='100000' x='0' y='0'>
          {''.join(z)}
        </zone>
      </zones>
    </dashboard>
  </dashboards>"""


def actions():
    sources = ["State map", "Late by distance", "Reviews by delay", "Sellers"]
    out = []
    for n, s in enumerate(sources, 1):
        out.append(f"""
    <action caption='Filter from {escape(s)}' name='[Action{n}_{uuid_for("action" + s).replace("-", "")}]'>
      <activation auto-clear='true' type='on-select' />
      <source dashboard='Delivery Performance' type='sheet' worksheet={quoteattr(s)} />
      <command command='tsc:tsl-filter'>
        <param name='special-fields' value='all' />
        <param name='target' value='Delivery Performance' />
      </command>
    </action>""")
    return "<actions>" + "".join(out) + "\n  </actions>"


CARDS = ("<cards><edge name='left'><strip size='160'><card type='pages' /><card type='filters' /><card type='marks' /></strip></edge>"
         "<edge name='top'><strip size='2147483647'><card type='columns' /></strip><strip size='2147483647'><card type='rows' /></strip>"
         "<strip size='30'><card type='title' /></strip></edge></cards>")


def sheet_names():
    return [s.split("<worksheet name=")[1].split(">")[0].strip("'\"") for s in SHEETS]


def windows():
    w = [f"<window class='worksheet' name={quoteattr(n)}>{CARDS}</window>" for n in sheet_names()]
    vps = "".join(f"<viewpoint name={quoteattr(n)}><zoom type='entire-view' /></viewpoint>" for n in sheet_names())
    if dashboard():
        w.append(f"<window class='dashboard' maximized='true' name='Delivery Performance'><viewpoints>{vps}</viewpoints><active id='-1' /></window>")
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
    """Bundle the workbook and its extract as a packaged workbook (.twbx) for Tableau Public."""
    import tempfile
    import zipfile
    hyper = Path(tempfile.mkdtemp()) / "delivery_orders.hyper"
    build_hyper(hyper)
    out = twb.with_suffix(".twbx")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(twb, twb.name)
        z.write(hyper, "Data/Extracts/delivery_orders.hyper")
    return out


def build():
    doc = f"""<?xml version='1.0' encoding='utf-8' ?>
<workbook source-build='2025.1.0 (20251.25.0520.1641)' source-platform='win' version='18.1' xmlns:user='http://www.tableausoftware.com/xml/user'>
  <preferences>
    <preference name='ui.encoding.shelf.height' value='24' />
    <preference name='ui.shelf.height' value='26' />
  </preferences>
  <datasources>{datasource()}
  </datasources>
  {actions()}
  <worksheets>{''.join(SHEETS)}
  </worksheets>
  {dashboard()}
  {windows()}
</workbook>
"""
    OUT.write_text(doc, encoding="utf-8")
    import xml.dom.minidom
    xml.dom.minidom.parseString(OUT.read_bytes())  # fails loudly if the XML is malformed
    print("written", package(OUT))


if __name__ == "__main__":
    build()
