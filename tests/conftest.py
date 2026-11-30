"""Datos compartidos por las pruebas. Todo funciona sin internet."""
from pathlib import Path

import pandas as pd
import pytest

from app.predictor import Predictor
from config.parametros import INTERVALO, SIMBOLO, URL_BASE
from src.datos import cargar_velas

RUTA_DATOS_EJEMPLO = Path(__file__).parent / "datos"
MES_EJEMPLO = "2026-10"  # tests/datos/BTCUSDT-1h-2026-10.zip: un mes real de Binance (744 velas), sin modificar


@pytest.fixture(scope="session")
def archivo_ejemplo() -> Path:
    """Zip mensual de Binance con las velas de ejemplo."""
    return RUTA_DATOS_EJEMPLO / f"{SIMBOLO}-{INTERVALO}-{MES_EJEMPLO}.zip"


@pytest.fixture(scope="session")
def velas() -> pd.DataFrame:
    """Velas de ejemplo leídas con el mismo cargador del entrenamiento.

    Como el zip ya está en la carpeta, `cargar_velas` no descarga nada.
    """
    return cargar_velas(URL_BASE, SIMBOLO, INTERVALO, MES_EJEMPLO, MES_EJEMPLO, RUTA_DATOS_EJEMPLO)


@pytest.fixture(scope="session")
def predictor() -> Predictor:
    """El mismo objeto que usa la aplicación web para predecir."""
    return Predictor()
