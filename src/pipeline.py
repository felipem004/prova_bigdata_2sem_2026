"""
Estágio pipeline — execução integrada de todos os estágios anteriores.

Recebe um diretório com os arquivos brutos da amostra e gera
pipeline_summary.json com os resultados consolidados.

Chaves do JSON de saída:
  event_counts          → {event_type: count}             (stream)
  products_por_categoria→ {categoria: quantidade}          (nosql)
  usuarios_com_receita  → int: nº linhas revenue_by_user   (rdd)
  categorias_ranqueadas → lista de categorias por rank     (dw)
  top_category          → categoria de rank 1
  ml_accuracy           → float                            (ml)
  sentiment_counts      → {"neg": n, "neu": n, "pos": n}  (nlp)
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import tempfile
from pathlib import Path

os.environ.setdefault("PYSPARK_PYTHON", "python3")
os.environ.setdefault("PYSPARK_DRIVER_PYTHON", "python3")

# Importa as funções de cada estágio
from wordcount import wordcount as run_wordcount          # noqa: F401 (não usado no summary)
from stream    import process_stream
from nosql     import parse as nosql_parse, count_by_category
from ml        import train_and_evaluate
from nlp       import process_reviews
from dw        import rank_categories


def run_rdd_stage(input_path: str) -> int:
    """Executa o estágio RDD via Spark e retorna a quantidade de usuários com receita."""
    from pyspark import SparkConf, SparkContext

    conf = (
        SparkConf()
        .setAppName("pipeline_rdd")
        .setMaster("local[*]")
        .set("spark.ui.enabled", "false")
        .set("spark.driver.host", "localhost")
        .set("spark.driver.bindAddress", "127.0.0.1")
    )
    sc = SparkContext(conf=conf)
    try:
        import json as _json
        rdd = (
            sc.textFile(input_path)
              .map(_json.loads)
              .filter(lambda e: e["event_type"] == "purchase")
              .map(lambda e: (int(e["user_id"]), float(e["price"])))
              .reduceByKey(lambda a, b: a + b)
        )
        count = rdd.count()
    finally:
        sc.stop()
    return count


def run_sql_stage(input_dir: str) -> list[tuple[str, float]]:
    """Executa o estágio SQL via Spark e retorna (category, revenue) ordenado."""
    from pyspark.sql import SparkSession

    spark = (
        SparkSession.builder
        .appName("pipeline_sql")
        .master("local[*]")
        .config("spark.ui.enabled", "false")
        .config("spark.driver.host", "localhost")
        .config("spark.driver.bindAddress", "127.0.0.1")
        .getOrCreate()
    )
    try:
        input_path = Path(input_dir)
        events   = spark.read.parquet(str(input_path / "events.parquet"))
        products = spark.read.parquet(str(input_path / "products.parquet"))
        events.createOrReplaceTempView("events")
        products.createOrReplaceTempView("products")
        result_df = spark.sql("""
            SELECT p.category, SUM(e.price) AS revenue
            FROM events e
            JOIN products p ON e.product_id = p.product_id
            WHERE e.event_type = 'purchase'
            GROUP BY p.category
            ORDER BY p.category ASC
        """)
        return [(r["category"], float(r["revenue"])) for r in result_df.collect()]
    finally:
        spark.stop()


def build_summary(input_dir: Path) -> dict:
    """Executa todos os estágios e monta o dicionário de resumo."""

    # --- stream ---
    event_counts_raw = process_stream(input_dir / "events.jsonl")
    event_counts = {k: int(v) for k, v in event_counts_raw.items()}

    # --- nosql ---
    source  = (input_dir / "products.json").read_text(encoding="utf-8")
    catalog = nosql_parse(source)
    products_por_categoria = count_by_category(catalog)

    # --- rdd ---
    usuarios_com_receita = run_rdd_stage(str(input_dir / "events.jsonl"))

    # --- sql → dw ---
    revenue_rows = run_sql_stage(str(input_dir))

    # Grava temporariamente o CSV de revenue_by_category para alimentar dw
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".csv", delete=False, encoding="utf-8", newline=""
    ) as tmp:
        tmp_path = Path(tmp.name)
        import csv as _csv
        writer = _csv.writer(tmp, lineterminator="\n")
        writer.writerow(["category", "revenue"])
        for cat, rev in revenue_rows:
            writer.writerow([cat, f"{rev:.2f}"])

    ranked = rank_categories(tmp_path)
    tmp_path.unlink()

    categorias_ranqueadas = [cat for cat, _, _ in ranked]
    top_category = categorias_ranqueadas[0] if categorias_ranqueadas else None

    # --- ml ---
    ml_accuracy = train_and_evaluate(input_dir / "features.parquet")

    # --- nlp ---
    nlp_rows = process_reviews(input_dir / "reviews.jsonl")
    sentiment_counts: dict[str, int] = {"neg": 0, "neu": 0, "pos": 0}
    for _, _, sent in nlp_rows:
        sentiment_counts[sent] += 1

    return {
        "event_counts":           event_counts,
        "products_por_categoria": products_por_categoria,
        "usuarios_com_receita":   usuarios_com_receita,
        "categorias_ranqueadas":  categorias_ranqueadas,
        "top_category":           top_category,
        "ml_accuracy":            ml_accuracy,
        "sentiment_counts":       sentiment_counts,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="pipeline integrado")
    parser.add_argument("--input",  required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    input_dir   = Path(args.input)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    summary = build_summary(input_dir)

    with output_path.open("w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, sort_keys=True)


if __name__ == "__main__":
    main()
