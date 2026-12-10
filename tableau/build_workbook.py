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
CAPTIONS = {"customer_state": "Customer state", "customer_region": "Region", "distance_band": "Distance",
            "delay_band": "Days against promise", "category": "Category", "late_cause": "Late cause",
            "seller": "Seller", "purchase_date": "Purchase date"}

W, H = 1200, 900                     # dashboard size in pixels
BG, CARD, EDGE = "#0b1016", "#131a22", "#1f2a36"
TEXT, MUTED, FAINT = "#e8edf2", "#8b97a6", "#5d6a79"
TEAL, AMBER = "#4fb3d9", "#f2a541"
TIP_HEAD, TIP_BODY, TIP_ACCENT = "#1b2a41", "#5d6a79", "#c2700f"   # tooltips sit on a white panel
BG_IMAGE = "Image/delivery_background.png"

CAPTIONS = {"customer_region": "Region", "distance_band": "Distance", "delay_band": "Delivered vs promise",
            "purchase_date": "Purchase date"}

CALCS = {  # internal name: (caption, formula, format)
    "Calc_Orders": ("Orders", "COUNT([order_id])", "n#,##0"),
    "Calc_LateRate": ("Late rate", "SUM([is_late]) / COUNT([order_id])", "p0.0%"),
    "Calc_LateHeat": ("Late rate (50+ orders)", "IF COUNT([order_id]) >= 50 THEN SUM([is_late]) / COUNT([order_id]) END", "p0.0%"),
    "Calc_ReviewLate": ("Review when late", "AVG(IF [is_late] = 1 THEN [review_score] END)", "n0.0"),
    "Calc_ReviewOnTime": ("Review when on time", "AVG(IF [is_late] = 0 THEN [review_score] END)", "n0.0"),
    "Calc_AvgReview": ("Average review", "AVG([review_score])", "n0.0"),
    "Calc_LateBand": ("Late band", "AVG(IIF([delay_order] > 4, 1, 0))", "n0"),
    "Calc_CarrierShare": ("Late on carrier leg", "SUM(IIF([is_late] = 1 AND [seller_shipped_late] = 0, 1, 0)) / SUM([is_late])", "p0%"),
    "Calc_MedDays": ("Median delivery days", "MEDIAN([delivery_days])", "n0"),
    "Calc_MedPromise": ("Median promised days", "MEDIAN([promised_days])", "n0"),
}


def col(field):
    return f"[{DS}].[{field}]"


def agg(calc):
    return f"usr:{calc}:qk"


def dim(field, kind="nk"):
    return f"none:{field}:{kind}"


def calc_column(name):
    cap, formula, fmt = CALCS[name]
    return (f"<column caption={quoteattr(cap)} datatype='real' default-format={quoteattr(fmt)} name='[{name}]' "
            f"role='measure' type='quantitative'><calculation class='tableau' formula={quoteattr(formula)} /></column>")


ALIASES = {"distance_band": {"0-100 km": "< 100 km", "100-500 km": "100–500", "500-1,000 km": "500–1k",
                             "1,000-2,000 km": "1k–2k", "2,000+ km": "2k+ km"}}


def base_column(name):
    dt, role, typ = next((d, r, t) for n, d, r, t in COLUMNS if n == name)
    cap = f" caption={quoteattr(CAPTIONS[name])}" if name in CAPTIONS else ""
    if name in ALIASES:
        al = "".join(f"<alias key={quoteattr(chr(34) + k + chr(34))} value={quoteattr(v)} />" for k, v in ALIASES[name].items())
        return f"<column{cap} datatype='{dt}' name='[{name}]' role='{role}' type='{typ}'><aliases>{al}</aliases></column>"
    return f"<column{cap} datatype='{dt}' name='[{name}]' role='{role}' type='{typ}' />"


def datasource():
    rel_cols = "\n              ".join(
        f"<column datatype='{dt}' name='{n}' ordinal='{i}' />" for i, (n, dt, _, _) in enumerate(COLUMNS))
    columns = "\n      ".join([base_column(n) for n, *_ in COLUMNS] + [calc_column(c) for c in CALCS])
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


