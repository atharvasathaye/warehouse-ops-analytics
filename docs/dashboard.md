# Power BI dashboard

`dashboards/Warehouse_Operations_Dashboard.pbix`, with a [PDF export](../dashboards/Warehouse_Operations_Dashboard.pdf). It reads the CSVs that `scripts/03_export_powerbi.py` writes to `data/powerbi/`.

![Dashboard overview](images/dashboard_overview.png)

## What the page shows

| Visual | Field | Source table |
|---|---|---|
| Cards | total exceptions, average fill rate, average cycle time (days), on-time delivery % | `fact_exceptions`, `fact_orders` |
| Bar chart | exceptions by type, split by severity | `fact_exceptions` |
| Donut | exceptions by source system | `fact_exceptions` |
| Line | average cycle time by year | `fact_orders` |
| Treemap | sales by ABC class | `fact_order_items` |
| Slicer | product category | `dim_products` |

## Data model

```mermaid
erDiagram
    fact_orders ||--o{ fact_order_items : "order_id"
    fact_orders }o--|| dim_customers : "customer_id"
    fact_orders }o--|| dim_sellers : "seller_id"
    fact_order_items }o--|| dim_products : "product_id"
    fact_exceptions }o--|| fact_orders : "order_id"
```

## Measures

```dax
Total Exceptions = COUNTROWS(fact_exceptions)
Avg Cycle Time = AVERAGE(fact_orders[cycle_time_days])
OTD Percentage = DIVIDE(
    CALCULATE(COUNTROWS(fact_orders), fact_orders[on_time] = TRUE()),
    COUNTROWS(fact_orders)
)
```

## Not built yet

The exported tables also support three more pages that the report does not have yet: cycle-time percentiles by category, an exception detail table with drill-through, and inventory days on hand by ABC class.
