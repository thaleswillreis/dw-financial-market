"""Instrumentação de métricas customizadas do pipeline, enviadas via StatsD
para o StatsD Exporter, que as expõe em formato do Prometheus.

Uso:
    with PipelineMetrics("bronze_ibov_quotes") as metrics:
        ... # lógica do job
        metrics.record_rows(df.count())
"""

import os
import time

import statsd

from market_data.utils.logging import get_logger

logger = get_logger(__name__)


def _get_statsd_client() -> statsd.StatsClient:
    running_in_docker = os.environ.get("RUNNING_IN_DOCKER", "false").lower() == "true"
    host = "statsd-exporter" if running_in_docker else "localhost"
    port = int(os.environ.get("STATSD_PORT", "8125"))
    return statsd.StatsClient(host=host, port=port, prefix="market_data")


class PipelineMetrics:
    """Context manager que mede a duração de um job do pipeline e reporta
    sucesso/falha e linhas processadas via StatsD. Falhas ao enviar métricas
    (ex: statsd-exporter fora do ar) nunca derrubam o pipeline — são apenas
    logadas como aviso.
    """

    def __init__(self, job_name: str) -> None:
        self.job_name = job_name
        self._client = _get_statsd_client()
        self._start_time: float = 0.0

    def __enter__(self) -> "PipelineMetrics":
        self._start_time = time.monotonic()
        return self

    def record_rows(self, count: int) -> None:
        try:
            self._client.gauge(f"{self.job_name}.rows_processed", count)
        except OSError as exc:
            logger.warning("Falha ao enviar métrica de linhas processadas: %s", exc)

    def __exit__(self, exc_type, exc_value, traceback) -> bool:
        duration = time.monotonic() - self._start_time
        try:
            self._client.gauge(f"{self.job_name}.duration_seconds", duration)
            self._client.incr(f"{self.job_name}.success" if exc_type is None else f"{self.job_name}.failure")
        except OSError as exc:
            logger.warning("Falha ao enviar métricas de execução: %s", exc)
        return False  # nunca suprime a exceção original