def deps(fields=(), calcs=(), extra=""):
    lines = [base_column(f) for f in fields] + [calc_column(c) for c in calcs]
    for f in fields:
        typ = next(t for n, _, _, t in COLUMNS if n == f)
        kind = {"nominal": "nk", "ordinal": "ok", "quantitative": "qk"}[typ]
        lines.append(f"<column-instance column='[{f}]' derivation='None' name='[{dim(f, kind)}]' pivot='key' type='{typ}' />")
    for c in calcs:
        lines.append(f"<column-instance column='[{c}]' derivation='User' name='[{agg(c)}]' pivot='key' type='quantitative' />")
    return (f"<datasource-dependencies datasource='{DS}'>\n            " + "\n            ".join(lines) + extra
            + "\n          </datasource-dependencies>")


def runs(parts, align=None):
    """parts: (text, colour, size, font) tuples; ('\\n',) breaks the line; text starting with '@' is a field."""
    a = f" fontalignment='{align}'" if align is not None else ""
    out = []
    for p in parts:
        if p == ("\n",):
            out.append(f"<run{a}>Æ&#10;</run>")
            continue
        text, colour, size, font = p
        body = f"&lt;{col(text[1:])}&gt;" if text.startswith("@") else escape(text)
        out.append(f"<run{a} fontcolor='{colour}' fontname='{font}' fontsize='{size}'>{body}</run>")
    return "".join(out)


BOOK, SEMI = "Tableau Book", "Tableau Semibold"


def palette(field, colours, steps=None, kind="ordered-sequential"):
    st = f" num-steps='{steps}'" if steps else ""
    cs = "".join(f"<color>{c}</color>" for c in colours)
    return (f"<encoding attr='color' field='{col(field)}'{st} type='custom-interpolated'>"
            f"<color-palette custom='true' name='' type='{kind}'>{cs}</color-palette></encoding>")


def hide_axis(field, scope):
    return (f"<format attr='display' class='0' field='{col(field)}' scope='{scope}' value='false' />"
            f"<format attr='title' class='0' field='{col(field)}' scope='{scope}' value='' />")


def worksheet(name, fields, calcs, rows, cols, mark, encodings, *, extra_deps="", view="", axis="", mark_style="",
              table_style="", label=None, tooltip=None, pane_style=""):
    lab = f"<customized-label><formatted-text>{runs(label)}</formatted-text></customized-label>" if label else ""
    tip = (f"<customized-tooltip show-buttons='false'><formatted-text>{runs(tooltip)}</formatted-text></customized-tooltip>"
           if tooltip is not None else "")
    return f"""
    <worksheet name={quoteattr(name)}>
      <table>
        <view>
          <datasources><datasource caption='Delivered orders' name='{DS}' /></datasources>
          {deps(fields, calcs, extra_deps)}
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
          <style-rule element='cell'>
            <format attr='color' value='{TEXT}' />
          </style-rule>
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
            <format attr='background-color' value='{CARD}' />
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
          <style-rule element='zeroline'>
            <format attr='line-visibility' value='off' />
          </style-rule>
          <style-rule element='table-div'>
            <format attr='line-visibility' scope='rows' value='off' />
            <format attr='line-visibility' scope='cols' value='off' />
          </style-rule>
          <style-rule element='header-div'>
            <format attr='line-visibility' scope='rows' value='off' />
            <format attr='line-visibility' scope='cols' value='off' />
          </style-rule>
          <style-rule element='dropline'>
            <format attr='line-visibility' value='off' />
          </style-rule>
          {table_style}
          <style-rule element='mark'>{mark_style}</style-rule>
        </style>
        <panes>
          <pane selection-relaxation-option='selection-relaxation-allow'>
            <view><breakdown value='auto' /></view>
            <mark class='{mark}' />
            <encodings>{encodings}</encodings>
            {tip}{lab}
            <style>{pane_style}</style>
          </pane>
        </panes>
        <rows>{rows}</rows>
        <cols>{cols}</cols>
      </table>
    </worksheet>"""


