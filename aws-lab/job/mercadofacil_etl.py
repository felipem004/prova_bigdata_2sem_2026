"""
Glue Job — MercadoFacil ETL: raw → silver → gold

Parâmetros de job (passados via --default_arguments no Terraform):
  --BUCKET_NAME    Nome do bucket S3
  --DATABASE_NAME  Nome do banco no Glue Catalog

Pode rodar localmente (modo local) definindo as variáveis de ambiente:
  BUCKET_NAME=local DATABASE_NAME=local LOCAL_INPUT=/caminho/para/dados LOCAL_OUTPUT=/caminho/saida
  python mercadofacil_etl.py

Camadas:
  raw    → arquivos brutos em s3://<bucket>/raw/
  silver → dados validados e tipados em s3://<bucket>/silver/
  gold   → tabelas de negócio em s3://<bucket>/gold/
  quarentena → registros rejeitados em s3://<bucket>/quarentena/
"""

from __future__ import annotations

import os
import sys
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Detecta modo de execução: Glue ou local
# ---------------------------------------------------------------------------

IS_GLUE = "GLUE_VERSION" in os.environ or "--JOB_NAME" in " ".join(sys.argv)

if IS_GLUE:
    from awsglue.transforms import *  # noqa: F401, F403
    from awsglue.utils import getResolvedOptions
    from pyspark.context import SparkContext
    from awsglue.context import GlueContext
    from awsglue.job import Job

    args = getResolvedOptions(sys.argv, ["JOB_NAME", "BUCKET_NAME", "DATABASE_NAME"])
    sc = SparkContext()
    glue_context = GlueContext(sc)
    spark = glue_context.spark_session
    job = Job(glue_context)
    job.init(args["JOB_NAME"], args)
    BUCKET = args["BUCKET_NAME"]
    DATABASE = args["DATABASE_NAME"]
    BASE_PATH = f"s3://{BUCKET}"
