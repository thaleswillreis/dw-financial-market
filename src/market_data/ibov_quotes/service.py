import uuid
from datetime import datetime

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


class IbovQuotesService:
    def __init__(self, start_date: str = "2025-01-01") -> None:
        self.start_date = start_date
        # O yfinance usa data final exclusiva, portanto usamos o dia de hoje
        self.end_date = datetime.now().strftime("%Y-%m-%d")

    def run(self) -> None:
        spark = get_spark_session("ibov_quotes_bronze_ingestion")
        try:
            list_table = f"lakehouse.{BRONZE_NAMESPACE}.{LIST_TABLE}"
            carteira = spark.sql(f"SELECT codigo FROM {list_table}").toPandas()

            if carteira.empty:
                logger.error("Nenhum ticker encontrado na tabela %s.", list_table)
                return

            tickers = [f"{code}.SA" for code in carteira["codigo"].tolist()]

            downloader = IbovQuotesDownloader()
            raw_quotes = downloader.download(tickers, self.start_date, self.end_date)

            if raw_quotes.empty:
                logger.error("Nenhum dado retornado pelo yfinance.")
                return

            transformer = IbovQuotesTransformer()
            quotes_long = transformer.to_long(raw_quotes)

            # Remove timezone da coluna de data para evitar ambiguidade na
            # conversão pandas -> Spark -> Iceberg.
            quotes_long["date"] = quotes_long["date"].dt.tz_localize(None)

            batch_id = str(uuid.uuid4())

            spark_df = spark.createDataFrame(quotes_long)
            spark_df = add_audit_columns(spark_df, source=SOURCE_NAME, batch_id=batch_id)

            full_table_name = f"lakehouse.{BRONZE_NAMESPACE}.{QUOTES_TABLE}"
            spark_df.writeTo(full_table_name).using("iceberg").createOrReplace()

            logger.info(
                "Tabela Iceberg '%s' gravada com sucesso (%d linhas, batch_id=%s)",
                full_table_name,
                spark_df.count(),
                batch_id,
            )
        finally:
            spark.stop()


if __name__ == "__main__":
    from dotenv import load_dotenv

    load_dotenv()

    service = IbovQuotesService(start_date="2025-01-01")
    service.run()