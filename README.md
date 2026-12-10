# E-Commerce Supply Chain Intelligence

Where are late deliveries costing a Brazilian marketplace its customers' trust, and what is the cheapest way to fix it? This project follows 96,203 delivered Olist orders (Jan 2017 – Aug 2018) from purchase to review, finds where lateness comes from and tests two fixes on 2018 orders before recommending them.

**[Report](https://wasifehsan786.github.io/E-Commerce-Supply-Chain-Intelligence/)** · **[Decision memo](https://wasifehsan786.github.io/E-Commerce-Supply-Chain-Intelligence/memo.html)** · **[Tableau dashboard](https://public.tableau.com/app/profile/wasif.ehsan/viz/Delivery_Performance/DeliveryPerformance)** · **[dbt docs](https://wasifehsan786.github.io/E-Commerce-Supply-Chain-Intelligence/dbt/index.html)**

[![Delivery Performance dashboard on Tableau Public](https://public.tableau.com/static/images/De/Delivery_Performance/DeliveryPerformance/1.png)](https://public.tableau.com/app/profile/wasif.ehsan/viz/Delivery_Performance/DeliveryPerformance)

## Findings

| | Finding |
|---|---|
| 1 | **6.8%** of orders arrive late, even though the median order takes **10 days** against **24 promised**. The padded promise hides slow routes instead of fixing them. |
| 2 | A late order averages **2.3 stars** against **4.3** on time; **62%** of late orders get one or two stars, against 9% of on-time orders. |
| 3 | **72%** of late orders were handed to the carrier on time, so most of the delay happens in transit. When the seller does ship late, the order is late 21% of the time instead of 5%. |
| 4 | The late rate rises steadily with distance, from **4.5%** under 100 km to **12.1%** beyond 2,000 km, and is highest on long routes into the North-east. |
| 5 | **88%** of late orders are reviewed before the parcel arrives: the review request goes out on the promised date, not on delivery. |
| 6 | 2018 ran later than 2017 (7.7% against 3.5% for January–August), driven by a disrupted February–March. 53 sellers with 30+ orders are late at least twice as often as the marketplace. |

## Recommendations

| Change | Tested effect | Advice |
|---|---|---|
| Send the review request after delivery, not on the promised date | Stops reviews of parcels still in transit | Do now |
| Promise by route, using the 95th percentile of predicted delivery time | Same average promise; late orders fall from 4.4% to under 3% in normal 2018 months | Do now, A/B test first |
| Score shipments when the seller hands over, act on the riskiest 10% | That 10% holds over a third of late orders (model AUC 0.76) | Pilot for 8 weeks |
| Review carrier contracts on routes over 1,000 km | Long routes carry the highest late rates | Start the review |

The [decision memo](https://wasifehsan786.github.io/E-Commerce-Supply-Chain-Intelligence/memo.html) sets out costs, risks and how to measure each change.

## How it is built

```
9 raw Olist CSVs ──► dbt Core + DuckDB ──► Python analysis ──► Quarto report  (GitHub Pages)
 (data/raw)          staging ► intermediate    late-risk model     decision memo, process map,
                     ► core and delivery marts promise simulation  KPI tree, model and data pages
                     tests + documentation     review themes   └─► Tableau Public dashboard
```

- **Warehouse:** dbt models build a star schema (order, item, payment and review facts; date, customer, seller and product dimensions) and delivery marts in DuckDB. Each model is documented and tested, and tests also pin the headline numbers, so a change that moves a finding fails the build.
- **Late-risk model:** gradient boosting trained on 2017 and tested on 2018. It uses only information available at the time of scoring (seller, route and market history built with as-of joins), so nothing from the future leaks in. AUC is 0.66 at purchase and 0.76 at carrier handoff.
- **Promise simulation:** a quantile model (95th percentile) replaces one fixed estimate with a promise per route, then replays every 2018 order.
- **Review text:** Portuguese review comments grouped into themes (late or slow, not received, wrong item, missing items, damaged) with keyword rules.
- **Dashboard:** two pages on Tableau Public.
  - *Overview:* KPIs with sparklines and change vs 2017, a region × distance heatmap with a metric switch, reviews by delivery timing, and 2018 vs 2017 by month.
  - *Seller Detail:* the watch list, with each seller compared to the marketplace.
  - *Interactions:* click to filter, a filter panel, Reset, and a phone layout.
- **Automation:** every push to `main` runs the dbt build and tests, the unit tests, the analysis and the report, then publishes the site.

## Tools

| Area | Tools |
|---|---|
| Data modelling | dbt Core, DuckDB, SQL |
| Analysis and modelling | Python (pandas, scikit-learn, SciPy) |
| Reporting | Quarto, Mermaid, GitHub Pages |
| Dashboard | Tableau Public |
| Quality | dbt tests, pytest, GitHub Actions |
| Profiling and cleaning | Jupyter notebooks |

## Repository structure

```
├── data/
│   ├── raw/                 9 original Olist CSVs, gzip-compressed (byte-for-byte)
│   └── exports/             model, simulation and dashboard outputs
├── notebooks/               01 profiling · 02 cleaning · 03 star schema
├── dbt/                     staging, intermediate and mart models, macros, tests, exposures
├── analysis/                late-risk model, promise simulation, review themes, Tableau export
├── tests/                   unit tests (feature leakage, review themes)
├── report/                  Quarto site: report, decision memo, process and KPI tree, model, data
├── reports/                 data quality scorecard
├── tableau/                 Delivery_Performance.twbx and the script that builds it
└── .github/workflows/       build, test and publish
```

## How to run

```bash
pip install -r requirements.txt

cd dbt && dbt build --profiles-dir . && cd ..        # warehouse + all tests
pytest -q                                          # unit tests
python -m analysis.late_risk                       # model and drivers
python -m analysis.promise                         # promise simulation
python -m analysis.review_themes                   # review text themes
python -m analysis.export_tableau                  # dashboard extract

cd report && quarto render                         # site in ./site
```

To open the dashboard locally, open `tableau/Delivery_Performance.twbx` in Tableau Public or Tableau Desktop.

## Data and licence

[Olist Brazilian E-Commerce Public Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (Kaggle), CC BY-NC-SA 4.0; the data keeps that licence. Code is MIT-licensed. Seller and customer identifiers are anonymised in the source data.

## Author

**Wasif Ehsan** · Data and Business Analyst (MS Business Analytics) · [GitHub @wasifehsan786](https://github.com/wasifehsan786) · [LinkedIn](https://www.linkedin.com/in/wasif-ehsan/) · [wasifehsan2864@gmail.com](mailto:wasifehsan2864@gmail.com)
