"""Filtro de costos del bot simulado: no compra si el movimiento esperado no cubre k veces los costos."""
import math

import pandas as pd
import pytest

from app.bot import BotSimulado
from config.parametros import COMISION, DESLIZAMIENTO, FACTOR_FILTRO_COSTOS, HORIZONTE_H

COSTO_POR_LADO = COMISION + DESLIZAMIENTO
MINIMO = FACTOR_FILTRO_COSTOS * 2 * COSTO_POR_LADO      # movimiento esperado que exige el filtro
APERTURA = pd.Timestamp("2026-10-01 00:00", tz="UTC")


def volatilidad_para(movimiento: float) -> float:
    """Volatilidad horaria de 24 h que da ese movimiento esperado en el horizonte del modelo."""
    return movimiento / math.sqrt(HORIZONTE_H)


def compra_con_alerta(bot: BotSimulado, volatilidad_24h: float) -> bool:
    eventos = bot.procesar_vela(APERTURA, 60_000.0, 0.3, True, volatilidad_24h)
    return any(evento["tipo"] == "compra" for evento in eventos)


@pytest.fixture
def bot_con_filtro():
    return BotSimulado(1_000, 0.5, COSTO_POR_LADO, HORIZONTE_H, FACTOR_FILTRO_COSTOS)


def test_no_compra_si_el_movimiento_no_cubre_los_costos(bot_con_filtro):
    assert not compra_con_alerta(bot_con_filtro, volatilidad_para(MINIMO * 0.9))
    assert bot_con_filtro.posicion is None


def test_compra_si_el_movimiento_cubre_los_costos(bot_con_filtro):
    assert compra_con_alerta(bot_con_filtro, volatilidad_para(MINIMO * 1.1))


def test_no_compra_sin_volatilidad(bot_con_filtro):
    assert not compra_con_alerta(bot_con_filtro, math.nan)


def test_sin_filtro_compra_con_cualquier_alerta():
    bot = BotSimulado(1_000, 0.5, COSTO_POR_LADO, HORIZONTE_H)
    assert compra_con_alerta(bot, volatilidad_para(MINIMO * 0.1))
