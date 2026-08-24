import pandas as pd
import yfinance as yf
from market_data.utils.logging import get_logger

logger = get_logger(__name__)


class IbovQuotesDownloader:
    def download(
        self,
        tickers: list[str],
        start_date: str,
        end_date: str,
        chunk_size: int = 20,
    ) -> pd.DataFrame:

        logger.info("Baixando cotações de %s ativos em blocos...", len(tickers))

        unique_tickers = list(dict.fromkeys(tickers))
        dfs = []

        # Baixa os lotes de cotações
        for i in range(0, len(unique_tickers), chunk_size):
            chunk = unique_tickers[i : i + chunk_size]

            data = yf.download(
                tickers=chunk,
                start=start_date,
                end=end_date,
                auto_adjust=True,
                actions=True,  # Garante o retorno de Dividends e Stock Splits
                progress=False,
                threads=True,
            )

            if not data.empty:
                dfs.append(data)

        if not dfs:
            return pd.DataFrame()

        # Consolida todos os lotes baixados em um único DataFrame
        df_final = pd.concat(dfs, axis=1)
        return df_final