"""Utilitário para adicionar colunas de auditoria/rastreabilidade a
DataFrames Spark antes da gravação em tabelas Bronze do Lakehouse.
"""

import uuid

from pyspark.sql import DataFrame
from pyspark.sql import functions as F


def add_audit_columns(df: DataFrame, source: str, batch_id: str | None = None) -> DataFrame:
    """Adiciona ingested_at (timestamp da gravação), source (origem do
    dado) e batch_id (identificador único da execução) a um DataFrame.
    """
    batch_id = batch_id or str(uuid.uuid4())
    return (
        df.withColumn("ingested_at", F.current_timestamp())
        .withColumn("source", F.lit(source))
        .withColumn("batch_id", F.lit(batch_id))
    )