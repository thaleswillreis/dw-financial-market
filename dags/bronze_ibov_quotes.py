"""DAG: atualização das cotações do Ibovespa (camada Bronze).

Roda a cada 30 minutos durante o pregão, chamando o serviço já testado
market_data.ibov_quotes.service.IbovQuotesService, que lê a lista de
tickers diretamente da tabela lakehouse.bronze.ibov_list.
"""

from __future__ import annotations

import pendulum
from airflow import DAG
from airflow.providers.standard.operators.python import PythonOperator


def _run_ibov_quotes_service() -> None:
    from market_data.ibov_quotes.service import IbovQuotesService

    IbovQuotesService().run()


with DAG(
    dag_id="bronze_ibov_quotes",
    description="Atualiza as cotações do Ibovespa (lakehouse.bronze.ibov_quotes)",
    schedule="*/30 10-18 * * 1-5",  # a cada 30 min, 10h-18h, dias úteis
    start_date=pendulum.datetime(2026, 1, 1, tz="America/Sao_Paulo"),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 1, "retry_delay": pendulum.duration(minutes=5)},
    tags=["bronze", "ibov_quotes"],
) as dag:
    PythonOperator(
        task_id="atualizar_ibov_quotes",
        python_callable=_run_ibov_quotes_service,
    )