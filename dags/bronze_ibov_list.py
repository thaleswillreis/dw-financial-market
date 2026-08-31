"""DAG: atualização diária da lista de tickers do Ibovespa (camada Bronze).

Roda 1x por dia útil, no início do pregão, chamando o serviço já testado
market_data.ibov_list.service.IbovListService.
"""

from __future__ import annotations

import pendulum
from airflow import DAG
from airflow.providers.standard.operators.python import PythonOperator


def _run_ibov_list_service() -> None:
    from market_data.ibov_list.service import IbovListService

    IbovListService().update()


with DAG(
    dag_id="bronze_ibov_list",
    description="Atualiza a lista de tickers do Ibovespa (lakehouse.bronze.ibov_list)",
    schedule="30 9 * * 1-5",  # 09:30, dias úteis (antes da abertura do pregão)
    start_date=pendulum.datetime(2026, 1, 1, tz="America/Sao_Paulo"),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 1, "retry_delay": pendulum.duration(minutes=5)},
    tags=["bronze", "ibov_list"],
) as dag:
    PythonOperator(
        task_id="atualizar_ibov_list",
        python_callable=_run_ibov_list_service,
    )