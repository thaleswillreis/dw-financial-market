import uuid
from datetime import datetime

from pyspark.sql import SparkSession

from market_data.utils.audit import add_audit_columns
from market_data.utils.logging import get_logger
from market_data.utils.spark import get_spark_session
from .downloader import IbovQuotesDownloader
from .transformer import IbovQuotesTransformer

logger = get_logger(__name__)

BRONZE_NAMESPACE = "bronze"
LIST_TABLE = "ibov_list"
QUOTES_TABLE = "ibov_quotes"
SOURCE_NAME = "yfinance"

# Usado apenas quando a tabela ainda não existe (primeira execução / carga histórica).
DEFAULT_START_DATE = "2025-01-01"


class IbovQuotesService:
    def __init__(self) -> None:
        # O yfinance usa data final exclusiva, portanto usamos o dia de hoje
        self.end_date = datetime.now().strftime("%Y-%m-%d")

    def _get_start_date(self, spark: SparkSession, full_table_name: str) -> tuple[str, bool]:
        """Determina a data inicial da busca e se a tabela já existe.

        Busca a partir da própria última data já gravada (sem somar +1 dia),
        pois o pregão do dia corrente pode ser atualizado várias vezes ao
        longo do dia (a DAG bronze_ibov_quotes roda a cada 30 minutos).
        """
        if not spark.catalog.tableExists(full_table_name):
            logger.info(
                "Tabela %s ainda não existe. Realizando carga histórica completa.",
                full_table_name,
            )
            return DEFAULT_START_DATE, False

        max_date = spark.sql(f"SELECT MAX(date) AS max_date FROM {full_table_name}").collect()[0]["max_date"]

        if max_date is None:
            logger.info("Tabela %s está vazia. Realizando carga histórica completa.", full_table_name)
            return DEFAULT_START_DATE, True

        start_date = max_date.strftime("%Y-%m-%d")
        logger.info("Última data já carregada: %s. Buscando a partir dela.", start_date)
        return start_date, True

    def run(self) -> None:
        spark = get_spark_session("ibov_quotes_bronze_ingestion")
        try:
            list_table = f"lakehouse.{BRONZE_NAMESPACE}.{LIST_TABLE}"
            quotes_table = f"lakehouse.{BRONZE_NAMESPACE}.{QUOTES_TABLE}"

            carteira = spark.sql(f"SELECT codigo FROM {list_table}").toPandas()
            if carteira.empty:
                logger.error("Nenhum ticker encontrado na tabela %s.", list_table)
                return

            tickers = [f"{code}.SA" for code in carteira["codigo"].tolist()]

            start_date, table_exists = self._get_start_date(spark, quotes_table)

            downloader = IbovQuotesDownloader()
            raw_quotes = downloader.download(tickers, start_date, self.end_date)

            if raw_quotes.empty:
                logger.warning("Nenhum dado novo retornado pelo yfinance a partir de %s.", start_date)
                return

            transformer = IbovQuotesTransformer()
            quotes_long = transformer.to_long(raw_quotes)
            quotes_long["date"] = quotes_long["date"].dt.tz_localize(None)

            batch_id = str(uuid.uuid4())

            spark_df = spark.createDataFrame(quotes_long)
            spark_df = add_audit_columns(spark_df, source=SOURCE_NAME, batch_id=batch_id)

            if not table_exists:
                spark_df.writeTo(quotes_table).using("iceberg").createOrReplace()
                logger.info(
                    "Tabela Iceberg '%s' criada com carga inicial (%d linhas, batch_id=%s)",
                    quotes_table,
                    spark_df.count(),
                    batch_id,
                )
            else:
                spark_df.createOrReplaceTempView("quotes_updates")
                spark.sql(
                    f"""
                    MERGE INTO {quotes_table} t
                    USING quotes_updates u
                    ON t.date = u.date AND t.ticker = u.ticker
                    WHEN MATCHED THEN UPDATE SET *
                    WHEN NOT MATCHED THEN INSERT *
                    """
                )
                logger.info(
                    "Tabela Iceberg '%s' atualizada via MERGE (%d linhas processadas, batch_id=%s)",
                    quotes_table,
                    spark_df.count(),
                    batch_id,
                )
        finally:
            spark.stop()


if __name__ == "__main__":
    from dotenv import load_dotenv

    load_dotenv()

    IbovQuotesService().run()