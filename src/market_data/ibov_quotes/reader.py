from pathlib import Path
import pandas as pd
from market_data.utils.logging import get_logger

logger = get_logger(__name__)


class IbovListReader:
    def __init__(self, file_path: Path) -> None:
        self.file_path = file_path

    # Lê o arquivo CSV da carteira IBOV e retorna um DataFrame limpo
    def read(self) -> pd.DataFrame:
        logger.info("Lendo carteira IBOV de %s", self.file_path)

        df = pd.read_csv(
            self.file_path,
            encoding="ISO-8859-1",
            delimiter=";",
            skiprows=2,
            skipfooter=2,
            header=None,
            engine="python",
        )

        # Elimina colunas fantasma no fim da linha
        df = df.dropna(how="all", axis=1)

        # Mapeia os nomes das colunas
        df.columns = ["codigo", "acao", "tipo", "qtde_teorica", "peso"]

        # Limpeza absoluta contra espaços comuns, non-breaking spaces (\xa0) e caracteres invisíveis
        df["codigo"] = (
            df["codigo"]
            .astype(str)
            .str.replace(r"[\s\xa0\u200b\ufeff]+", "", regex=True)
            .str.strip()
        )

        # Mantém apenas códigos com tamanho válido de ticker
        df = df[df["codigo"].str.len().between(4, 6)]

        return df