import streamlit as st

st.set_page_config(page_title="Painel Ibovespa", layout="wide")

st.title("📊 Painel Ibovespa — dw-financial-market")
st.markdown(
    """
Bem-vindo ao painel de visualização deste projeto de portfólio.

Use o menu à esquerda para navegar entre as páginas:
- **Visão Geral**: candlestick, retorno acumulado e volatilidade de um ativo específico
- **Ranking do Dia**: maiores altas, baixas e volatilidades do pregão mais recente
- **Top 10 (6 meses)**: ativos com maior valorização acumulada no período recente

> **Nota de arquitetura:** este dashboard consome principalmente a camada **Gold**
> (`lakehouse.gold.ibov_returns`), que é o destino correto de consumo analítico
> nesta arquitetura Medallion. A camada **Silver** também é consultada aqui
> (`lakehouse.silver.ibov_quotes` e `lakehouse.silver.ibov_list`), mas apenas
> por motivos estéticos — gráfico de candlestick (OHLC) e nome da empresa ao
> lado do ticker. Não é o propósito canônico da camada Silver, que existe para
> alimentar a Gold, não para consumo direto por aplicações finais.
"""
)