else:
    # Modo local: usa SparkSession padrão
    from pyspark.sql import SparkSession
    spark = (
        SparkSession.builder
        .appName("mercadofacil_etl_local")
        .master("local[*]")
        .config("spark.ui.enabled", "false")
        .config("spark.driver.host", "localhost")
        .config("spark.driver.bindAddress", "127.0.0.1")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")
    BUCKET   = os.environ.get("BUCKET_NAME", "local")
    DATABASE = os.environ.get("DATABASE_NAME", "local")
    BASE_PATH = os.environ.get("LOCAL_OUTPUT", "/tmp/mercadofacil_output")

from pyspark.sql import DataFrame
from pyspark.sql import functions as F
from pyspark.sql.types import (
    StructType, StructField, StringType, LongType, DoubleType, IntegerType
)

# ---------------------------------------------------------------------------
# Caminhos
# ---------------------------------------------------------------------------

RAW_PATH        = f"{BASE_PATH}/raw"
SILVER_PATH     = f"{BASE_PATH}/silver"
GOLD_PATH       = f"{BASE_PATH}/gold"
QUARENTENA_PATH = f"{BASE_PATH}/quarentena"

# ---------------------------------------------------------------------------
# Schemas esperados na raw
# ---------------------------------------------------------------------------

SCHEMA_EVENTS = StructType([
    StructField("event_id",   StringType(),  nullable=True),
    StructField("user_id",    LongType(),    nullable=True),
    StructField("product_id", LongType(),    nullable=True),
    StructField("event_type", StringType(),  nullable=True),
    StructField("price",      DoubleType(),  nullable=True),
    StructField("ts",         LongType(),    nullable=True),
])

SCHEMA_PRODUCTS = StructType([
    StructField("product_id", LongType(),   nullable=True),
    StructField("category",   StringType(), nullable=True),
    StructField("brand",      StringType(), nullable=True),
    StructField("price",      DoubleType(), nullable=True),
    StructField("title",      StringType(), nullable=True),
])

VALID_EVENT_TYPES = {"view", "add_to_cart", "purchase"}

# ---------------------------------------------------------------------------
# Funções auxiliares
# ---------------------------------------------------------------------------


def _separar_validos_rejeitados(
    df: DataFrame,
    condicao_valida: "Column",  # noqa: F821
    motivo: str,
) -> tuple[DataFrame, DataFrame]:
    """Separa o DataFrame em válidos e rejeitados com base na condição."""
    validos    = df.filter(condicao_valida)
    rejeitados = df.filter(~condicao_valida).withColumn("motivo_rejeicao", F.lit(motivo))
    return validos, rejeitados


def _gravar_parquet(df: DataFrame, path: str) -> None:
    """Grava um DataFrame como Parquet, sobrescrevendo."""
    df.write.mode("overwrite").parquet(path)
    logger.info("Gravado: %s (%d linhas)", path, df.count())


# ---------------------------------------------------------------------------
# Camada silver — events
# ---------------------------------------------------------------------------

def processar_silver_events(raw_path: str) -> None:
    logger.info("Silver events: lendo %s", raw_path)
    df = spark.read.schema(SCHEMA_EVENTS).parquet(raw_path)
    rejeitados_acumulados: list[DataFrame] = []

    # Regra 1: event_id não nulo
    df, rej = _separar_validos_rejeitados(
        df, F.col("event_id").isNotNull() & (F.col("event_id") != ""),
        "campo_nulo:event_id"
    )
    rejeitados_acumulados.append(rej)

    # Regra 2: deduplicação por event_id (mantém primeira ocorrência)
    # Usa monotonically_increasing_id para identificar a primeira linha de cada event_id.
    # O join é feito pelo nome da coluna (string) para evitar colunas duplicadas no resultado.
    df = df.withColumn("_row_num", F.monotonically_increasing_id())
    df_min = df.groupBy("event_id").agg(F.min("_row_num").alias("_min_row"))

    # Rejeitados: linhas cujo _row_num difere do mínimo do seu event_id
    rejeitados_dup = (
        df.join(df_min, on="event_id", how="inner")
          .filter(F.col("_row_num") != F.col("_min_row"))
          .drop("_row_num", "_min_row")
          .withColumn("motivo_rejeicao", F.lit("duplicata:event_id"))
    )
    rejeitados_acumulados.append(rejeitados_dup)

    # Válidos: somente a primeira ocorrência de cada event_id
    df = (
        df.join(df_min, on="event_id", how="inner")
          .filter(F.col("_row_num") == F.col("_min_row"))
          .drop("_row_num", "_min_row")
    )

    # Regra 3: user_id > 0
    df, rej = _separar_validos_rejeitados(
        df, F.col("user_id").isNotNull() & (F.col("user_id") > 0),
        "campo_nulo:user_id"
    )
    rejeitados_acumulados.append(rej)

    # Regra 4: product_id > 0
    df, rej = _separar_validos_rejeitados(
        df, F.col("product_id").isNotNull() & (F.col("product_id") > 0),
        "campo_nulo:product_id"
    )
    rejeitados_acumulados.append(rej)

    # Regra 5: event_type no domínio
    df, rej = _separar_validos_rejeitados(
        df, F.col("event_type").isin(list(VALID_EVENT_TYPES)),
        "event_type_invalido"
    )
    rejeitados_acumulados.append(rej)

    # Regra 6: price >= 0
    df, rej = _separar_validos_rejeitados(
        df, F.col("price").isNotNull() & (F.col("price") >= 0),
        "preco_negativo"
    )
    rejeitados_acumulados.append(rej)

    # Regra 7: ts > 0
    df, rej = _separar_validos_rejeitados(
        df, F.col("ts").isNotNull() & (F.col("ts") > 0),
        "campo_nulo:ts"
    )
    rejeitados_acumulados.append(rej)

    _gravar_parquet(df, f"{SILVER_PATH}/events")

    # Quarentena
    from functools import reduce
    rejeitados_todos = reduce(DataFrame.unionByName,
                              [r.select(*SCHEMA_EVENTS.fieldNames(), "motivo_rejeicao")
                               for r in rejeitados_acumulados if r.count() > 0],
                              None)
    if rejeitados_todos:
        _gravar_parquet(rejeitados_todos, f"{QUARENTENA_PATH}/events")


# ---------------------------------------------------------------------------
# Camada silver — products
# ---------------------------------------------------------------------------

def processar_silver_products(raw_path: str) -> None:
    logger.info("Silver products: lendo %s", raw_path)
    df = spark.read.schema(SCHEMA_PRODUCTS).parquet(raw_path)
    rejeitados_acumulados: list[DataFrame] = []

    # Nulos em product_id
    df, rej = _separar_validos_rejeitados(
        df, F.col("product_id").isNotNull() & (F.col("product_id") > 0),
        "campo_nulo:product_id"
    )
    rejeitados_acumulados.append(rej)

    # Deduplicação por product_id
    df = df.dropDuplicates(["product_id"])

    # Nulos em category
    df, rej = _separar_validos_rejeitados(
        df, F.col("category").isNotNull() & (F.col("category") != ""),
        "campo_nulo:category"
    )
    rejeitados_acumulados.append(rej)

    # price >= 0
    df, rej = _separar_validos_rejeitados(
        df, F.col("price").isNotNull() & (F.col("price") >= 0),
        "preco_negativo"
    )
    rejeitados_acumulados.append(rej)

    _gravar_parquet(df, f"{SILVER_PATH}/products")


# ---------------------------------------------------------------------------
# Camada gold
# ---------------------------------------------------------------------------

def processar_gold() -> None:
    logger.info("Gold: calculando receita por categoria")
    events   = spark.read.parquet(f"{SILVER_PATH}/events")
    products = spark.read.parquet(f"{SILVER_PATH}/products")

    events.createOrReplaceTempView("silver_events")
    products.createOrReplaceTempView("silver_products")

    # Tabela 1: receita por categoria (mesma regra do estágio sql)
    receita_cat = spark.sql("""
        SELECT
            p.category,
            ROUND(SUM(e.price), 2) AS revenue
        FROM silver_events e
        JOIN silver_products p ON e.product_id = p.product_id
        WHERE e.event_type = 'purchase'
        GROUP BY p.category
        ORDER BY p.category
    """)
    _gravar_parquet(receita_cat, f"{GOLD_PATH}/receita_por_categoria")
    logger.info("Gold receita_por_categoria:")
    receita_cat.show()

    # Tabela 2: funil de conversão por produto
    funil = spark.sql("""
        SELECT
            p.product_id,
            p.title,
            p.category,
            COUNT(*)                                            AS total_eventos,
            SUM(CASE WHEN e.event_type = 'purchase' THEN 1 ELSE 0 END) AS total_compras,
            ROUND(
                SUM(CASE WHEN e.event_type = 'purchase' THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
                2
            )                                                   AS taxa_conversao_pct,
            ROUND(SUM(CASE WHEN e.event_type = 'purchase' THEN e.price ELSE 0 END), 2) AS receita
        FROM silver_events e
        JOIN silver_products p ON e.product_id = p.product_id
        GROUP BY p.product_id, p.title, p.category
        ORDER BY receita DESC
    """)
    _gravar_parquet(funil, f"{GOLD_PATH}/funil_conversao")
    logger.info("Gold funil_conversao:")
    funil.show()


# ---------------------------------------------------------------------------
# Orquestração principal
# ---------------------------------------------------------------------------

def main() -> None:
    logger.info("Iniciando ETL MercadoFacil — bucket=%s", BUCKET)

    if IS_GLUE:
        events_path   = f"{RAW_PATH}/events.parquet"
        products_path = f"{RAW_PATH}/products.parquet"
    else:
        # Modo local: lê da entrada definida por LOCAL_INPUT
        local_input = os.environ.get("LOCAL_INPUT", "data/amostra")
        events_path   = f"{local_input}/events.parquet"
        products_path = f"{local_input}/products.parquet"

    processar_silver_events(events_path)
    processar_silver_products(products_path)
    processar_gold()

    logger.info("ETL concluído com sucesso.")

    if IS_GLUE:
        job.commit()


if __name__ == "__main__":
    main()
