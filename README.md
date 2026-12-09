# E-Commerce Supply Chain Intelligence

Delivery performance analysis of 99,441 orders from Olist, a Brazilian e-commerce marketplace (2016–2018): how often orders arrive late, what that does to customer reviews, where delivery is weakest, what freight costs, and which sellers cause delays.

**Status:** in progress. Data profiling, cleaning and the star schema are done (notebooks 01–03); the SQL layer, analysis, dashboards and documentation are being added.

## Data

`data/raw/` holds the nine original Olist CSV files, gzip-compressed so they fit in the repository without changing a single byte (pandas and DuckDB read `.csv.gz` directly). Source: [Olist Brazilian E-Commerce Public Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) on Kaggle, licensed CC BY-NC-SA 4.0.

## Notebooks

1. `01_raw_data_profiling.ipynb`: structure, keys, grain, missing values and timestamp checks for all nine tables; writes `reports/data_quality_scorecard.csv` (14 checks with a decision for each).
2. `02_data_cleaning_and_transformation.ipynb`: column names, data types, text standardisation and validated clean tables in `data/processed/`.
3. `03_data_modeling_and_star_schema.ipynb`: star schema with four facts (order, order item, payment, review) and five dimensions (date, customer, product, seller, geography), exported to `data/warehouse_exports/`.

## How to run

```bash
pip install -r requirements.txt
cd notebooks
jupyter notebook   # run 01, 02 and 03 in order
```

## Author

**Wasif Ehsan** · Data and Business Analyst (MS Business Analytics) · [GitHub @wasifehsan786](https://github.com/wasifehsan786) · [LinkedIn](https://www.linkedin.com/in/wasif-ehsan/) · [wasifehsan2864@gmail.com](mailto:wasifehsan2864@gmail.com)
