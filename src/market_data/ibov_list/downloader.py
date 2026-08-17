import time
from pathlib import Path
from typing import Optional

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from market_data.utils.logging import get_logger

logger = get_logger(__name__)


class IbovListDownloader:
    def __init__(self, download_dir: Path) -> None:
        self.download_dir = download_dir
        self.driver: Optional[WebDriver] = None

    def setup_driver(self) -> None:
        options = Options()
        # Usa o novo modo headless para garantir suporte a downloads no Chrome
        options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--window-size=1920,1080")
        
        options.add_experimental_option(
            "prefs",
            {
                "download.default_directory": str(self.download_dir.resolve()),
                "download.prompt_for_download": False,
                "download.directory_upgrade": True,
                "safebrowsing.enabled": True,
            },
        )

        # O Selenium 4.6+ gerencia o driver nativamente
        self.driver = webdriver.Chrome(options=options)

    def download(self) -> None:
        if not self.driver:
            raise RuntimeError("Driver não inicializado")

        url = "https://sistemaswebb3-listados.b3.com.br/indexPage/day/IBOV?language=pt-br"

        logger.info("Acessando página da B3")
        self.driver.get(url)

        try:
            # Espera até 20s para encontrar o botão de Download via texto "Download"
            wait = WebDriverWait(self.driver, 20)
            button = wait.until(
                EC.element_to_be_clickable((By.LINK_TEXT, "Download"))
            )
            button.click()
            logger.info("Download iniciado")
        except Exception as exc:
            raise RuntimeError("Erro ao acionar download na B3") from exc

    def close(self) -> None:
        if self.driver:
            self.driver.quit()