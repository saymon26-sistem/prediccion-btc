"""Lectura del factor k del filtro de costos desde la variable de entorno FILTRO_COSTOS_K."""
import logging

import pytest

from app.ajustes import leer_filtro_costos_k
from config.parametros import FACTOR_FILTRO_COSTOS


@pytest.mark.parametrize("valor, esperado", [("2", 2.0), ("0", 0.0), ("1.5", 1.5), (None, FACTOR_FILTRO_COSTOS)])
def test_lee_valores_validos(valor, esperado, caplog):
    with caplog.at_level(logging.WARNING):
        assert leer_filtro_costos_k(valor) == esperado
    assert not caplog.records


@pytest.mark.parametrize("valor", ["-1", "abc", "", "nan", "inf"])
def test_valor_invalido_usa_el_por_defecto_con_aviso(valor, caplog):
    with caplog.at_level(logging.WARNING):
        assert leer_filtro_costos_k(valor) == FACTOR_FILTRO_COSTOS
    assert "FILTRO_COSTOS_K" in caplog.text
