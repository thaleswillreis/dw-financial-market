import pandas as pd

from market_data.ibov_quotes.transformer import IbovQuotesTransformer


def _build_raw_quotes() -> pd.DataFrame:
    dates = pd.to_datetime(["2026-08-20", "2026-08-21"])
    dates.name = "Date"  # replica o nome do índice retornado pelo yfinance

    columns = pd.MultiIndex.from_tuples(
        [
            ("Close", "ABEV3.SA"),
            ("Close", "ALOS3.SA"),
            ("Open", "ABEV3.SA"),
            ("Open", "ALOS3.SA"),
        ]
    )
    data = [
        [14.90, 25.15, 14.80, 25.00],
        [15.00, None, 14.95, None],  # ALOS3 não negociado no segundo dia
    ]
    return pd.DataFrame(data, index=dates, columns=columns)


def test_to_long_gera_colunas_esperadas():
    df_long = IbovQuotesTransformer().to_long(_build_raw_quotes())

    assert list(df_long.columns) == ["date", "ticker", "open", "close"]


def test_to_long_remove_sufixo_sa_do_ticker():
    df_long = IbovQuotesTransformer().to_long(_build_raw_quotes())

    assert not any(t.endswith(".SA") for t in df_long["ticker"])
    assert set(df_long["ticker"]) == {"ABEV3", "ALOS3"}


def test_to_long_descarta_linhas_sem_preco_de_fechamento():
    df_long = IbovQuotesTransformer().to_long(_build_raw_quotes())

    alos_rows = df_long[df_long["ticker"] == "ALOS3"]
    assert len(alos_rows) == 1