def manual_sort(field, values):
    buckets = "".join(f"<bucket>&quot;{escape(v)}&quot;</bucket>" for v in values)
    return f"<sort class='manual' column='{col(dim(field))}' direction='ASC'><dictionary>{buckets}</dictionary></sort>"


def drop_nulls(field):
    lvl = f"[{dim(field)}]"
    return (f"<filter class='categorical' column='{col(dim(field))}'><groupfilter function='except' "
            f"user:ui-domain='database' user:ui-enumeration='inclusive' user:ui-marker='enumerate'>"
            f"<groupfilter function='level-members' level='{lvl}' />"
            f"<groupfilter function='member' level='{lvl}' member='%null%' /></groupfilter></filter>")


DIST = ["0-100 km", "100-500 km", "500-1,000 km", "1,000-2,000 km", "2,000+ km"]
DELAY = ["15+ early", "8-14 early", "1-7 early", "On the day", "1-3 late", "4-7 late", "8-14 late", "15+ late"]
REGIONS = ["North", "North-east", "Centre-west", "South-east", "South"]
NO_LABEL_CELL = ("<style-rule element='cell'><format attr='text-align' value='left' />"
                 "<format attr='vertical-align' value='center' /></style-rule>")


def kpi(name, label, main, colour, unit, sub, extra_calcs=()):
    calcs = [main, *extra_calcs]
    enc = "".join(f"<text column='{col(agg(c))}' />" for c in calcs)
    text = [(label, MUTED, 9, SEMI), ("\n",), ("@" + agg(main), colour, 22, SEMI)]
    if unit:
        text.append((unit, colour, 13, SEMI))
    text += [("\n",), *sub]
    return worksheet(name, [], calcs, "", "", "Text", enc, label=text, tooltip=[],
                     pane_style=("<style-rule element='mark'><format attr='mark-labels-show' value='true' />"
                                 "<format attr='mark-labels-cull' value='false' /></style-rule>" + NO_LABEL_CELL))


SHEETS = [
    kpi("KPI Late", "LATE DELIVERIES", "Calc_LateRate", AMBER, "",
        [("of ", MUTED, 9, BOOK), ("@" + agg("Calc_Orders"), TEXT, 9, SEMI), (" delivered orders", MUTED, 9, BOOK)],
        ["Calc_Orders"]),
    kpi("KPI Review", "REVIEW WHEN LATE", "Calc_ReviewLate", AMBER, " ★",
        [("vs ", MUTED, 9, BOOK), ("@" + agg("Calc_ReviewOnTime"), TEAL, 9, SEMI), (" ★ when on time", MUTED, 9, BOOK)],
        ["Calc_ReviewOnTime"]),
    kpi("KPI Carrier", "LATE IN TRANSIT", "Calc_CarrierShare", AMBER, "",
        [("of late orders · seller was on time", MUTED, 9, BOOK)]),
    kpi("KPI Days", "MEDIAN DELIVERY", "Calc_MedDays", TEAL, " days",
        [("vs ", MUTED, 9, BOOK), ("@" + agg("Calc_MedPromise"), TEXT, 9, SEMI), (" days promised", MUTED, 9, BOOK)],
        ["Calc_MedPromise"]),
]

