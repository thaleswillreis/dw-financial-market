import plotly.graph_objects as go
import streamlit as st

from dashboard.utils.spark_client import get_cached_spark_session

st.set_page_config(page_title="Top 10 - 6 Meses", layout="wide")
st.title("Top 10 — Maior Valorização Acumulada (Últimos 6 Meses)")

spark = get_cached_spark_session()


@st.cache_data(ttl=300)
def load_top10_6m():
    ranking = spark.sql(
        """
        WITH janela AS (
            SELECT date_sub(MAX(date), 182) AS data_inicio
            FROM lakehouse.gold.ibov_returns
        ),
        base AS (
            SELECT r.ticker, r.date, r.close
            FROM lakehouse.gold.ibov_returns r, janela j
            WHERE r.date >= j.data_inicio
        ),
        extremos AS (
            SELECT
                ticker,
                FIRST_VALUE(close) OVER (PARTITION BY ticker ORDER BY date) AS close_inicio,
                LAST_VALUE(close) OVER (
                    PARTITION BY ticker ORDER BY date
                    ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING
                ) AS close_fim
            FROM base
        )
        SELECT DISTINCT ticker, close_inicio, close_fim,
               (close_fim / close_inicio - 1) AS valorizacao_6m
        FROM extremos
        ORDER BY valorizacao_6m DESC
        LIMIT 10
        """
    ).toPandas()

    if ranking.empty:
        return ranking, None

    tickers_sql = ", ".join(f"'{t}'" for t in ranking["ticker"])
    serie = spark.sql(
        f"""
        WITH janela AS (
            SELECT date_sub(MAX(date), 182) AS data_inicio
            FROM lakehouse.gold.ibov_returns
        )
        SELECT r.ticker, r.date, r.close
        FROM lakehouse.gold.ibov_returns r, janela j
        WHERE r.date >= j.data_inicio AND r.ticker IN ({tickers_sql})
        ORDER BY r.ticker, r.date
        """
    ).toPandas()

    return ranking, serie


ranking, serie = load_top10_6m()

if ranking.empty:
    st.warning("Dados insuficientes para calcular o ranking do período.")
else:
    st.subheader("Tabela — Top 10")
    tabela = ranking.rename(
        columns={
            "ticker": "Ticker",
            "close_inicio": "Preço Inicial",
            "close_fim": "Preço Final",
            "valorizacao_6m": "Valorização",
        }
    )
    st.dataframe(tabela, use_container_width=True, hide_index=True)

    st.subheader("Desempenho ao Longo da Janela (indexado ao início = 0%)")
    fig = go.Figure()
    for ticker in ranking["ticker"]:
        dados_ticker = serie[serie["ticker"] == ticker].copy()
        preco_base = dados_ticker["close"].iloc[0]
        dados_ticker["retorno_indexado"] = dados_ticker["close"] / preco_base - 1
        fig.add_trace(go.Scatter(x=dados_ticker["date"], y=dados_ticker["retorno_indexado"], mode="lines", name=ticker))
    fig.update_layout(xaxis_title="Data", yaxis_title="Retorno desde o início da janela", legend_title="Ticker")
    st.plotly_chart(fig, use_container_width=True)

    st.caption(
        "Nota: a janela usa os últimos 182 dias corridos disponíveis na camada "
        "Gold, não necessariamente 6 meses de calendário completos, caso o "
        "histórico do projeto ainda não cubra esse período."
    )