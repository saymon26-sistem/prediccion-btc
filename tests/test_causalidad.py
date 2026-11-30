"""Ninguna variable explicativa mira el futuro: recortar las velas posteriores no cambia sus valores."""
import pandas as pd
import pytest

from config.parametros import HORIZONTE_H, UMBRAL_SIGMAS
from src.variables import VARIABLES, VARIABLES_CALENDARIO, agregar_objetivo, preparar_variables

COLUMNAS = VARIABLES + VARIABLES_CALENDARIO
CORTES = [200, 400, 600]  # posiciones posteriores a los 7 días (168 velas) que necesitan las ventanas móviles


@pytest.mark.parametrize("corte", CORTES)
def test_las_variables_no_cambian_al_quitar_las_velas_futuras(velas, corte):
    con_futuro = preparar_variables(velas)[COLUMNAS].iloc[:corte]
    sin_futuro = preparar_variables(velas.iloc[:corte])[COLUMNAS]
    pd.testing.assert_frame_equal(sin_futuro, con_futuro)


def test_el_metodo_detecta_una_columna_que_mira_el_futuro(velas):
    """Control: el retorno futuro sí usa precios posteriores, así que recortar las velas sí lo cambia."""
    corte = CORTES[0]
    con_futuro = agregar_objetivo(velas, HORIZONTE_H, UMBRAL_SIGMAS)["retorno_futuro"].iloc[:corte]
    sin_futuro = agregar_objetivo(velas.iloc[:corte], HORIZONTE_H, UMBRAL_SIGMAS)["retorno_futuro"]
    assert not sin_futuro.equals(con_futuro)
