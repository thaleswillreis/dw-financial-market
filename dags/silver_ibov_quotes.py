"""DAG: limpeza, tipagem e deduplicação das cotações do Ibovespa (camada
Silver).

Roda 10 minutos após cada execução da DAG bronze_ibov_quotes, chamando o
serviço já testado market_data.silver.ibov_quotes.SilverIbovQuotesService.
"""

from __future__ import annotations

import pendulum
from airflow import DAG
from airflow.providers.standard.operators.python import PythonOperator


def _run_silver_ibov_quotes_service() -> None:
    from market_data.silver.ibov_quotes import SilverIbovQuotesService

    SilverIbovQuotesService().run()


with DAG(
    dag_id="silver_ibov_quotes",
    description="Limpa, tipa e deduplica as cotações do Ibovespa (lakehouse.silver.ibov_quotes)",
    schedule="10,40 10-18 * * 1-5",  # 10 min após cada execução de bronze_ibov_quotes (:00 e :30)
    start_date=pendulum.datetime(2026, 1, 1, tz="America/Sao_Paulo"),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 1, "retry_delay": pendulum.duration(minutes=5)},
    tags=["silver", "ibov_quotes"],
) as dag:
    PythonOperator(
        task_id="transformar_ibov_quotes",
        python_callable=_run_silver_ibov_quotes_service,
    )