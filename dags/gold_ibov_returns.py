"""DAG: cálculo de métricas de retorno e risco por ativo do Ibovespa
(camada Gold).

Roda 10 minutos após cada execução da DAG silver_ibov_quotes, chamando o
serviço já testado market_data.gold.ibov_returns.GoldIbovReturnsService.
"""

from __future__ import annotations

import pendulum
from airflow import DAG
from airflow.providers.standard.operators.python import PythonOperator


def _run_gold_ibov_returns_service() -> None:
    from market_data.gold.ibov_returns import GoldIbovReturnsService

    GoldIbovReturnsService().run()


with DAG(
    dag_id="gold_ibov_returns",
    description="Calcula métricas de retorno e risco por ativo (lakehouse.gold.ibov_returns)",
    schedule="20,50 10-18 * * 1-5",  # 10 min após cada execução de silver_ibov_quotes (:10 e :40)
    start_date=pendulum.datetime(2026, 1, 1, tz="America/Sao_Paulo"),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 1, "retry_delay": pendulum.duration(minutes=5)},
    tags=["gold", "ibov_returns"],
) as dag:
    PythonOperator(
        task_id="calcular_ibov_returns",
        python_callable=_run_gold_ibov_returns_service,
    )