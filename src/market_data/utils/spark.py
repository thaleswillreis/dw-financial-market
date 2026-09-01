"""Fábrica de SparkSession configurada para o catálogo Iceberg REST do
projeto. Centraliza a configuração de conexão com o MinIO/Iceberg para
reaproveitamento entre o pipeline de ingestão, DAGs do Airflow e futuras
transformações Silver/Gold.
"""

import os

from dotenv import load_dotenv
from pyspark.sql import SparkSession

# override=True garante que o JAVA_HOME (e demais variáveis) do .env do
# projeto tenham prioridade sobre variáveis de mesmo nome já existentes no
# shell do sistema
load_dotenv(override=True)

ICEBERG_VERSION = "1.5.2"
SPARK_MINOR_VERSION = "3.5"

CATALOG_NAME = "lakehouse"
WAREHOUSE_PATH = "s3://lakehouse/warehouse"


def get_spark_session(app_name: str) -> SparkSession:
    """Cria uma SparkSession conectada ao catálogo Iceberg REST e ao MinIO.

    O endereço dos serviços muda dependendo de onde o código é executado:
    localmente (fora de containers), usa 'localhost'; dentro dos containers
    do Airflow, usa os nomes de serviço da rede do Docker Compose. Isso é
    controlado pela variável de ambiente RUNNING_IN_DOCKER.
    """
    running_in_docker = os.environ.get("RUNNING_IN_DOCKER", "false").lower() == "true"
    catalog_uri = "http://iceberg-rest:8181" if running_in_docker else "http://localhost:8181"
    s3_endpoint = "http://minio:9000" if running_in_docker else "http://localhost:9000"

    minio_user = os.environ["MINIO_ROOT_USER"]
    minio_password = os.environ["MINIO_ROOT_PASSWORD"]

    return (
        SparkSession.builder.appName(app_name)
        .config(
            "spark.jars.packages",
            f"org.apache.iceberg:iceberg-spark-runtime-{SPARK_MINOR_VERSION}_2.12:{ICEBERG_VERSION},"
            f"org.apache.iceberg:iceberg-aws-bundle:{ICEBERG_VERSION}",
        )
        .config("spark.sql.extensions", "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions")
        .config("spark.sql.defaultCatalog", CATALOG_NAME)
        .config(f"spark.sql.catalog.{CATALOG_NAME}", "org.apache.iceberg.spark.SparkCatalog")
        .config(f"spark.sql.catalog.{CATALOG_NAME}.catalog-impl", "org.apache.iceberg.rest.RESTCatalog")
        .config(f"spark.sql.catalog.{CATALOG_NAME}.uri", catalog_uri)
        .config(f"spark.sql.catalog.{CATALOG_NAME}.io-impl", "org.apache.iceberg.aws.s3.S3FileIO")
        .config(f"spark.sql.catalog.{CATALOG_NAME}.warehouse", WAREHOUSE_PATH)
        .config(f"spark.sql.catalog.{CATALOG_NAME}.s3.endpoint", s3_endpoint)
        .config(f"spark.sql.catalog.{CATALOG_NAME}.s3.path-style-access", "true")
        .config(f"spark.sql.catalog.{CATALOG_NAME}.s3.access-key-id", minio_user)
        .config(f"spark.sql.catalog.{CATALOG_NAME}.s3.secret-access-key", minio_password)
        .config(f"spark.sql.catalog.{CATALOG_NAME}.client.region", "us-east-1")
        # Mitigação de um bug de corrida raro e conhecido no HotSpot
        # (Symbol::decrement_refcount, "refcount underflow"), disparado pela
        # geração/compilação paralela de bytecode do Whole-Stage Codegen do
        # Spark. Desativá-lo tem custo de performance irrelevante dado o
        # volume de dados deste projeto (milhares, não milhões de linhas).
        .config("spark.sql.codegen.wholeStage", "false")
        # Volume pequeno de dados não justifica os 200 shuffle partitions
        # padrão do Spark — reduz também a concorrência de threads,
        # diminuindo ainda mais a chance de disparar a corrida acima.
        .config("spark.sql.shuffle.partitions", "4")
        .getOrCreate()
    )