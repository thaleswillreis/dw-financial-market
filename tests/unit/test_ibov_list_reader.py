import pandas as pd
import pytest

from market_data.ibov_list.reader import IbovListReader

RAW_CONTENT = (
    "IBOV - Carteira do Dia 21/08/26\n"
    "C\u00f3digo;A\u00e7\u00e3o;Tipo;Qtde. Te\u00f3rica;Part. (%)\n"
    "ALOS3;ALLOS;ON      NM;478.558.715;0,523;\n"
    "ABEV3;AMBEV S/A;ON;4.273.841.357;2,734;\n"
    "TICKERINVALIDO;TESTE;ON;100;0,001;\n"
    "ASAI3;ASSAI;ON      NM;1.338.623.499;0,458;\n"
    "Quantidade Te\u00f3rica Total;91.234.567.890;100,000;\n"
    "Redutor;1,0000000000;\n"
)


@pytest.fixture
def carteira_csv(tmp_path):
    file_path = tmp_path / "IBOV_LIST.csv"
    file_path.write_text(RAW_CONTENT, encoding="ISO-8859-1")
    return file_path


def test_read_retorna_todos_os_ativos_incluindo_o_primeiro(carteira_csv):
    """Regressão: o ticker da primeira linha de dados (ALOS3) não pode ser
    descartado. Bug original: sem header=None explícito, o pandas tratava
    a primeira linha de dados como cabeçalho da tabela.
    """
    df = IbovListReader(carteira_csv).read()

    assert "ALOS3" in df["codigo"].values
    assert len(df) == 3


def test_read_remove_espacos_e_caracteres_invisiveis(carteira_csv):
    df = IbovListReader(carteira_csv).read()

    for codigo in df["codigo"]:
        assert codigo == codigo.strip()
        assert "\xa0" not in codigo


def test_read_filtra_codigos_com_tamanho_invalido(carteira_csv):
    df = IbovListReader(carteira_csv).read()

    assert "TICKERINVALIDO" not in df["codigo"].values
    assert len(df) == 3