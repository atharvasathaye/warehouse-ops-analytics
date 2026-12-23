# Warehouse Operations Analytics

A Python pipeline that checks whether warehouse (WMS), ERP and transportation (TMS) feeds agree before operational KPIs are published, then exports a star schema for a Power BI dashboard.

![Power BI dashboard](docs/images/dashboard_overview.png)

When three systems record the same order, they rarely agree. A shipped-units number pulled from the warehouse feed can differ from the one in the transport feed, and nobody notices until a manager asks why two reports disagree. This project finds those disagreements first.

## What it found

The feeds are built from the public [Olist e-commerce dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (about 100K orders, 2016 to 2018) split into three systems with controlled drift: dropped records, timestamp jitter and price changes. The numbers below come from that simulated drift, not a real warehouse.

- About 8,000 reconciliation exceptions. 52% sit inside the warehouse feed itself (timestamps out of sequence, price anomalies, quantity problems), 39% are disagreements between the warehouse and transport feeds, and under 5% each involve the ERP.
- Fill rate 97.8%, on-time delivery 89%, average order cycle time 12.6 days.
- Every exception has a type (quantity mismatch, orphan record, price anomaly, timestamp out of sequence) and a severity, so an analyst can clear the critical ones before a KPI goes out.

A small case you can reproduce: the test fixture has three warehouse rows for order `o1` and two in the transport feed. The checker groups by order, compares counts and raises `QUANTITY_MISMATCH`.

```bash
python -m pytest tests/test_reconciliation.py -k quantity_mismatch
```

## Pipeline

```mermaid
flowchart LR
    olist[("Olist orders<br/>2016-2018")] --> split["01_split_to_feeds.py<br/>adds drift"]
    split --> wms["WMS<br/>CSV"]
    split --> tms["TMS<br/>JSON"]
    split --> erp["ERP<br/>FastAPI service"]
    wms & tms & erp --> ing["src/ingestion"]
    ing --> rec["src/reconciliation<br/>quantity, timestamp, cross-system"]
    ing --> kpi["src/kpis"]
    rec --> exc["exception report"]
    kpi & exc --> exp["03_export_powerbi.py<br/>star schema CSVs"]
    exp --> pbi["Power BI"]
```

The drift settings and tolerances are in `config/settings.yaml`, and `01_split_to_feeds.py` writes a manifest of what it injected, so the exception counts can be checked against what was planted.


| Step | Code | Tools |
|---|---|---|
| Split Olist into WMS (CSV), ERP (REST) and TMS (JSON) feeds with drift | `scripts/01_split_to_feeds.py`, `config/settings.yaml` | pandas |
| Serve the ERP item master | `erp_api/` | FastAPI |
| Ingest the three feeds | `src/ingestion/` | pandas, requests |
| Reconcile across systems | `src/reconciliation/` | pandas |
| Compute KPIs (turnover, ABC class, fill rate, cycle time, dock-to-ship) | `src/kpis/` | pandas |
| Export fact and dimension tables plus a data dictionary | `scripts/03_export_powerbi.py` | pandas |
| Report | `dashboards/Warehouse_Operations_Dashboard.pbix` ([PDF export](dashboards/Warehouse_Operations_Dashboard.pdf), [page notes](docs/dashboard.md)) | Power BI |

Tolerances and drift settings live in `config/settings.yaml`.

## Running it

Requires Python 3.10+.

```bash
git clone https://github.com/atharvasathaye/warehouse-ops-analytics.git
cd warehouse-ops-analytics
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 1. Download the Olist CSVs from Kaggle into data/raw/, then check them
python scripts/00_download_data.py
# 2. Build the three feeds with drift
python scripts/01_split_to_feeds.py
# 3. Start the ERP API in a second terminal (or pass --skip-api below)
uvicorn erp_api.main:app --reload
# 4. Ingest, reconcile, compute KPIs
python scripts/02_run_pipeline.py
# 5. Write the Power BI tables to data/powerbi/
python scripts/03_export_powerbi.py

pytest
```

Open the `.pbix` in Power BI Desktop and point it at `data/powerbi/` to refresh.

## License

MIT. See [LICENSE](LICENSE).

## Author

Atharva Sathaye
