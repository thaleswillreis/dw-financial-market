from datetime import datetime

from pyspark.sql.types import StringType, StructField, StructType, TimestampType

from market_data.silver.ibov_list import SilverIbovListService

BRONZE_SCHEMA = StructType(
    [
        StructField("codigo", StringType(), True),
        StructField("acao", StringType(), True),
        StructField("tipo", StringType(), True),
        StructField("qtde_teorica", StringType(), True),
        StructField("peso", StringType(), True),
        StructField("source", StringType(), True),
        StructField("ingested_at", TimestampType(), True),
        StructField("batch_id", StringType(), True),
    ]
)


def _bronze_row(codigo, tipo, qtde_teorica, peso):
    return (codigo, "Empresa Teste", tipo, qtde_teorica, peso, "b3_scraping", datetime(2026, 8, 30, 9, 0), "batch-1")


def test_transform_converte_qtde_teorica_e_peso_para_numerico(spark):
    bronze_df = spark.createDataFrame(
        [_bronze_row("ALOS3", "ON      NM", "478.558.715", "0,523")], schema=BRONZE_SCHEMA
    )

    row = SilverIbovListService.transform(bronze_df).collect()[0]

    assert row["qtde_teorica"] == 478558715
    assert row["peso"] == 0.523
    assert row["tipo"] == "ON NM"


def test_transform_mantem_apenas_colunas_esperadas(spark):
    bronze_df = spark.createDataFrame(
        [_bronze_row("ABEV3", "ON", "4.273.841.357", "2,734")], schema=BRONZE_SCHEMA
    )

    silver_df = SilverIbovListService.transform(bronze_df)

    assert set(silver_df.columns) == {
        "codigo",
        "acao",
        "tipo",
        "qtde_teorica",
        "peso",
        "source",
        "processed_at",
    }