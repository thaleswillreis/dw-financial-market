import plotly.graph_objects as go
import streamlit as st

from dashboard.utils.spark_client import get_cached_spark_session

st.set_page_config(page_title="Visão Geral", layout="wide")
st.title("Visão Geral por Ativo")

spark = get_cached_spark_session()


@st.cache_data(ttl=300)
def load_tickers():
    return spark.sql(
        "SELECT DISTINCT codigo, acao FROM lakehouse.silver.ibov_list ORDER BY codigo"
    ).toPandas()


@st.cache_data(ttl=300)
def load_ticker_data(ticker: str):
    quotes = spark.sql(
        f"""
        SELECT date, open, high, low, close
        FROM lakehouse.silver.ibov_quotes
        WHERE ticker = '{ticker}'
        ORDER BY date
        """
    ).toPandas()
    returns = spark.sql(
        f"""
        SELECT date, daily_return, cumulative_return, volatility_21d
        FROM lakehouse.gold.ibov_returns
        WHERE ticker = '{ticker}'
        ORDER BY date
        """
    ).toPandas()
    return quotes, returns


tickers_df = load_tickers()

if tickers_df.empty:
    st.warning("Nenhum ativo disponível ainda. Rode as DAGs Bronze/Silver primeiro.")
else:
    tickers_df["label"] = tickers_df["codigo"] + " — " + tickers_df["acao"]
    selected_label = st.selectbox("Selecione um ativo", tickers_df["label"])
    selected_ticker = tickers_df.loc[tickers_df["label"] == selected_label, "codigo"].iloc[0]

    quotes, returns = load_ticker_data(selected_ticker)

    if quotes.empty:
        st.warning("Nenhum dado disponível para este ativo.")
    else:
        st.subheader(selected_label)

        candlestick = go.Figure(
            data=[
                go.Candlestick(
                    x=quotes["date"],
                    open=quotes["open"],
                    high=quotes["high"],
                    low=quotes["low"],
                    close=quotes["close"],
                )
            ]
        )
        candlestick.update_layout(title="Preço (OHLC)", xaxis_title="Data", yaxis_title="Preço (R$)")
        st.plotly_chart(candlestick, use_container_width=True)

        col1, col2 = st.columns(2)
        with col1:
            fig_return = go.Figure()
            fig_return.add_trace(
                go.Scatter(x=returns["date"], y=returns["cumulative_return"], mode="lines", name="Retorno Acumulado")
            )
            fig_return.update_layout(title="Retorno Acumulado", xaxis_title="Data", yaxis_title="Retorno")
            st.plotly_chart(fig_return, use_container_width=True)
        with col2:
            fig_vol = go.Figure()
            fig_vol.add_trace(
                go.Scatter(x=returns["date"], y=returns["volatility_21d"], mode="lines", name="Volatilidade 21d")
            )
            fig_vol.update_layout(
                title="Volatilidade (21 pregões)", xaxis_title="Data", yaxis_title="Desvio-padrão do retorno diário"
            )
            st.plotly_chart(fig_vol, use_container_width=True)