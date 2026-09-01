"""Job da camada Silver: limpeza, tipagem e deduplicação das cotações do
Ibovespa (lakehouse.bronze.ibov_quotes -> lakehouse.silver.ibov_quotes).

Trata a regra de negócio: uma ação pode estar na carteira teórica do
Ibovespa mas ter suas negociações suspensas temporariamente (ex: fusão,
aquisição, reestruturação de dívida). Isso pode gerar cotações com campos
NULL. Colunas críticas (date, ticker, close) nunca podem ser nulas — o
pipeline falha se forem. Colunas tolerantes a nulo (open, high, low,
volume, dividends, stock_splits) podem ser nulas sem interromper a
gravação; ocorrências são apenas logadas como aviso.
"""

from pyspark.sql import DataFrame, Window
from pyspark.sql import functions as F

from market_data.utils.logging import get_logger
from market_data.utils.metrics import PipelineMetrics
from market_data.utils.quality import (
    assert_no_nulls,
    assert_not_empty,
    assert_unique,
    count_nulls,
)
from market_data.utils.spark import get_spark_session

logger = get_logger(__name__)

BRONZE_TABLE = "lakehouse.bronze.ibov_quotes"
SILVER_TABLE = "lakehouse.silver.ibov_quotes"

CRITICAL_COLUMNS = ["date", "ticker", "close"]
TOLERANT_COLUMNS = ["open", "high", "low", "volume", "dividends", "stock_splits"]


class SilverIbovQuotesService:
    @staticmethod
    def transform(bronze_df: DataFrame) -> DataFrame:
        window = Window.partitionBy("date", "ticker").orderBy(F.col("ingested_at").desc())
        deduped_df = (
            bronze_df.withColumn("_row_number", F.row_number().over(window))
            .filter(F.col("_row_number") == 1)
            .drop("_row_number")
        )

        return (
            deduped_df.withColumn("volume", F.col("volume").cast("long"))
            .withColumn("processed_at", F.current_timestamp())
            .select(
                "date",
                "ticker",
                "open",
                "high",
                "low",
                "close",
                "volume",
                "dividends",
                "stock_splits",
                "source",
                "processed_at",
            )
        )

    def run(self) -> None:
        with PipelineMetrics("silver_ibov_quotes") as metrics:
            spark = get_spark_session("silver_ibov_quotes_transformation")
            try:
                bronze_df = spark.table(BRONZE_TABLE)
                silver_df = self.transform(bronze_df)

                assert_not_empty(silver_df, SILVER_TABLE)
                assert_no_nulls(silver_df, CRITICAL_COLUMNS, SILVER_TABLE)
                assert_unique(silver_df, ["date", "ticker"], SILVER_TABLE)

                null_counts = count_nulls(silver_df, TOLERANT_COLUMNS)
                for column, count in null_counts.items():
                    if count > 0:
                        logger.warning(
                            "Coluna tolerante a nulo '%s' possui %d valor(es) nulo(s) "
                            "em %s (possível suspensão de negociação ou baixa liquidez).",
                            column,
                            count,
                            SILVER_TABLE,
                        )

                spark.sql("CREATE NAMESPACE IF NOT EXISTS lakehouse.silver")
                silver_df.writeTo(SILVER_TABLE).using("iceberg").createOrReplace()

                row_count = silver_df.count()
                metrics.record_rows(row_count)

                logger.info(
                    "Tabela Iceberg '%s' gravada com sucesso (%d linhas)",
                    SILVER_TABLE,
                    row_count,
                )
            finally:
                spark.stop()


if __name__ == "__main__":
    from dotenv import load_dotenv

    load_dotenv()

    SilverIbovQuotesService().run()