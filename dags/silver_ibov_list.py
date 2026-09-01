"""DAG: limpeza e tipagem da lista de tickers do Ibovespa (camada Silver).

Roda 10 minutos após a DAG bronze_ibov_list, chamando o serviço já testado
market_data.silver.ibov_list.SilverIbovListService.
"""

from __future__ import annotations

import pendulum
from airflow import DAG
from airflow.providers.standard.operators.python import PythonOperator


def _run_silver_ibov_list_service() -> None:
    from market_data.silver.ibov_list import SilverIbovListService

    SilverIbovListService().run()


with DAG(
    dag_id="silver_ibov_list",
    description="Limpa e tipa a lista de tickers do Ibovespa (lakehouse.silver.ibov_list)",
    schedule="40 9 * * 1-5",  # 09:40, dias úteis (10 min após bronze_ibov_list)
    start_date=pendulum.datetime(2026, 1, 1, tz="America/Sao_Paulo"),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 1, "retry_delay": pendulum.duration(minutes=5)},
    tags=["silver", "ibov_list"],
) as dag:
    PythonOperator(
        task_id="transformar_ibov_list",
        python_callable=_run_silver_ibov_list_service,
    )