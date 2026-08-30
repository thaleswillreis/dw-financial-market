import pandas as pd

from market_data.ibov_quotes import downloader as downloader_module
from market_data.ibov_quotes.downloader import IbovQuotesDownloader


def _fake_yf_download(tickers, start, end, auto_adjust, actions, progress, threads):
    dates = pd.to_datetime(["2026-08-20"])
    columns = pd.MultiIndex.from_tuples([("Close", t) for t in tickers])
    return pd.DataFrame([[10.0] * len(tickers)], index=dates, columns=columns)


def test_download_remove_tickers_duplicados(monkeypatch):
    monkeypatch.setattr(downloader_module.yf, "download", _fake_yf_download)

    df = IbovQuotesDownloader().download(
        tickers=["ABEV3.SA", "ABEV3.SA", "ALOS3.SA"],
        start_date="2026-08-20",
        end_date="2026-08-21",
        chunk_size=20,
    )

    assert list(df.columns).count(("Close", "ABEV3.SA")) == 1


def test_download_processa_em_lotes_conforme_chunk_size(monkeypatch):
    calls = []

    def _tracking_yf_download(tickers, **kwargs):
        calls.append(list(tickers))
        return _fake_yf_download(tickers, **kwargs)

    monkeypatch.setattr(downloader_module.yf, "download", _tracking_yf_download)

    tickers = [f"T{i}.SA" for i in range(5)]
    IbovQuotesDownloader().download(
        tickers=tickers, start_date="x", end_date="y", chunk_size=2
    )

    assert len(calls) == 3  # 5 tickers em lotes de 2 -> 3 chamadas
    assert calls[0] == tickers[0:2]
    assert calls[2] == tickers[4:5]


def test_download_retorna_dataframe_vazio_quando_sem_dados(monkeypatch):
    monkeypatch.setattr(downloader_module.yf, "download", lambda *a, **k: pd.DataFrame())

    df = IbovQuotesDownloader().download(tickers=["ABEV3.SA"], start_date="x", end_date="y")

    assert df.empty