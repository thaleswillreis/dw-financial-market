"""Cliente PyIceberg para leitura das tabelas Silver/Gold do Lakehouse.

Diferente do PySpark (usado para processamento em lote nas camadas
Bronze/Silver/Gold), o PyIceberg é uma biblioteca Python pura — sem JVM —
adequada para leituras pontuais de baixa latência, como as que uma API
precisa fazer.
"""

import os
from functools import lru_cache

from pyiceberg.catalog import Catalog, load_catalog


@lru_cache(maxsize=1)
def get_catalog() -> Catalog:
    running_in_docker = os.environ.get("RUNNING_IN_DOCKER", "false").lower() == "true"
    catalog_uri = "http://iceberg-rest:8181" if running_in_docker else "http://localhost:8181"
    s3_endpoint = "http://minio:9000" if running_in_docker else "http://localhost:9000"

    return load_catalog(
        "lakehouse",
        **{
            "uri": catalog_uri,
            "s3.endpoint": s3_endpoint,
            "s3.access-key-id": os.environ["MINIO_ROOT_USER"],
            "s3.secret-access-key": os.environ["MINIO_ROOT_PASSWORD"],
            "s3.path-style-access": "true",
        },
    )