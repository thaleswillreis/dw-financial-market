import streamlit as st

from market_data.utils.spark import get_spark_session


@st.cache_resource
def get_cached_spark_session():
    """Mantém uma única SparkSession viva entre as interações do usuário
    no Streamlit, evitando o custo de reiniciar a JVM a cada clique.
    """
    return get_spark_session("streamlit_dashboard")