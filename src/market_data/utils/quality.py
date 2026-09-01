"""Utilitários de verificação de qualidade de dados para as camadas
Silver/Gold do Lakehouse. Cada verificação lança SilverQualityError quando
a condição não é satisfeita, interrompendo a gravação antes que dados
inválidos cheguem à camada seguinte.
"""

from pyspark.sql import DataFrame
from pyspark.sql import functions as F


class SilverQualityError(Exception):
    """Lançada quando uma verificação de qualidade de dados falha."""


def assert_not_empty(df: DataFrame, context: str) -> None:
    if df.rdd.isEmpty():
        raise SilverQualityError(f"[{context}] DataFrame está vazio.")


def assert_no_nulls(df: DataFrame, columns: list[str], context: str) -> None:
    for column in columns:
        null_count = df.filter(df[column].isNull()).count()
        if null_count > 0:
            raise SilverQualityError(
                f"[{context}] Coluna '{column}' possui {null_count} valor(es) nulo(s)."
            )


def assert_unique(df: DataFrame, columns: list[str], context: str) -> None:
    total = df.count()
    distinct = df.select(*columns).distinct().count()
    if total != distinct:
        raise SilverQualityError(
            f"[{context}] Coluna(s) {columns} não são únicas: "
            f"{total} linhas, {distinct} valores distintos."
        )


def assert_positive(df: DataFrame, column: str, context: str) -> None:
    invalid_count = df.filter(df[column] <= 0).count()
    if invalid_count > 0:
        raise SilverQualityError(
            f"[{context}] Coluna '{column}' possui {invalid_count} valor(es) <= 0."
        )


def count_nulls(df: DataFrame, columns: list[str]) -> dict[str, int]:
    """Conta valores nulos por coluna, sem lançar erro — usado para colunas
    onde nulo é uma anomalia esperada (não um erro), mas que ainda merece
    ser registrada nos logs para visibilidade.
    """
    row = df.select(
        [F.count(F.when(F.col(c).isNull(), c)).alias(c) for c in columns]
    ).collect()[0]
    return {c: row[c] for c in columns}