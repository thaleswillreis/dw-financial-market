import pytest
from pyspark.sql import Row

from market_data.utils.quality import (
    SilverQualityError,
    assert_no_nulls,
    assert_not_empty,
    assert_positive,
    assert_unique,
    count_nulls,
)


def test_assert_not_empty_passa_com_dados(spark):
    df = spark.createDataFrame([Row(id=1)])
    assert_not_empty(df, "teste")


def test_assert_not_empty_falha_com_dataframe_vazio(spark):
    df = spark.createDataFrame([], "id INT")
    with pytest.raises(SilverQualityError):
        assert_not_empty(df, "teste")


def test_assert_no_nulls_passa_sem_nulos(spark):
    df = spark.createDataFrame([Row(id=1), Row(id=2)])
    assert_no_nulls(df, ["id"], "teste")


def test_assert_no_nulls_falha_com_nulo(spark):
    df = spark.createDataFrame([Row(id=1), Row(id=None)], "id INT")
    with pytest.raises(SilverQualityError):
        assert_no_nulls(df, ["id"], "teste")


def test_assert_unique_passa_sem_duplicatas(spark):
    df = spark.createDataFrame([Row(codigo="A"), Row(codigo="B")])
    assert_unique(df, ["codigo"], "teste")


def test_assert_unique_falha_com_duplicata(spark):
    df = spark.createDataFrame([Row(codigo="A"), Row(codigo="A")])
    with pytest.raises(SilverQualityError):
        assert_unique(df, ["codigo"], "teste")


def test_assert_positive_passa_com_valores_positivos(spark):
    df = spark.createDataFrame([Row(peso=1.5), Row(peso=0.2)])
    assert_positive(df, "peso", "teste")


def test_assert_positive_falha_com_valor_zero_ou_negativo(spark):
    df = spark.createDataFrame([Row(peso=1.5), Row(peso=0.0)])
    with pytest.raises(SilverQualityError):
        assert_positive(df, "peso", "teste")


def test_count_nulls_conta_corretamente_sem_lancar_erro(spark):
    df = spark.createDataFrame([Row(open=1.0, volume=None), Row(open=None, volume=100)])
    resultado = count_nulls(df, ["open", "volume"])

    assert resultado == {"open": 1, "volume": 1}