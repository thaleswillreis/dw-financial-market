import re

import pytest
from pyspark.sql import Row, SparkSession

from market_data.utils.audit import add_audit_columns


@pytest.fixture(scope="module")
def spark():
    session = SparkSession.builder.appName("test_audit").master("local[1]").getOrCreate()
    yield session
    session.stop()


def test_add_audit_columns_com_batch_id_fixo(spark):
    df = spark.createDataFrame([Row(id=1), Row(id=2)])

    resultado = add_audit_columns(df, source="yfinance", batch_id="batch-fixo")
    linhas = resultado.collect()

    assert all(row["source"] == "yfinance" for row in linhas)
    assert all(row["batch_id"] == "batch-fixo" for row in linhas)
    assert all(row["ingested_at"] is not None for row in linhas)


def test_add_audit_columns_gera_batch_id_quando_nao_informado(spark):
    df = spark.createDataFrame([Row(id=1)])
    batch_id = add_audit_columns(df, source="yfinance").collect()[0]["batch_id"]

    assert re.match(
        r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$", batch_id
    )