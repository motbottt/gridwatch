# ⚡ GridWatch | U.S. Energy Intelligence

**A reproducible data engineering and business intelligence project built from publicly reported hourly U.S. electricity data.**

Run the interactive dashboard locally (instructions below) · [EIA data source](https://www.eia.gov/electricity/930-content/about.html)

![Static GridWatch overview generated from the EIA snapshot](docs/images/dashboard-overview.svg)

*Source-derived static preview; the interactive dashboard supports all seven selected authorities.*

## Executive summary

How accurately do balancing authorities anticipate changes in electricity demand? How does the generation mix differ across the country? GridWatch turns a 47 MB federal data extract into a validated hourly warehouse and an interactive analytics experience.

| Metric | Verified source snapshot |
|---|---:|
| Source hourly records | **260,590** |
| Balancing authorities in warehouse | **62** |
| EIA reporting regions | **13** |
| Dashboard authorities | **7** |
| Dashboard window | **Jan 2–Jun 30, 2026 (180 complete UTC days)** |
| Dashboard daily observations | **1,260** |

The source is Form EIA-930, a six-month balance CSV. This is an explicitly dated historical snapshot, not a live electricity feed. The project stores all source authorities and visualizes seven major systems for comparable analysis.

## What the data reveals

GridWatch compares the reported day-ahead forecast with a simple same-hour prior-day baseline, using only hours when actual demand and both forecasts exist. WAPE (weighted absolute percentage error) is aggregate absolute error divided by aggregate actual demand; smaller is better.

| Authority | Day-ahead WAPE | Prior-day baseline WAPE |
|---|---:|---:|
| MISO | 2.69% | 4.11% |
| ERCOT | 2.02% | 4.98% |
| CAISO | 10.10% | 5.25% |
| PJM | 3.44% | 5.43% |

- Reported day-ahead forecasts have lower error than the simple prior-day baseline for MISO, ERCOT and PJM in this matched historical window.
- For CAISO, the baseline has lower measured error than the reported forecast in this snapshot. This warrants investigation of forecast revisions, demand definitions, and anomalous reported values; it does **not** establish that one forecasting method is universally superior.
- The dashboard makes it possible to investigate demand peaks, fuel mix, forecast performance and dates with large errors, rather than relying on a single national average.

## Dashboard

Filter by balancing authority and date range, compare daily electricity demand, generation mix, forecast accuracy and large-error dates. Export selected rows as CSV. The frontend is deliberately lightweight: HTML, CSS, JavaScript and responsive SVG visualization, with a generated JSON data mart.

**Local demo:** `python -m http.server 8000 --directory docs`, then open <http://localhost:8000>.

## Architecture

![GridWatch pipeline architecture](docs/images/architecture.svg)

```mermaid
flowchart LR
    EIA[EIA-930 public CSV] --> DL[Python download + SHA-256]
    DL --> VAL[Schema checks + UTC normalization]
    VAL --> DB[(SQLite hourly fact)]
    DB --> SQL[SQL scoring + daily mart]
    SQL --> JSON[Versioned JSON snapshot]
    JSON --> UI[Interactive dashboard + CSV]
    VAL --> QA[Validation tests and ingest manifest]
```

**Grain:** one EIA balancing authority × one UTC hour-ending timestamp in the warehouse, and one balancing authority × one UTC date in the daily mart.

- **Extract:** HTTP download from EIA's published six-month CSV endpoint (no API key); SHA-256 fingerprint for provenance.
- **Load:** batched transactional inserts into SQLite, compound primary key and secondary index. Rebuild a temporary database and replace the prior warehouse only after validation; duplicate keys fail rather than overwrite.
- **Transform:** SQL views score the submitted forecast against adjusted demand, join the exact prior-day hour for a leakage-free comparison, and materialize a daily reporting mart.
- **Serve:** serialize selected daily rows and source metadata to a static JSON snapshot. Raw data and the local database are not committed, so the repository stays light.
- **Quality:** preserve missing values, retain raw demand for comparison, flag invalid demand/forecast and adjustments, validate schema and timestamp granularity; use unit tests for duplicates, nulls, and scoring.

## Run the project

Python 3.10+ and SQLite (both come with the standard Python installation). No third-party Python libraries required.

```bash
git clone https://github.com/motbottt/gridwatch.git
cd gridwatch
python -m unittest discover -s tests -v
python -m gridwatch.pipeline
python -m http.server 8000 --directory docs
```

To use a different EIA balance CSV, set the source and dates explicitly. Start is inclusive; end is exclusive; select complete UTC days. Source schemas may evolve, and a missing field fails loudly.

```bash
python -m gridwatch.pipeline --source path/to/EIA930_BALANCE.csv --start 2026-01-02 --end 2026-07-01
```

### Docker

```bash
docker build -t gridwatch .
mkdir -p warehouse
docker run --rm -v "$(pwd)/warehouse:/app/warehouse" -v "$(pwd)/docs/data:/app/docs/data" gridwatch
```

A manual GitHub Actions refresh workflow generates a downloadable data snapshot; the CI workflow validates the Python tests, JSON and JavaScript. Refresh output is not auto-published to avoid silent data changes.

## Data model & analytical SQL

```sql
SELECT ba,
       ROUND(100.0 * SUM(matched_error) / NULLIF(SUM(matched_demand), 0), 2) AS eia_wape_pct,
       ROUND(100.0 * SUM(naive_error) / NULLIF(SUM(matched_demand), 0), 2) AS baseline_wape_pct
FROM mart_daily
WHERE day >= '2026-01-02' AND day < '2026-07-01'
  AND ba IN ('MISO', 'PJM', 'ERCO', 'CISO')
GROUP BY ba;
```

| Object | Purpose |
|---|---|
| `fact_hourly` | Normalized UTC hourly demand, forecast, net generation, fuel generation, interchange, and quality flags |
| `hourly_scored` | Actual/forecast errors and exact prior-day baseline |
| `mart_daily` | Daily demand, peak, generation, fuel mix, scoring denominators, and large-error counts |
| `ingest_manifest` | Source URL, SHA-256, record count and timestamp bounds |

See [methodology and data dictionary](docs/methodology.md) for metric definitions and limitations.

## Repository

```
gridwatch/
├── gridwatch/pipeline.py       # Extract, validate, load and publish
├── sql/schema.sql              # Warehouse DDL
├── sql/marts.sql               # Forecast scoring and daily aggregation
├── tests/test_pipeline.py      # Reproducible synthetic unit tests
├── docs/                       # Dashboard, JSON and architecture
├── .github/workflows/           # CI and manual refresh
└── Dockerfile
```

## Source and limitations

Source: U.S. Energy Information Administration [Hourly Electric Grid Monitor / Form EIA-930](https://www.eia.gov/electricity/930-content/about.html), [Jan–Jun 2026 balance CSV](https://www.eia.gov/electricity/gridmonitor/sixMonthFiles/EIA930_BALANCE_2026_Jan_Jun.csv). EIA data may contain errors and revisions. Missing observations, non-reporting generation-only authorities, and differing forecast definitions affect comparability. This project is historical analytics, not grid-operations or investment advice.

**Author:** Anton Motiashov · Data Science & Economics, University of Wisconsin–Madison  
[LinkedIn](https://www.linkedin.com/in/amotiashov/) · [GitHub](https://github.com/motbottt)
