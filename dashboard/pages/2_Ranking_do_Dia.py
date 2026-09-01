import streamlit as st

from dashboard.utils.spark_client import get_cached_spark_session

st.set_page_config(page_title="Ranking do Dia", layout="wide")
st.title("Ranking do Pregão Mais Recente")

spark = get_cached_spark_session()


@st.cache_data(ttl=300)
def load_latest_ranking():
    return spark.sql(
        """
        WITH latest_date AS (
            SELECT MAX(date) AS max_date FROM lakehouse.gold.ibov_returns
        )
        SELECT r.ticker, l.acao, r.close, r.daily_return, r.volatility_21d
        FROM lakehouse.gold.ibov_returns r
        JOIN latest_date ld ON r.date = ld.max_date
        LEFT JOIN (SELECT DISTINCT codigo, acao FROM lakehouse.silver.ibov_list) l
            ON r.ticker = l.codigo
        """
    ).toPandas()


df = load_latest_ranking()

if df.empty:
    st.warning("Nenhum dado disponível ainda. Rode as DAGs Bronze/Silver/Gold primeiro.")
else:
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("🔼 Maiores Altas")
        st.dataframe(
            df.sort_values("daily_return", ascending=False).head(10)[["ticker", "acao", "close", "daily_return"]],
            use_container_width=True,
            hide_index=True,
        )

    with col2:
        st.subheader("🔽 Maiores Baixas")
        st.dataframe(
            df.sort_values("daily_return", ascending=True).head(10)[["ticker", "acao", "close", "daily_return"]],
            use_container_width=True,
            hide_index=True,
        )

    st.subheader("⚡ Maior Volatilidade (21 pregões)")
    st.dataframe(
        df.dropna(subset=["volatility_21d"]).sort_values("volatility_21d", ascending=False).head(10)[
            ["ticker", "acao", "close", "volatility_21d"]
        ],
        use_container_width=True,
        hide_index=True,
    )