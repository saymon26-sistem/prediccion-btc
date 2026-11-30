"""La aplicación web calcula exactamente las mismas variables que el entrenamiento."""
import pandas as pd
import pytest

from app.mercado import _a_dataframe
from config.parametros import HORIZONTE_H, UMBRAL_SIGMAS
from src.datos import leer_zip
from src.variables import VARIABLES_MODELO, construir_dataset


@pytest.fixture(scope="module")
def velas_app(archivo_ejemplo) -> pd.DataFrame:
    """Las velas de ejemplo tal como las entrega la API de Binance a la app.

    La API publica las marcas de tiempo en milisegundos y los valores como texto; los archivos
    mensuales desde 2025 vienen en microsegundos.
    """
    crudo = leer_zip(archivo_ejemplo)
    en_milisegundos = {columna: crudo[columna].astype("int64") // 1_000 for columna in ("open_time", "close_time")}
    filas = crudo.assign(**en_milisegundos).astype(str).to_numpy().tolist()
    return _a_dataframe(filas)


def test_la_app_lee_las_velas_igual_que_el_entrenamiento(velas_app, velas):
    pd.testing.assert_frame_equal(velas_app, velas)


def test_la_app_usa_las_variables_del_modelo_entrenado(predictor):
    assert predictor.variables == VARIABLES_MODELO


def test_la_app_calcula_las_mismas_variables_que_el_entrenamiento(velas_app, velas, predictor):
    entrenamiento = construir_dataset(velas, HORIZONTE_H, UMBRAL_SIGMAS)[VARIABLES_MODELO]
    app = predictor.predecir(velas_app)[VARIABLES_MODELO]
    pd.testing.assert_frame_equal(app.loc[entrenamiento.index], entrenamiento)
    # La app predice también las últimas horas, que en el entrenamiento aún no tienen objetivo
    assert app.index.difference(entrenamiento.index).equals(app.index[-HORIZONTE_H:])
