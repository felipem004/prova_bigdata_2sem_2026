"""
Estágio sql — Spark SQL e DataFrames (API estruturada).

Lê events.parquet e products.parquet, faz o join por product_id,
filtra eventos de purchase e agrega a receita por categoria via SQL.

A aggregation é expressa em SQL puro (requisito de competência do tema),
registrando as views temporárias no SparkSession.

Saída: revenue_by_category.csv — cabeçalho category,revenue
Ordenação: category crescente. revenue com 2 casas decimais.
"""

from __future__ import annotations

import argparse
import csv
import os
from pathlib import Path

os.environ.setdefault("PYSPARK_PYTHON", "python3")
os.environ.setdefault("PYSPARK_DRIVER_PYTHON", "python3")

from pyspark.sql import SparkSession  # noqa: E402


def build_spark_session(app_name: str = "sql_revenue") -> SparkSession:
    return (
        SparkSession.builder
        .appName(app_name)
        .master("local[*]")
        .config("spark.ui.enabled", "false")
        .config("spark.driver.host", "localhost")
        .config("spark.driver.bindAddress", "127.0.0.1")
        .getOrCreate()
    )


def revenue_by_category(spark: SparkSession, input_dir: str) -> list[tuple[str, float]]:
    """
    Calcula receita por categoria via Spark SQL.
    Retorna lista de (category, revenue) ordenada por category crescente.
    """
    input_path = Path(input_dir)

    events   = spark.read.parquet(str(input_path / "events.parquet"))
    products = spark.read.parquet(str(input_path / "products.parquet"))

    events.createOrReplaceTempView("events")
    products.createOrReplaceTempView("products")

    result_df = spark.sql("""
        SELECT
            p.category,
            SUM(e.price) AS revenue
        FROM events e
        JOIN products p ON e.product_id = p.product_id
        WHERE e.event_type = 'purchase'
        GROUP BY p.category
        ORDER BY p.category ASC
    """)

    return [(row["category"], float(row["revenue"])) for row in result_df.collect()]


def main() -> None:
    parser = argparse.ArgumentParser(description="sql revenue by category")
    parser.add_argument("--input",  required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    spark = build_spark_session()
    try:
        results = revenue_by_category(spark, args.input)
    finally:
        spark.stop()

    with output_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["category", "revenue"])
        for category, revenue in results:
            writer.writerow([category, f"{revenue:.2f}"])


if __name__ == "__main__":
    main()