HEAT_COLOURS = ["#1c2a37", "#2b3640", "#44443f", "#62523d", "#82613a", "#a36f36", "#c37e33", "#e08f35", "#f2a541"]
SHEETS.append(worksheet(
    "Heatmap", ["customer_region", "distance_band"], ["Calc_LateHeat", "Calc_Orders"],
    col(dim("customer_region")), col(dim("distance_band")), "Square",
    f"<color column='{col(agg('Calc_LateHeat'))}' /><text column='{col(agg('Calc_LateHeat'))}' />"
    f"<tooltip column='{col(agg('Calc_Orders'))}' />",
    view=(drop_nulls("distance_band") + f"<filter class='quantitative' column='{col(agg('Calc_LateHeat'))}' included-values='non-null' />"
          + manual_sort("customer_region", REGIONS)) + manual_sort("distance_band", DIST),
    mark_style=palette(agg("Calc_LateHeat"), HEAT_COLOURS),
    table_style=(f"<style-rule element='label'><format attr='color' value='{TEXT}' /><format attr='font-size' value='11' />"
                 f"<format attr='font-weight' value='bold' /></style-rule>"),
    pane_style=(f"<style-rule element='mark'><format attr='mark-labels-show' value='true' />"
                f"<format attr='mark-labels-cull' value='false' /><format attr='has-stroke' value='true' />"
                f"<format attr='stroke-color' value='{CARD}' /></style-rule>"
                "<style-rule element='cell'><format attr='text-align' value='center' />"
                "<format attr='vertical-align' value='center' /></style-rule>"),
    tooltip=[("@" + dim("customer_region"), TIP_HEAD, 10, SEMI), (" · ", TIP_BODY, 10, BOOK), ("@" + dim("distance_band"), TIP_HEAD, 10, SEMI),
             ("\n",), ("@" + agg("Calc_LateHeat"), TIP_ACCENT, 10, SEMI), (" late · ", TIP_BODY, 10, BOOK),
             ("@" + agg("Calc_Orders"), TIP_HEAD, 10, BOOK), (" orders", TIP_BODY, 10, BOOK)]))

SHEETS.append(worksheet(
    "Reviews", ["delay_band"], ["Calc_AvgReview", "Calc_LateBand", "Calc_Orders"],
    col(dim("delay_band")), col(agg("Calc_AvgReview")), "Bar",
    f"<color column='{col(agg('Calc_LateBand'))}' /><tooltip column='{col(agg('Calc_Orders'))}' />",
    view=drop_nulls("delay_band") + manual_sort("delay_band", DELAY),
    axis=hide_axis(agg("Calc_AvgReview"), "cols"),
    mark_style=palette(agg("Calc_LateBand"), [TEAL, AMBER], steps=2),
    table_style=(f"<style-rule element='label'><format attr='color' value='{TEXT}' /><format attr='font-size' value='10' />"
                 f"</style-rule>"),
    pane_style=("<style-rule element='mark'><format attr='mark-labels-show' value='true' />"
                "<format attr='mark-labels-cull' value='false' /></style-rule>"),
    label=[("@" + agg("Calc_AvgReview"), TEXT, 10, SEMI), (" ★", MUTED, 9, BOOK)],
    tooltip=[("@" + dim("delay_band"), TIP_HEAD, 10, SEMI), ("\n",), ("@" + agg("Calc_AvgReview"), TIP_HEAD, 10, SEMI),
             (" ★ average · ", TIP_BODY, 10, BOOK), ("@" + agg("Calc_Orders"), TIP_HEAD, 10, BOOK), (" orders", TIP_BODY, 10, BOOK)]))

MONTH = "tmn:purchase_date:qk"
SHEETS.append(worksheet(
    "Trend", ["purchase_date"], ["Calc_LateRate", "Calc_Orders"],
    col(agg("Calc_LateRate")), col(MONTH), "Area",
    f"<tooltip column='{col(agg('Calc_Orders'))}' />",
    extra_deps=f"\n            <column-instance column='[purchase_date]' derivation='Month-Trunc' name='[{MONTH}]' pivot='key' type='quantitative' />",
    axis=(f"<format attr='title' class='0' field='{col(agg('Calc_LateRate'))}' scope='rows' value='' />"
          f"<format attr='title' class='0' field='{col(MONTH)}' scope='cols' value='' />"
          f"<format attr='text-format' field='{col(MONTH)}' value='*mmm yy' />"
          f"<format attr='text-format' field='{col(agg('Calc_LateRate'))}' value='p0%' />"),
    table_style=(f"<style-rule element='gridline'><format attr='line-visibility' scope='rows' value='on' />"
                 f"<format attr='stroke-color' scope='rows' value='{EDGE}' /><format attr='stroke-size' scope='rows' value='1' /></style-rule>"),
    mark_style="",
    pane_style=(f"<style-rule element='mark'><format attr='mark-color' value='{TEAL}' />"
                f"<format attr='mark-transparency' value='150' /><format attr='mark-labels-show' value='false' /></style-rule>"),
    tooltip=[("@" + MONTH, TIP_HEAD, 10, SEMI), ("\n",), ("@" + agg("Calc_LateRate"), TIP_ACCENT, 10, SEMI),
             (" late · ", TIP_BODY, 10, BOOK), ("@" + agg("Calc_Orders"), TIP_HEAD, 10, BOOK), (" orders", TIP_BODY, 10, BOOK)]))


