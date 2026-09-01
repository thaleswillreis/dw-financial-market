"""Job da camada Gold: métricas de retorno e risco por ativo do Ibovespa
(lakehouse.silver.ibov_quotes -> lakehouse.gold.ibov_returns).

Métricas calculadas, todas particionadas por ticker e ordenadas por data:

- daily_return: retorno percentual em relação ao pregão anterior desse
  mesmo ticker (não ao dia de calendário anterior — por isso é robusto a
  ativos com negociação temporariamente suspensa: o cálculo compara
  sempre com o último fechamento válido, de onde quer que ele seja).
- cumulative_return: retorno acumulado desde o primeiro pregão disponível
  do ticker, calculado via exp(soma dos log-retornos) - 1 (equivalente a
  um produtório de (1 + retorno_diário), sem usar UDFs).
- volatility_21d: desvio padrão dos retornos diários nos últimos 21
  pregões (aprox. 1 mês útil). Só é calculada quando há de fato 21
  retornos diários disponíveis — permanece nula antes disso, em vez de
  usar uma janela parcial (mais rigoroso).
"""

from pyspark.sql import DataFrame, Window
from pyspark.sql import functions as F

from market_data.utils.logging import get_logger
from market_data.utils.metrics import PipelineMetrics
from market_data.utils.quality import assert_no_nulls, assert_not_empty, assert_unique
from market_data.utils.spark import get_spark_session

logger = get_logger(__name__)

SILVER_TABLE = "lakehouse.silver.ibov_quotes"
GOLD_TABLE = "lakehouse.gold.ibov_returns"

ROLLING_WINDOW_SIZE = 21  # pregões (aprox. 1 mês útil)


class GoldIbovReturnsService:
    @staticmethod
    def transform(silver_df: DataFrame) -> DataFrame:
        ticker_window = Window.partitionBy("ticker").orderBy("date")
        cumulative_window = ticker_window.rowsBetween(Window.unboundedPreceding, Window.currentRow)
        rolling_window = ticker_window.rowsBetween(-(ROLLING_WINDOW_SIZE - 1), Window.currentRow)

        df = silver_df.withColumn("prev_close", F.lag("close").over(ticker_window))

        df = df.withColumn(
            "daily_return",
            F.when(
                F.col("prev_close").isNotNull(),
                (F.col("close") - F.col("prev_close")) / F.col("prev_close"),
            ),
        )

        df = df.withColumn(
            "cumulative_return",
            F.when(
                F.col("daily_return").isNotNull(),
                F.exp(F.sum(F.log(F.col("daily_return") + F.lit(1.0))).over(cumulative_window)) - F.lit(1.0),
            ),
        )

        df = df.withColumn("_rolling_count", F.count("daily_return").over(rolling_window))
        df = df.withColumn(
            "volatility_21d",
            F.when(
                F.col("_rolling_count") >= ROLLING_WINDOW_SIZE,
                F.stddev("daily_return").over(rolling_window),
            ),
        )

        return df.withColumn("processed_at", F.current_timestamp()).select(
            "date",
            "ticker",
            "close",
            "daily_return",
            "cumulative_return",
            "volatility_21d",
            "processed_at",
        )

    def run(self) -> None:
        with PipelineMetrics("gold_ibov_returns") as metrics:
            spark = get_spark_session("gold_ibov_returns_transformation")
            try:
                silver_df = spark.table(SILVER_TABLE)
                gold_df = self.transform(silver_df)

                assert_not_empty(gold_df, GOLD_TABLE)
                assert_no_nulls(gold_df, ["date", "ticker", "close"], GOLD_TABLE)
                assert_unique(gold_df, ["date", "ticker"], GOLD_TABLE)

                spark.sql("CREATE NAMESPACE IF NOT EXISTS lakehouse.gold")
                gold_df.writeTo(GOLD_TABLE).using("iceberg").createOrReplace()

                row_count = gold_df.count()
                metrics.record_rows(row_count)

                logger.info(
                    "Tabela Iceberg '%s' gravada com sucesso (%d linhas)",
                    GOLD_TABLE,
                    row_count,
                )
            finally:
                spark.stop()


if __name__ == "__main__":
    from dotenv import load_dotenv

    load_dotenv()

    GoldIbovReturnsService().run()