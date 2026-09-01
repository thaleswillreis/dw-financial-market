"""API de consulta aos dados do Lakehouse (camadas Silver e Gold).

Usa PyIceberg (sem JVM) para leituras pontuais de baixa latência —
diferente do PySpark, usado no processamento em lote das camadas
Bronze/Silver/Gold.
"""

from datetime import date

import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from api.iceberg_client import get_catalog

app = FastAPI(
    title="dw-financial-market API",
    description="Consulta a dados de mercado do Ibovespa processados pelo pipeline Medallion.",
    version="1.0.0",
)


class TickerSummary(BaseModel):
    ticker: str
    acao: str | None
    date: date
    close: float
    daily_return: float | None
    cumulative_return: float | None
    volatility_21d: float | None


class TickerHistoryPoint(BaseModel):
    date: date
    close: float
    daily_return: float | None
    cumulative_return: float | None
    volatility_21d: float | None


def _normalize_ticker(codigo: str) -> str:
    return codigo.strip().upper()


def _load_gold_returns(ticker: str) -> pd.DataFrame:
    catalog = get_catalog()
    table = catalog.load_table("gold.ibov_returns")
    df = table.scan(row_filter=f"ticker == '{ticker}'").to_pandas()
    return df.sort_values("date")


def _load_company_name(ticker: str) -> str | None:
    catalog = get_catalog()
    table = catalog.load_table("silver.ibov_list")
    df = table.scan(row_filter=f"codigo == '{ticker}'").to_pandas()
    if df.empty:
        return None
    return df.iloc[0]["acao"]


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/ticker/{codigo}", response_model=TickerSummary)
def get_ticker_summary(codigo: str) -> TickerSummary:
    ticker = _normalize_ticker(codigo)
    df = _load_gold_returns(ticker)

    if df.empty:
        raise HTTPException(status_code=404, detail=f"Nenhum dado encontrado para o ticker '{ticker}'.")

    latest = df.iloc[-1]
    return TickerSummary(
        ticker=ticker,
        acao=_load_company_name(ticker),
        date=latest["date"],
        close=latest["close"],
        daily_return=latest["daily_return"],
        cumulative_return=latest["cumulative_return"],
        volatility_21d=latest["volatility_21d"],
    )


@app.get("/ticker/{codigo}/historico", response_model=list[TickerHistoryPoint])
def get_ticker_history(codigo: str) -> list[TickerHistoryPoint]:
    ticker = _normalize_ticker(codigo)
    df = _load_gold_returns(ticker)

    if df.empty:
        raise HTTPException(status_code=404, detail=f"Nenhum dado encontrado para o ticker '{ticker}'.")

    return [
        TickerHistoryPoint(
            date=row["date"],
            close=row["close"],
            daily_return=row["daily_return"],
            cumulative_return=row["cumulative_return"],
            volatility_21d=row["volatility_21d"],
        )
        for _, row in df.iterrows()
    ]