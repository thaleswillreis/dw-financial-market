import time
import uuid
from pathlib import Path

from market_data.utils.audit import add_audit_columns
from market_data.utils.logging import get_logger
from market_data.utils.metrics import PipelineMetrics
from market_data.utils.spark import get_spark_session

from .config import get_file_path
from .downloader import IbovListDownloader
from .reader import IbovListReader

logger = get_logger(__name__)

BRONZE_NAMESPACE = "bronze"
BRONZE_TABLE = "ibov_list"
SOURCE_NAME = "b3_scraping"


class IbovListService:
    def __init__(self, file_name: str = "IBOV_LIST.csv") -> None:
        self.file_path: Path = get_file_path(file_name)
        self.download_dir: Path = self.file_path.parent

    def _cleanup_old_file(self) -> None:
        if self.file_path.exists():
            self.file_path.unlink()
            logger.info("Arquivo antigo removido")

    def _rename_downloaded_file(self, timeout: int = 30) -> None:
        """Aguarda a conclusão do download e renomeia o arquivo."""
        start_time = time.time()

        while time.time() - start_time < timeout:
            for file in self.download_dir.iterdir():
                if file.suffix == ".crdownload":
                    continue
                if file.name.startswith("IBOVDia") and file.suffix == ".csv":
                    file.rename(self.file_path)
                    logger.info("Arquivo salvo como %s", self.file_path.name)
                    return
            time.sleep(1)

        raise FileNotFoundError("Timeout: Arquivo IBOVDia*.csv não encontrado após download")

    def update(self) -> None:
        with PipelineMetrics("bronze_ibov_list") as metrics:
            logger.info("Atualizando carteira teórica do Ibovespa")

            self._cleanup_old_file()

            downloader = IbovListDownloader(self.download_dir)
            downloader.setup_driver()

            try:
                downloader.download()
                self._rename_downloaded_file()
            finally:
                downloader.close()

            reader = IbovListReader(self.file_path)
            carteira = reader.read()

            batch_id = str(uuid.uuid4())

            spark = get_spark_session("ibov_list_bronze_ingestion")
            try:
                spark_df = spark.createDataFrame(carteira)
                spark_df = add_audit_columns(spark_df, source=SOURCE_NAME, batch_id=batch_id)

                full_table_name = f"lakehouse.{BRONZE_NAMESPACE}.{BRONZE_TABLE}"
                spark.sql(f"CREATE NAMESPACE IF NOT EXISTS lakehouse.{BRONZE_NAMESPACE}")

                spark_df.writeTo(full_table_name).using("iceberg").createOrReplace()

                row_count = spark_df.count()
                metrics.record_rows(row_count)

                logger.info(
                    "Tabela Iceberg '%s' gravada com sucesso (%d linhas, batch_id=%s)",
                    full_table_name,
                    row_count,
                    batch_id,
                )
            finally:
                spark.stop()

            logger.info("Atualização concluída")


if __name__ == "__main__":
    from dotenv import load_dotenv

    load_dotenv()

    service = IbovListService()
    service.update()