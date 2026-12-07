"""
Estágio rdd — Spark RDD (API de mais baixo nível do Spark).

Calcula a receita por usuário a partir dos eventos de compra (purchase),
usando exclusivamente a API de RDD (transformações e ações explícitas).
A API estruturada (DataFrame/SQL) não é usada neste estágio.

Pipeline RDD:
  1. sc.textFile        → RDD[str]
  2. map(json.loads)    → RDD[dict]
  3. filter(purchase)   → RDD[dict]  (somente eventos de compra)
  4. map((user, price)) → RDD[(user_id, price)]
  5. reduceByKey(+)     → RDD[(user_id, total)]
  6. sortBy(user_id)    → RDD[(user_id, total)] ordenado
  7. collect()          → lista em driver

Saída: revenue_by_user.csv — cabeçalho user_id,revenue
Ordenação: user_id crescente (numérica). revenue com 2 casas decimais.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
from pathlib import Path

os.environ.setdefault("PYSPARK_PYTHON", "python3")
os.environ.setdefault("PYSPARK_DRIVER_PYTHON", "python3")

from pyspark import SparkConf, SparkContext  # noqa: E402


def build_spark_context(app_name: str = "rdd_revenue") -> SparkContext:
    conf = (
        SparkConf()
        .setAppName(app_name)
        .setMaster("local[*]")
        .set("spark.ui.enabled", "false")
        .set("spark.driver.host", "localhost")
        .set("spark.driver.bindAddress", "127.0.0.1")
    )
    return SparkContext(conf=conf)


def revenue_by_user(sc: SparkContext, input_path: str) -> list[tuple[int, float]]:
    """
    Calcula receita por usuário via RDD.
    Retorna lista de (user_id, revenue) ordenada por user_id crescente.
    """
    rdd = (
        sc.textFile(input_path)                           # RDD[str]
          .map(json.loads)                                # RDD[dict]
          .filter(lambda e: e["event_type"] == "purchase")  # somente compras
          .map(lambda e: (int(e["user_id"]), float(e["price"])))  # (user, price)
          .reduceByKey(lambda a, b: a + b)                # (user, total)
          .sortBy(lambda x: x[0])                        # ordena por user_id
    )
    return rdd.collect()


def main() -> None:
    parser = argparse.ArgumentParser(description="rdd revenue by user")
    parser.add_argument("--input",  required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    sc = build_spark_context()
    try:
        results = revenue_by_user(sc, args.input)
    finally:
        sc.stop()

    with output_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["user_id", "revenue"])
        for user_id, revenue in results:
            writer.writerow([user_id, f"{revenue:.2f}"])


if __name__ == "__main__":
    main()
