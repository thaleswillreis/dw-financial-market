from datetime import date

from pyspark.sql.types import DateType, DoubleType, StringType, StructField, StructType

from market_data.gold.ibov_returns import GoldIbovReturnsService

SILVER_SCHEMA = StructType(
    [
        StructField("date", DateType(), True),
        StructField("ticker", StringType(), True),
        StructField("close", DoubleType(), True),
    ]
)


def _row(ticker, day, close):
    return (date(2026, 8, day), ticker, close)


def test_primeiro_pregao_tem_retorno_nulo(spark):
    silver_df = spark.createDataFrame([_row("ABEV3", 1, 10.0)], schema=SILVER_SCHEMA)

    row = GoldIbovReturnsService.transform(silver_df).collect()[0]

    assert row["daily_return"] is None
    assert row["cumulative_return"] is None


def test_calcula_retorno_diario_e_acumulado_corretamente(spark):
    silver_df = spark.createDataFrame(
        [
            _row("ABEV3", 1, 10.0),
            _row("ABEV3", 2, 11.0),  # +10%
            _row("ABEV3", 3, 9.9),  # -10% sobre 11.0
        ],
        schema=SILVER_SCHEMA,
    )

    linhas = {
        row["date"].day: row
        for row in GoldIbovReturnsService.transform(silver_df).collect()
    }

    assert round(linhas[2]["daily_return"], 4) == 0.1
    assert round(linhas[3]["daily_return"], 4) == -0.1
    # Acumulado: (1.10 * 0.90) - 1 = -0.01
    assert round(linhas[3]["cumulative_return"], 4) == -0.01


def test_retorno_usa_ultimo_preco_disponivel_apos_gap_de_negociacao(spark):
    """Regressão: um ticker com negociação suspensa (gap de datas) deve ter
    seu retorno calculado contra o último preço válido, não contra o dia
    de calendário anterior.
    """
    silver_df = spark.createDataFrame(
        [
            _row("XYZ34", 1, 10.0),
            # dias 2, 3 e 4 sem negociação (suspensão) — sem linhas
            _row("XYZ34", 5, 12.0),  # retorno deve ser +20% sobre o dia 1, não um erro
        ],
        schema=SILVER_SCHEMA,
    )

    row = GoldIbovReturnsService.transform(silver_df).collect()[1]

    assert round(row["daily_return"], 4) == 0.2


def test_tickers_diferentes_nao_interferem_entre_si(spark):
    silver_df = spark.createDataFrame(
        [
            _row("ABEV3", 1, 10.0),
            _row("ABEV3", 2, 11.0),
            _row("ALOS3", 1, 25.0),
            _row("ALOS3", 2, 20.0),
        ],
        schema=SILVER_SCHEMA,
    )

    linhas = {
        (row["ticker"], row["date"].day): row
        for row in GoldIbovReturnsService.transform(silver_df).collect()
    }

    assert round(linhas[("ABEV3", 2)]["daily_return"], 4) == 0.1
    assert round(linhas[("ALOS3", 2)]["daily_return"], 4) == -0.2


def test_volatilidade_permanece_nula_antes_de_21_pregoes(spark):
    silver_df = spark.createDataFrame(
        [_row("ABEV3", d, 10.0 + d * 0.1) for d in range(1, 11)],  # só 10 pregões
        schema=SILVER_SCHEMA,
    )

    linhas = GoldIbovReturnsService.transform(silver_df).collect()

    assert all(row["volatility_21d"] is None for row in linhas)


def test_volatilidade_calculada_a_partir_de_21_pregoes(spark):
    """21 retornos diários exigem 22 pregões no total, já que o primeiro
    pregão de cada ticker não gera retorno (não há fechamento anterior
    para comparar) — só contribui como base para o retorno do dia seguinte.
    """
    silver_df = spark.createDataFrame(
        [_row("ABEV3", d, 10.0 + (d % 3) * 0.1) for d in range(1, 24)],  # 23 pregões
        schema=SILVER_SCHEMA,
    )

    linhas = {row["date"].day: row for row in GoldIbovReturnsService.transform(silver_df).collect()}

    assert linhas[21]["volatility_21d"] is None
    assert linhas[22]["volatility_21d"] is not None
    assert linhas[23]["volatility_21d"] is not None


def test_transform_mantem_apenas_colunas_esperadas(spark):
    silver_df = spark.createDataFrame([_row("ABEV3", 1, 10.0)], schema=SILVER_SCHEMA)

    gold_df = GoldIbovReturnsService.transform(silver_df)

    assert set(gold_df.columns) == {
        "date",
        "ticker",
        "close",
        "daily_return",
        "cumulative_return",
        "volatility_21d",
        "processed_at",
    }