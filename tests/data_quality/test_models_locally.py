"""Executa os modelos dbt em DuckDB (SQL transpilado de Trino) com dados de fixture.

Detecta colunas inexistentes, joins que multiplicam linhas e falhas de integridade sem AWS.
NÃO substitui a execução no Athena: Iceberg, merge, snapshots e tipos ficam fora.
"""

import csv
import re
from pathlib import Path

import duckdb
import pytest
import sqlglot
import yaml
from jinja2 import Environment

from ingestion.pipeline.bronze import build_bronze
from ingestion.sources.contracts import ALL_TABLES, OLIST_TABLES, SYNTHETIC_TABLES
from ingestion.synthetic.generator import GeneratorConfig, generate, write_csv

DBT = Path(__file__).resolve().parents[2] / "dbt"
MODELS = {p.stem: p.read_text(encoding="utf-8") for p in (DBT / "models").rglob("*.sql")}

# Linhas mínimas e INVENTADAS no formato da Olist (não são dados do dataset).
OLIST_FIXTURE = {
    "orders": [
        [
            "o1",
            "c1",
            "delivered",
            "2018-01-01 10:00:00",
            "2018-01-01 11:00:00",
            "2018-01-02 10:00:00",
            "2018-01-05 10:00:00",
            "2018-01-10 00:00:00",
        ],
        [
            "o2",
            "c2",
            "delivered",
            "2018-02-01 10:00:00",
            "",
            "",
            "2018-02-20 10:00:00",
            "2018-02-10 00:00:00",
        ],
        ["o3", "c1", "canceled", "2018-03-01 10:00:00", "", "", "", "2018-03-10 00:00:00"],
    ],
    "customers": [["c1", "u1", "01000", "cidade a", "SP"], ["c2", "u2", "80000", "cidade b", "PR"]],
    "order_items": [
        ["o1", "1", "p1", "s1", "2018-01-03 00:00:00", "10.00", "5.00"],
        ["o1", "2", "p2", "s1", "2018-01-03 00:00:00", "20.00", "5.00"],
        ["o2", "1", "p1", "s1", "2018-02-03 00:00:00", "10.00", "7.00"],
    ],
    "order_payments": [
        ["o1", "1", "credit_card", "2", "30.00"],
        ["o1", "2", "voucher", "1", "10.00"],
        ["o2", "1", "boleto", "1", "17.00"],
    ],
    "order_reviews": [
        ["r1", "o1", "5", "", "linha 1\nlinha 2", "2018-01-06 00:00:00", "2018-01-07 00:00:00"],
        ["r1", "o2", "1", "", "", "2018-02-21 00:00:00", "2018-02-22 00:00:00"],
    ],
    "products": [
        ["p1", "beleza_saude", "1", "1", "1", "100", "10", "10", "10"],
        ["p2", "", "", "", "", "", "", "", ""],
    ],
    "sellers": [["s1", "01000", "cidade a", "SP"]],
    "geolocation": [["01000", "-23.5", "-46.6", "cidade a", "SP"]],
    "product_category_translation": [["beleza_saude", "health_beauty"]],
}


def _environment() -> Environment:
    env = Environment(extensions=["jinja2.ext.do"])
    env.globals.update(
        source=lambda source, table: f"bronze.{source}_{table}",
        ref=lambda name: name,
        config=lambda **_: "",
        is_incremental=lambda: False,
        this="this",
    )
    macro_text = "".join(
        p.read_text(encoding="utf-8") for p in sorted((DBT / "macros").glob("*.sql"))
    )
    module = env.from_string(macro_text).make_module()
    for name, value in vars(module).items():
        if not name.startswith("_"):
            env.globals[name] = value
    # DuckDB não transpila o sequence() do Athena.
    env.globals["date_spine_days"] = lambda start, end: (
        f"select d as date_day from unnest(generate_series(timestamp '{start}', "
        f"timestamp '{end}', interval '1' day)) as t(d)"
    )
    return env


def _to_duckdb(template: str, env: Environment) -> str:
    rendered = env.from_string(template).render()
    if "generate_series" in rendered:
        return rendered
    return sqlglot.transpile(rendered, read="trino", write="duckdb")[0]


