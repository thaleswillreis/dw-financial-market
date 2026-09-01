from datetime import date, datetime

from pyspark.sql.types import (
    DateType,
    DoubleType,
    LongType,
    StringType,
    StructField,
    StructType,
    TimestampType,
)

from market_data.silver.ibov_quotes import SilverIbovQuotesService

BRONZE_SCHEMA = StructType(
    [
        StructField("date", DateType(), True),
        StructField("ticker", StringType(), True),
        StructField("open", DoubleType(), True),
        StructField("high", DoubleType(), True),
        StructField("low", DoubleType(), True),
        StructField("close", DoubleType(), True),
        StructField("volume", LongType(), True),
        StructField("dividends", DoubleType(), True),
        StructField("stock_splits", DoubleType(), True),
        StructField("source", StringType(), True),
        StructField("ingested_at", TimestampType(), True),
        StructField("batch_id", StringType(), True),
    ]
)


def _bronze_row(ticker, close, ingested_at, **overrides):
    base = dict(
        date=date(2026, 8, 20),
        ticker=ticker,
        open=None,
        high=None,
        low=None,
        close=close,
        volume=None,
        dividends=None,
        stock_splits=None,
        source="yfinance",
        ingested_at=ingested_at,
        batch_id="batch-1",
    )
    base.update(overrides)
    return tuple(base[field.name] for field in BRONZE_SCHEMA.fields)


def test_transform_mantem_apenas_o_registro_mais_recente_por_dia_e_ticker(spark):
    bronze_df = spark.createDataFrame(
        [
            _bronze_row("ABEV3", 14.5, datetime(2026, 8, 20, 10, 0)),
            _bronze_row("ABEV3", 14.9, datetime(2026, 8, 20, 16, 0)),
        ],
        schema=BRONZE_SCHEMA,
    )

    linhas = SilverIbovQuotesService.transform(bronze_df).collect()

    assert len(linhas) == 1
    assert linhas[0]["close"] == 14.9


def test_transform_tolera_valores_nulos_em_colunas_nao_criticas(spark):
    bronze_df = spark.createDataFrame(
        [_bronze_row("XYZ34", 10.0, datetime(2026, 8, 20, 10, 0))], schema=BRONZE_SCHEMA
    )

    row = SilverIbovQuotesService.transform(bronze_df).collect()[0]

    assert row["close"] == 10.0
    assert row["open"] is None
    assert row["volume"] is None