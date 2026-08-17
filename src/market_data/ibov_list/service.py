import time
from pathlib import Path

from market_data.utils.logging import get_logger
from .config import get_file_path
from .downloader import IbovListDownloader

logger = get_logger(__name__)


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
                # Ignora arquivos temporários de download do Chrome (.crdownload)
                if file.suffix == ".crdownload":
                    continue
                if file.name.startswith("IBOVDia") and file.suffix == ".csv":
                    file.rename(self.file_path)
                    logger.info("Arquivo salvo como %s", self.file_path.name)
                    return
            time.sleep(1)

        raise FileNotFoundError("Timeout: Arquivo IBOVDia*.csv não encontrado após download")

    def update(self) -> Path:
        logger.info("Atualizando carteira teórica do Ibovespa")

        self._cleanup_old_file()

        downloader = IbovListDownloader(self.download_dir)
        downloader.setup_driver()

        try:
            downloader.download()
            self._rename_downloaded_file()
        finally:
            downloader.close()

        logger.info("Atualização concluída")
        return self.file_path