@pytest.fixture(scope="module")
def warehouse(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("lake")
    olist_dir = tmp / "olist"
    olist_dir.mkdir()
    for name, table in OLIST_TABLES.items():
        with (olist_dir / table.filename).open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(table.columns)
            writer.writerows(OLIST_FIXTURE[name])
    synthetic_dir = tmp / "synthetic"
    config = GeneratorConfig(seed=3, days=90, n_products=2, n_suppliers=2)
    write_csv(generate(config, ["p1", "p2"], "olist"), synthetic_dir)

    con = duckdb.connect()
    con.execute("create schema bronze")
    con.execute("create macro day_of_week(d) as isodow(d)")  # função do Athena
    for source, directory in (("olist", olist_dir), ("synthetic", synthetic_dir)):
        files = {n: directory / t.filename for n, t in ALL_TABLES[source].items()}
        # Duas cargas: a Silver deve considerar apenas a mais recente.
        for run_id in ("1", "2"):
            build_bronze(files, source, tmp / "out", run_id)
        for name in files:
            glob = (tmp / "out/bronze/tables" / source / name / "*/*.parquet").as_posix()
            con.execute(
                f"create table bronze.{source}_{name} as "
                f"select * from read_parquet('{glob}', hive_partitioning = false)"
            )
    seed = (DBT / "seeds/brazil_states.csv").as_posix()
    con.execute(f"create table brazil_states as select * from read_csv('{seed}', header = true)")

    env = _environment()
    refs = re.compile(r"ref\('(\w+)'\)")
    pending = {n: set(refs.findall(sql)) & set(MODELS) for n, sql in MODELS.items()}
    while pending:
        ready = [n for n, deps in pending.items() if not deps & set(pending)]
        assert ready, f"dependência circular: {pending}"
        for name in ready:
            con.execute(f"create table {name} as {_to_duckdb(MODELS[name], env)}")
            del pending[name]
    return con, env


def count(con, sql):
    return con.execute(f"select count(*) from ({sql}) as q").fetchone()[0]


def test_every_source_table_is_covered():
    assert set(OLIST_FIXTURE) == set(OLIST_TABLES)
    assert len(SYNTHETIC_TABLES) == 8


def test_schema_yml_tests_pass(warehouse):
    con, _ = warehouse
    failures, checked = [], 0
    for path in (DBT / "models").rglob("schema.yml"):
        for model in yaml.safe_load(path.read_text(encoding="utf-8"))["models"]:
            name = model["name"]
            for column in model.get("columns", []):
                col = column["name"]
                for test in column.get("data_tests", []):
                    if test == "not_null":
                        sql = f"select * from {name} where {col} is null"
                    elif test == "unique":
                        sql = f"select {col} from {name} group by 1 having count(*) > 1"
                    elif "accepted_values" in test:
                        values = test["accepted_values"]["arguments"]["values"]
                        allowed = ", ".join(repr(v) for v in values)
                        sql = f"select * from {name} where {col} not in ({allowed})"
                    else:
                        args = test["relationships"]["arguments"]
                        parent = re.search(r"ref\('(\w+)'\)", args["to"]).group(1)
                        sql = (
                            f"select * from {name} where {col} is not null and {col} not in "
                            f"(select {args['field']} from {parent})"
                        )
                    checked += 1
                    if count(con, sql):
                        failures.append(f"{name}.{col}: {test}")
            for test in model.get("data_tests", []):
                args = test["dbt_utils.unique_combination_of_columns"]["arguments"]
                cols = ", ".join(args["combination_of_columns"])
                checked += 1
                if count(con, f"select {cols} from {name} group by {cols} having count(*) > 1"):
                    failures.append(f"{name}: combinação duplicada ({cols})")
    assert checked > 50
    assert not failures, failures


def test_singular_tests_and_kpis_run(warehouse):
    con, env = warehouse
    for path in (DBT / "tests").glob("*.sql"):
        assert count(con, _to_duckdb(path.read_text(encoding="utf-8"), env)) == 0, path.name
    for path in (DBT / "analyses").glob("*.sql"):
        assert con.execute(_to_duckdb(path.read_text(encoding="utf-8"), env)).fetchall(), path.name


def test_business_results(warehouse):
    con, _ = warehouse
    row = con.execute(
        "select item_count, items_amount, payment_amount from fct_orders where order_id = 'o1'"
    ).fetchone()
    assert (row[0], float(row[1]), float(row[2])) == (2, 30.0, 40.0)
    on_time = con.execute(
        "select order_id, is_on_time from fct_deliveries order by order_id"
    ).fetchall()
    assert on_time == [("o1", True), ("o2", False)]