# ---------- layout (pixels) ----------
M, GAP = 24, 16
KPI_Y, KPI_H = 92, 112
R2_Y, R2_H = 220, 330
R3_Y, R3_H = 566, 290
KPI_W = (W - 2 * M - 3 * GAP) // 4
CARDS_PX = ([(M + i * (KPI_W + GAP), KPI_Y, KPI_W, KPI_H) for i in range(4)]
            + [(M, R2_Y, 600, R2_H), (M + 600 + GAP, R2_Y, W - 2 * M - 600 - GAP, R2_H), (M, R3_Y, W - 2 * M, R3_H)])
KPI_ACCENT = [AMBER, AMBER, AMBER, TEAL]


def draw_background(path: Path):
    """Rounded cards; KPI cards get an accent edge fading from the top-right corner. Drawn at 2x."""
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
    s = 2
    img = Image.new("RGBA", (W * s, H * s), BG)
    for n, (x, y, w, h) in enumerate(CARDS_PX):
        box = [x * s, y * s, (x + w) * s - 1, (y + h) * s - 1]
        ImageDraw.Draw(img).rounded_rectangle(box, radius=14 * s, fill=CARD, outline=EDGE, width=s)
        if n >= 4:
            continue
        rgb = tuple(int(KPI_ACCENT[n][i:i + 2], 16) for i in (1, 3, 5))
        edge = Image.new("L", img.size, 0)
        ImageDraw.Draw(edge).rounded_rectangle(box, radius=14 * s, outline=255, width=s)
        fade = Image.new("L", img.size, 0)
        ImageDraw.Draw(fade).ellipse([box[2] - 170 * s, box[1] - 90 * s, box[2] + 40 * s, box[1] + 80 * s], fill=230)
        fade = ImageChops.multiply(fade.filter(ImageFilter.GaussianBlur(25 * s)), edge)
        img = Image.composite(Image.new("RGBA", img.size, rgb + (255,)), img, fade)
    img.convert("RGB").save(path, optimize=True)


def u(px, total):
    return round(px / total * 100000)


NONE = ("<zone-style><format attr='background-color' value='#00000000' /><format attr='border-color' value='#000000' /><format attr='border-style' value='none' />"
        "<format attr='border-width' value='0' /><format attr='margin' value='0' /></zone-style>")
TEXT_IDS = []


def zone_box(x, y, w, h):
    return f"h='{u(h, H)}' w='{u(w, W)}' x='{u(x, W)}' y='{u(y, H)}'"


def sheet_zone(zid, name, x, y, w, h):
    return f"<zone {zone_box(x, y, w, h)} id='{zid}' name={quoteattr(name)} show-title='false'>{NONE}</zone>"


def text_zone(zid, x, y, w, h, parts, align=0):
    TEXT_IDS.append(zid)
    return (f"<zone forceUpdate='true' {zone_box(x, y, w, h)} id='{zid}' type-v2='text'>"
            f"<formatted-text>{runs(parts, align)}</formatted-text>{NONE}</zone>")


