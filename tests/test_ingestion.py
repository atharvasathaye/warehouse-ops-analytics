"""
Tests for ingestion modules.

Each test writes a small staged feed in the layout scripts/01_split_to_feeds.py
produces, then reads it back through the real ingest function.
"""
import json

import pandas as pd
import pytest

from src.ingestion import erp_ingest, tms_ingest, wms_ingest


def test_wms_ingest(tmp_path):
    wms_dir = tmp_path / "wms"
    wms_dir.mkdir()
    pd.DataFrame({
        "Order_ID ": ["o1", "o2"],
        "customer_id": ["c1", "c2"],
        "order_status": ["delivered", "shipped"],
        "order_purchase_timestamp": ["2023-01-01 10:00:00", "not a date"],
    }).to_csv(wms_dir / "wms_orders.csv", index=False)
    pd.DataFrame({
        "order_id": ["o1", "o2"],
        "order_item_id": [1, 1],
        "product_id": ["p1", "p2"],
        "price": [10.0, 20.0],
        "shipping_limit_date": ["2023-01-03", "2023-01-04"],
    }).to_csv(wms_dir / "wms_order_items.csv", index=False)
    pd.DataFrame({
        "order_id": ["o1", "o2"],
        "payment_type": ["credit_card", "boleto"],
        "payment_value": [10.0, 20.0],
    }).to_csv(wms_dir / "wms_payments.csv", index=False)

    orders, items, payments = wms_ingest.ingest_wms(wms_dir)

    assert len(orders) == 2 and len(items) == 2 and len(payments) == 2
    # Column names are stripped and lower-cased
    assert "order_id" in orders.columns
    # Timestamps are parsed; bad values become NaT instead of failing
    assert pd.api.types.is_datetime64_any_dtype(orders["order_purchase_timestamp"])
    assert orders["order_purchase_timestamp"].isna().sum() == 1
    assert pd.api.types.is_datetime64_any_dtype(items["shipping_limit_date"])


def test_wms_ingest_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        wms_ingest.ingest_wms(tmp_path)


def test_tms_ingest(tmp_path):
    tms_dir = tmp_path / "tms"
    tms_dir.mkdir()
    shipments = [
        {"shipment_id": "s1", "order_id": "o1", "carrier_handoff_date": "2023-01-01",
         "delivered_date": "2023-01-05", "item_count": "2", "total_freight": "15.5"},
        {"shipment_id": "s2", "order_id": "o2", "carrier_handoff_date": "2023-01-02",
         "delivered_date": None, "item_count": 1, "total_freight": 9},
    ]
    (tms_dir / "shipments.json").write_text(json.dumps(shipments))

    df = tms_ingest.ingest_tms(tms_dir)

    assert len(df) == 2
    assert pd.api.types.is_datetime64_any_dtype(df["delivered_date"])
    assert df["delivered_date"].isna().sum() == 1
    assert df["item_count"].tolist() == [2, 1]
    assert df["total_freight"].sum() == pytest.approx(24.5)


def test_tms_ingest_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        tms_ingest.ingest_tms(tmp_path)


def test_erp_file_fallback(tmp_path):
    erp_dir = tmp_path / "erp"
    erp_dir.mkdir()
    pd.DataFrame({
        "product_id": ["p1", "p2"],
        "product_category_name": ["cama", "unknown"],
        "product_weight_g": [500, 700],
    }).to_csv(erp_dir / "erp_products.csv", index=False)
    pd.DataFrame({
        "product_category_name": ["cama"],
        "product_category_name_english": ["bed"],
    }).to_csv(erp_dir / "erp_categories.csv", index=False)

    df = erp_ingest.ingest_erp_file(erp_dir)

    assert len(df) == 2
    assert {"product_id", "product_category", "product_category_english", "weight_g"} <= set(df.columns)
    # Left join keeps products with no category translation
    assert df.set_index("product_id").loc["p1", "product_category_english"] == "bed"
    assert pd.isna(df.set_index("product_id").loc["p2", "product_category_english"])
