"""Invariantes de negócio dos dados sintéticos."""

from collections import defaultdict

import pytest

from ingestion.sources.contracts import SYNTHETIC_TABLES
from ingestion.synthetic.generator import GeneratorConfig, generate, load_product_ids

CONFIG = GeneratorConfig(seed=7, days=120, n_products=12, n_suppliers=4)


@pytest.fixture(scope="module")
def data():
    return generate(CONFIG)


def test_same_seed_reproduces_and_other_seed_differs(data):
    assert generate(CONFIG) == data
    assert generate(GeneratorConfig(seed=8, days=120, n_products=12, n_suppliers=4)) != data


def test_every_table_matches_its_contract(data):
    assert set(data) == set(SYNTHETIC_TABLES)
    for name, rows in data.items():
        assert rows, name
        assert tuple(rows[0]) == SYNTHETIC_TABLES[name].columns
        assert all(row["is_synthetic"] is True for row in rows)


def test_primary_keys_are_unique(data):
    for name, table in SYNTHETIC_TABLES.items():
        keys = [tuple(r[c] for c in table.primary_key) for r in data[name]]
        assert len(keys) == len(set(keys)), name


def test_foreign_keys_resolve(data):
    suppliers = {r["supplier_id"] for r in data["suppliers"]}
    warehouses = {r["warehouse_id"] for r in data["warehouses"]}
    orders = {r["purchase_order_id"] for r in data["purchase_orders"]}
    items = {(r["purchase_order_id"], r["po_item_id"]) for r in data["purchase_order_items"]}
    assert all(r["supplier_id"] in suppliers for r in data["purchase_orders"])
    assert all(r["warehouse_id"] in warehouses for r in data["purchase_orders"])
    assert all(r["purchase_order_id"] in orders for r in data["purchase_order_items"])
    for name in ("goods_receipts", "stock_replenishment"):
        assert all((r["purchase_order_id"], r["po_item_id"]) in items for r in data[name])


def test_receipts_respect_dates_and_quantities(data):
    ordered = {
        (r["purchase_order_id"], r["po_item_id"]): r["quantity_ordered"]
        for r in data["purchase_order_items"]
    }
    order_date = {r["purchase_order_id"]: r["order_date"] for r in data["purchase_orders"]}
    received: dict = defaultdict(int)
    for r in data["goods_receipts"]:
        assert r["quantity_received"] > 0
        assert r["receipt_date"] > order_date[r["purchase_order_id"]]
        assert r["receipt_date"] <= CONFIG.end_date.isoformat()
        received[(r["purchase_order_id"], r["po_item_id"])] += r["quantity_received"]
    assert all(qty <= ordered[key] for key, qty in received.items())


def test_inventory_balances_reconcile_with_movements(data):
    moved: dict = defaultdict(int)
    for m in data["inventory_movements"]:
        moved[(m["warehouse_id"], m["product_id"], m["movement_date"])] += m["quantity"]
    previous: dict = {}
    for row in data["inventory"]:
        key = (row["warehouse_id"], row["product_id"])
        day = row["snapshot_date"]
        assert row["closing_quantity"] >= 0
        assert row["closing_quantity"] - previous.get(key, 0) == moved[(*key, day)]
        assert row["is_stockout"] == (row["unmet_demand_quantity"] > 0)
        assert row["closing_quantity"] == (
            row["opening_quantity"]
            + row["received_quantity"]
            - row["issued_quantity"]
            + row["adjusted_quantity"]
        )
        if key in previous:
            assert row["opening_quantity"] == previous[key]
        previous[key] = row["closing_quantity"]


def test_uses_olist_product_ids_when_file_exists(tmp_path):
    csv = tmp_path / "olist_products_dataset.csv"
    csv.write_text("product_id,product_category_name\nabc,x\ndef,y\n", encoding="utf-8")
    ids, source = load_product_ids(csv, 2, seed=1)
    assert sorted(ids) == ["abc", "def"]
    assert source == "olist"


def test_falls_back_to_marked_synthetic_products(tmp_path):
    ids, source = load_product_ids(tmp_path / "missing.csv", 3, seed=1)
    assert source == "synthetic"
    assert all(i.startswith("SYN-PRD-") for i in ids)


@pytest.mark.parametrize("kwargs", [{"days": 0}, {"n_products": 0}, {"n_suppliers": 0}])
def test_invalid_config_is_rejected(kwargs):
    with pytest.raises(ValueError):
        GeneratorConfig(**kwargs)
