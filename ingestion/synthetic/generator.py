"""Gerador determinístico de dados SINTÉTICOS de compras e estoque.

Nada produzido aqui é dado real da Olist. Apenas os `product_id` podem ser reaproveitados
do dataset para permitir junções; IDs próprios usam o prefixo ``SYN-``.

A simulação é diária: chegam recebimentos, a demanda consome o saldo e, quando a posição
de estoque atinge o ponto de pedido, uma reposição gera um item de pedido de compra.
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import random
from collections import defaultdict
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from ingestion.sources.contracts import OLIST_TABLES, SYNTHETIC_TABLES

LOGGER = logging.getLogger(__name__)

Rows = list[dict[str, Any]]

WAREHOUSES = (
    ("SYN-WH-01", "CD Sintético Sudeste", "Cajamar", "SP"),
    ("SYN-WH-02", "CD Sintético Sul", "Curitiba", "PR"),
    ("SYN-WH-03", "CD Sintético Nordeste", "Recife", "PE"),
)


@dataclass(frozen=True)
class GeneratorConfig:
    """Parâmetros da simulação."""

    seed: int = 42
    start_date: date = date(2017, 1, 1)
    days: int = 608  # 2017-01-01 a 2018-08-31
    n_products: int = 50
    n_suppliers: int = 10

    def __post_init__(self) -> None:
        if min(self.days, self.n_products, self.n_suppliers) <= 0:
            raise ValueError("days, n_products e n_suppliers devem ser positivos")

    @property
    def end_date(self) -> date:
        return self.start_date + timedelta(days=self.days - 1)


def load_product_ids(products_csv: Path, limit: int, seed: int) -> tuple[list[str], str]:
    """Amostra `product_id` da Olist; sem o arquivo, cria IDs marcados como sintéticos."""
    if products_csv.is_file():
        with products_csv.open(encoding="utf-8-sig", newline="") as handle:
            ids = sorted({row["product_id"] for row in csv.DictReader(handle) if row["product_id"]})
        if not ids:
            raise ValueError(f"{products_csv} não contém product_id")
        return random.Random(seed).sample(ids, min(limit, len(ids))), "olist"
    LOGGER.warning("%s não encontrado; usando produtos SYN-PRD-*", products_csv)
    return [f"SYN-PRD-{i:05d}" for i in range(1, limit + 1)], "synthetic"


def generate(
    config: GeneratorConfig,
    product_ids: list[str] | None = None,
    product_source: str = "synthetic",
) -> dict[str, Rows]:
    """Simula o período e devolve as tabelas descritas em `SYNTHETIC_TABLES`."""
    rng = random.Random(config.seed)
    products = product_ids or [f"SYN-PRD-{i:05d}" for i in range(1, config.n_products + 1)]
    data: dict[str, Rows] = {name: [] for name in SYNTHETIC_TABLES}

    def add(table: str, **values: Any) -> dict[str, Any]:
        row = {**values, "is_synthetic": True}
        data[table].append(row)
        return row

    for wid, name, city, state in WAREHOUSES:
        add(
            "warehouses",
            warehouse_id=wid,
            warehouse_name=name,
            warehouse_city=city,
            warehouse_state=state,
        )

    suppliers = [
        add(
            "suppliers",
            supplier_id=f"SYN-SUP-{i:03d}",
            supplier_name=f"Fornecedor Sintético {i:03d}",
            supplier_state=rng.choice(("SP", "MG", "PR", "SC", "RS", "BA")),
            lead_time_days=rng.randint(3, 21),
            reliability_score=round(rng.uniform(0.65, 0.98), 2),
        )
        for i in range(1, config.n_suppliers + 1)
    ]

    supplier_of = {p: rng.choice(suppliers) for p in products}
    unit_cost = {p: round(rng.uniform(5, 250), 2) for p in products}
    keys = [(w[0], p) for w in WAREHOUSES for p in products]
    mean_demand = {k: rng.uniform(0.3, 4.0) for k in keys}
    stock: dict[tuple[str, str], int] = {}
    on_order: dict[tuple[str, str], int] = defaultdict(int)
    arrivals: dict[date, list[tuple[dict[str, Any], tuple[str, str], int]]] = defaultdict(list)
    orders: dict[tuple[date, str, str], dict[str, Any]] = {}
    item_count: dict[str, int] = defaultdict(int)

    def movement(day: date, key: tuple[str, str], kind: str, quantity: int, ref: str) -> None:
        add(
            "inventory_movements",
            movement_id=f"SYN-MOV-{len(data['inventory_movements']) + 1:08d}",
            movement_date=day.isoformat(),
            warehouse_id=key[0],
            product_id=key[1],
            product_source=product_source,
            movement_type=kind,
            quantity=quantity,
            reference_id=ref,
        )

    for offset in range(config.days):
        day = config.start_date + timedelta(days=offset)
        received: dict[tuple[str, str], int] = defaultdict(int)

        for item, key, quantity in arrivals.pop(day, []):
            receipt_id = f"SYN-GR-{len(data['goods_receipts']) + 1:07d}"
            add(
                "goods_receipts",
                goods_receipt_id=receipt_id,
                purchase_order_id=item["purchase_order_id"],
                po_item_id=item["po_item_id"],
                receipt_date=day.isoformat(),
                quantity_received=quantity,
            )
            movement(day, key, "RECEIPT", quantity, receipt_id)
            received[key] += quantity
            on_order[key] -= quantity

        for key in keys:
            warehouse_id, product_id = key
            opening = stock.get(key, 0)
            if offset == 0:
                stock[key] = round(mean_demand[key] * rng.randint(10, 30))
                movement(day, key, "INITIAL_BALANCE", stock[key], "SYN-OPENING")
                opening = stock[key]
            stock[key] = stock.get(key, 0) + received[key]

            demand = max(0, round(rng.gauss(mean_demand[key], mean_demand[key] ** 0.5)))
            issued = min(demand, stock[key])
            if issued:
                stock[key] -= issued
                movement(day, key, "ISSUE", -issued, f"SYN-DEMAND-{day:%Y%m%d}")

            adjusted = 0
            if stock[key] and rng.random() < 0.002:
                adjusted = -rng.randint(1, min(3, stock[key]))
                stock[key] += adjusted
                movement(day, key, "ADJUSTMENT", adjusted, "SYN-CYCLE-COUNT")

            add(
                "inventory",
                snapshot_date=day.isoformat(),
                warehouse_id=warehouse_id,
                product_id=product_id,
                product_source=product_source,
                opening_quantity=opening,
                received_quantity=received[key],
                issued_quantity=issued,
                adjusted_quantity=adjusted,
                closing_quantity=stock[key],
                demand_quantity=demand,
                unmet_demand_quantity=demand - issued,
                is_stockout=demand > issued,
                unit_cost=unit_cost[product_id],
            )
            supplier = supplier_of[product_id]
            position = stock[key] + on_order[key]
            reorder_point = round(mean_demand[key] * (supplier["lead_time_days"] + 3))
            if position > reorder_point:
                continue

            header_key = (day, supplier["supplier_id"], warehouse_id)
            header = orders.get(header_key)
            if header is None:
                header = orders[header_key] = add(
                    "purchase_orders",
                    purchase_order_id=f"SYN-PO-{len(orders) + 1:07d}",
                    supplier_id=supplier["supplier_id"],
                    warehouse_id=warehouse_id,
                    order_date=day.isoformat(),
                    expected_delivery_date=(
                        day + timedelta(days=supplier["lead_time_days"])
                    ).isoformat(),
                    order_status="OPEN",
                )
            po_id = header["purchase_order_id"]
            item_count[po_id] += 1
            quantity = max(10, round(mean_demand[key] * 30))
            item = add(
                "purchase_order_items",
                purchase_order_id=po_id,
                po_item_id=item_count[po_id],
                product_id=product_id,
                product_source=product_source,
                quantity_ordered=quantity,
                unit_cost=round(unit_cost[product_id] * rng.uniform(0.95, 1.05), 2),
            )
            add(
                "stock_replenishment",
                replenishment_id=f"SYN-REP-{len(data['stock_replenishment']) + 1:07d}",
                created_date=day.isoformat(),
                warehouse_id=warehouse_id,
                product_id=product_id,
                supplier_id=supplier["supplier_id"],
                reorder_point=reorder_point,
                inventory_position=position,
                suggested_quantity=quantity,
                purchase_order_id=po_id,
                po_item_id=item_count[po_id],
            )
            on_order[key] += quantity

            # Atraso e entrega parcial dependem da confiabilidade do fornecedor.
            late = 0 if rng.random() < supplier["reliability_score"] else rng.randint(1, 10)
            arrival = day + timedelta(days=supplier["lead_time_days"] + late)
            if rng.random() < 0.10:
                first = max(1, int(quantity * rng.uniform(0.4, 0.8)))
                arrivals[arrival].append((item, key, first))
                arrivals[arrival + timedelta(days=rng.randint(2, 10))].append(
                    (item, key, quantity - first)
                )
            else:
                arrivals[arrival].append((item, key, quantity))

    _set_order_status(data)
    return data


def _set_order_status(data: dict[str, Rows]) -> None:
    ordered: dict[str, int] = defaultdict(int)
    received: dict[str, int] = defaultdict(int)
    for item in data["purchase_order_items"]:
        ordered[item["purchase_order_id"]] += item["quantity_ordered"]
    for receipt in data["goods_receipts"]:
        received[receipt["purchase_order_id"]] += receipt["quantity_received"]
    for order in data["purchase_orders"]:
        po_id = order["purchase_order_id"]
        if received[po_id] >= ordered[po_id]:
            order["order_status"] = "RECEIVED"
        elif received[po_id]:
            order["order_status"] = "PARTIALLY_RECEIVED"


def write_csv(data: dict[str, Rows], output_dir: Path) -> None:
    """Grava um CSV por tabela, com booleanos em minúsculas."""
    output_dir.mkdir(parents=True, exist_ok=True)
    for name, rows in data.items():
        table = SYNTHETIC_TABLES[name]
        with (output_dir / table.filename).open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=table.columns, lineterminator="\n")
            writer.writeheader()
            for row in rows:
                writer.writerow(
                    {k: str(v).lower() if isinstance(v, bool) else v for k, v in row.items()}
                )


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Gera dados SINTÉTICOS de Supply Chain")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--days", type=int, default=GeneratorConfig.days)
    parser.add_argument("--products", type=int, default=50)
    parser.add_argument("--suppliers", type=int, default=10)
    parser.add_argument("--olist-dir", type=Path, default=Path("data/raw/olist"))
    parser.add_argument("--output-dir", type=Path, default=Path("data/synthetic"))
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    config = GeneratorConfig(
        seed=args.seed, days=args.days, n_products=args.products, n_suppliers=args.suppliers
    )
    products, source = load_product_ids(
        args.olist_dir / OLIST_TABLES["products"].filename, config.n_products, config.seed
    )
    data = generate(config, products, source)
    write_csv(data, args.output_dir)
    summary = {
        "is_synthetic": True,
        "config": {**asdict(config), "start_date": config.start_date.isoformat()},
        "product_source": source,
        "rows": {name: len(rows) for name, rows in data.items()},
    }
    (args.output_dir / "generation_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    LOGGER.info("Dados sintéticos gravados em %s: %s", args.output_dir, summary["rows"])


if __name__ == "__main__":
    main()
