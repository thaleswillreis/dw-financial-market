"""Job da camada Silver: limpeza e tipagem da lista de tickers do
Ibovespa (lakehouse.bronze.ibov_list -> lakehouse.silver.ibov_list).
"""

from pyspark.sql import DataFrame
from pyspark.sql import functions as F

from market_data.utils.logging import get_logger
from market_data.utils.metrics import PipelineMetrics
from market_data.utils.quality import (
    assert_no_nulls,
    assert_not_empty,
    assert_positive,
    assert_unique,
)
from market_data.utils.spark import get_spark_session

logger = get_logger(__name__)

BRONZE_TABLE = "lakehouse.bronze.ibov_list"
SILVER_TABLE = "lakehouse.silver.ibov_list"


class SilverIbovListService:
    @staticmethod
    def transform(bronze_df: DataFrame) -> DataFrame:
        return (
            bronze_df.withColumn("tipo", F.trim(F.regexp_replace("tipo", r"\s+", " ")))
            .withColumn(
                "qtde_teorica",
                F.regexp_replace("qtde_teorica", r"\.", "").cast("long"),
            )
            .withColumn("peso", F.regexp_replace("peso", ",", ".").cast("double"))
            .withColumn("processed_at", F.current_timestamp())
            .select("codigo", "acao", "tipo", "qtde_teorica", "peso", "source", "processed_at")
        )

    def run(self) -> None:
        with PipelineMetrics("silver_ibov_list") as metrics:
            spark = get_spark_session("silver_ibov_list_transformation")
            try:
                bronze_df = spark.table(BRONZE_TABLE)
                silver_df = self.transform(bronze_df)

                assert_not_empty(silver_df, SILVER_TABLE)
                assert_no_nulls(silver_df, ["codigo", "qtde_teorica", "peso"], SILVER_TABLE)
                assert_unique(silver_df, ["codigo"], SILVER_TABLE)
                assert_positive(silver_df, "qtde_teorica", SILVER_TABLE)
                assert_positive(silver_df, "peso", SILVER_TABLE)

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

    SilverIbovListService().run()