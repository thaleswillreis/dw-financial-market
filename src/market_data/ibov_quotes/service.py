from datetime import datetime
from market_data.utils.logging import get_logger
from .config import get_ibov_list_path, get_quotes_output_path
from .downloader import IbovQuotesDownloader
from .reader import IbovListReader
from .transformer import IbovQuotesTransformer

logger = get_logger(__name__)


class IbovQuotesService:
    def __init__(self, start_date: str = "2025-01-01") -> None:
        self.start_date = start_date
        # O yfinance usa data final exclusiva, portanto usamos o dia de hoje
        self.end_date = datetime.now().strftime("%Y-%m-%d")

    def run(self) -> None:
        reader = IbovListReader(get_ibov_list_path())
        carteira = reader.read()

        tickers = [f"{code}.SA" for code in carteira["codigo"].tolist()]

        downloader = IbovQuotesDownloader()
        raw_quotes = downloader.download(tickers, self.start_date, self.end_date)

        if raw_quotes.empty:
            logger.error("Nenhum dado retornado pelo yfinance.")
            return

        transformer = IbovQuotesTransformer()
        quotes_long = transformer.to_long(raw_quotes)

        output_path = get_quotes_output_path()
        quotes_long.to_csv(output_path, index=False)

        logger.info("Arquivo salvo com sucesso em %s (%d linhas)", output_path, len(quotes_long))


if __name__ == "__main__":
    service = IbovQuotesService(start_date="2025-01-01")
    service.run()