def dashboard():
    TEXT_IDS.clear()
    z, i = [], 100
    nxt = iter(range(100, 200))
    z.append(text_zone(next(nxt), M, 14, 760, 76, [
        ("Delivery Performance", TEXT, 20, SEMI), ("\n",),
        ("Olist marketplace · Brazil · Jan 2017 – Aug 2018", MUTED, 10, BOOK)]))
    for n, name in enumerate(["KPI Late", "KPI Review", "KPI Carrier", "KPI Days"]):
        x, y, w, h = CARDS_PX[n]
        z.append(sheet_zone(next(nxt), name, x + 12, y + 6, w - 24, h - 12))
    titled = [
        (CARDS_PX[4], "Heatmap", [("Late rate climbs with route length in every region", TEXT, 12, SEMI)], None),
        (CARDS_PX[5], "Reviews", [("A late order costs about two stars", TEXT, 12, SEMI)],
         [("■ ", TEAL, 10, BOOK), ("on time  ", MUTED, 9, BOOK), ("■ ", AMBER, 10, BOOK), ("late", MUTED, 9, BOOK)]),
        (CARDS_PX[6], "Trend", [("Late rate by month: spikes after Black Friday 2017 and in Feb–Mar 2018", TEXT, 12, SEMI)], None),
    ]
    for (x, y, w, h), name, title, legend in titled:
        z.append(text_zone(next(nxt), x + 18, y + 14, w - 36 - (130 if legend else 0), 26, title))
        if legend:
            z.append(text_zone(next(nxt), x + w - 18 - 130, y + 16, 130, 22, legend, align=2))
        z.append(sheet_zone(next(nxt), name, x + 10, y + 46, w - 20, h - 56))
    z.append(text_zone(next(nxt), M, R3_Y + R3_H + 10, W - 2 * M, 24, [
        ("Click a cell or bar to filter the page  ·  Late = delivered after the promised date  ·  "
         "Source: Olist (CC BY-NC-SA 4.0)  ·  Wasif Ehsan", FAINT, 8, BOOK)]))
    valign = "".join(f"<format attr='vertical-align' id='dash-text_{t}' value='top' />" for t in TEXT_IDS)
    return f"""
  <dashboards>
    <dashboard name='Delivery Performance'>
      <style>
        <style-rule element='table'><format attr='background-color' value='{CARD}' /></style-rule>
        <style-rule element='dash-text'>{valign}</style-rule>
      </style>
      <size maxheight='{H}' maxwidth='{W}' minheight='{H}' minwidth='{W}' sizing-mode='fixed' />
      <datasources><datasource caption='Delivered orders' name='{DS}' /></datasources>
      <zones>
        <zone h='100000' id='1' type-v2='layout-basic' w='100000' x='0' y='0'>
          <zone h='100000' id='2' is-scaled='1' param='{BG_IMAGE}' type-v2='bitmap' w='100000' x='0' y='0'>{NONE}</zone>
        </zone>
        {''.join(z)}
      </zones>
    </dashboard>
  </dashboards>"""


def uuid_hex(name):
    import uuid
    return uuid.uuid5(uuid.NAMESPACE_URL, "ecom-tableau/" + name).hex.upper()


def actions():
    out = []
    for n, s in enumerate(["Heatmap", "Reviews"], 1):
        out.append(f"""
    <action caption='Filter from {s}' name='[Action{n}_{uuid_hex("action" + s)}]'>
      <activation auto-clear='true' type='on-select' />
      <source dashboard='Delivery Performance' type='sheet' worksheet='{s}' />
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


def package(twb: Path) -> Path:
    """Bundle workbook, background image and extract as a packaged workbook (.twbx) for Tableau Public."""
    import tempfile
    import zipfile
    tmp = Path(tempfile.mkdtemp())
    build_hyper(tmp / "delivery_orders.hyper")
    draw_background(tmp / "background.png")
    out = twb.with_suffix(".twbx")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(twb, twb.name)
        z.write(tmp / "background.png", BG_IMAGE)
        z.write(tmp / "delivery_orders.hyper", "Data/Extracts/delivery_orders.hyper")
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
