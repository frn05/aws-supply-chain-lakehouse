"""Contratos das tabelas Bronze: fonte única para validação, Glue e dbt sources."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Table:
    """Contrato de uma tabela de origem."""

    filename: str
    columns: tuple[str, ...]
    primary_key: tuple[str, ...] = ()


def _t(filename: str, columns: str, key: str = "") -> Table:
    return Table(filename, tuple(columns.split()), tuple(key.split()))


# Os nomes "lenght" abaixo reproduzem a grafia original do dataset Olist.
OLIST_TABLES: dict[str, Table] = {
    "orders": _t(
        "olist_orders_dataset.csv",
        "order_id customer_id order_status order_purchase_timestamp order_approved_at "
        "order_delivered_carrier_date order_delivered_customer_date "
        "order_estimated_delivery_date",
        "order_id",
    ),
    "customers": _t(
        "olist_customers_dataset.csv",
        "customer_id customer_unique_id customer_zip_code_prefix customer_city customer_state",
        "customer_id",
    ),
    "order_items": _t(
        "olist_order_items_dataset.csv",
        "order_id order_item_id product_id seller_id shipping_limit_date price freight_value",
        "order_id order_item_id",
    ),
    "order_payments": _t(
        "olist_order_payments_dataset.csv",
        "order_id payment_sequential payment_type payment_installments payment_value",
        "order_id payment_sequential",
    ),
    # review_id se repete entre pedidos no dataset, por isso a chave é composta.
    "order_reviews": _t(
        "olist_order_reviews_dataset.csv",
        "review_id order_id review_score review_comment_title review_comment_message "
        "review_creation_date review_answer_timestamp",
        "review_id order_id",
    ),
    "products": _t(
        "olist_products_dataset.csv",
        "product_id product_category_name product_name_lenght product_description_lenght "
        "product_photos_qty product_weight_g product_length_cm product_height_cm "
        "product_width_cm",
        "product_id",
    ),
    "sellers": _t(
        "olist_sellers_dataset.csv",
        "seller_id seller_zip_code_prefix seller_city seller_state",
        "seller_id",
    ),
    "geolocation": _t(
        "olist_geolocation_dataset.csv",
        "geolocation_zip_code_prefix geolocation_lat geolocation_lng geolocation_city "
        "geolocation_state",
    ),
    "product_category_translation": _t(
        "product_category_name_translation.csv",
        "product_category_name product_category_name_english",
        "product_category_name",
    ),
}


def _s(name: str, columns: str, key: str) -> Table:
    return _t(f"{name}.csv", f"{columns} is_synthetic", key)


SYNTHETIC_TABLES: dict[str, Table] = {
    "suppliers": _s(
        "suppliers",
        "supplier_id supplier_name supplier_state lead_time_days reliability_score",
        "supplier_id",
    ),
    "warehouses": _s(
        "warehouses", "warehouse_id warehouse_name warehouse_city warehouse_state", "warehouse_id"
    ),
    "purchase_orders": _s(
        "purchase_orders",
        "purchase_order_id supplier_id warehouse_id order_date expected_delivery_date order_status",
        "purchase_order_id",
    ),
    "purchase_order_items": _s(
        "purchase_order_items",
        "purchase_order_id po_item_id product_id product_source quantity_ordered unit_cost",
        "purchase_order_id po_item_id",
    ),
    "goods_receipts": _s(
        "goods_receipts",
        "goods_receipt_id purchase_order_id po_item_id receipt_date quantity_received",
        "goods_receipt_id",
    ),
    "inventory": _s(
        "inventory",
        "snapshot_date warehouse_id product_id product_source opening_quantity "
        "received_quantity issued_quantity adjusted_quantity closing_quantity demand_quantity "
        "unmet_demand_quantity is_stockout unit_cost",
        "snapshot_date warehouse_id product_id",
    ),
    "inventory_movements": _s(
        "inventory_movements",
        "movement_id movement_date warehouse_id product_id product_source movement_type "
        "quantity reference_id",
        "movement_id",
    ),
    "stock_replenishment": _s(
        "stock_replenishment",
        "replenishment_id created_date warehouse_id product_id supplier_id reorder_point "
        "inventory_position suggested_quantity purchase_order_id po_item_id",
        "replenishment_id",
    ),
}

METADATA_COLUMNS: tuple[str, ...] = ("_run_id", "_ingested_at", "_source_file")

ALL_TABLES: dict[str, dict[str, Table]] = {
    "olist": OLIST_TABLES,
    "synthetic": SYNTHETIC_TABLES,
}
