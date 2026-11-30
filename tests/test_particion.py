"""La partición temporal no mezcla periodos y respeta el embargo."""
import pandas as pd
import pytest

from config.parametros import FIN_ENTRENAMIENTO, FIN_VALIDACION, HORIZONTE_H
from src.modelado import particion_temporal

PERIODOS_SEGUIDOS = [("entrenamiento", "validación"), ("validación", "prueba")]


@pytest.fixture(scope="module")
def datos() -> pd.DataFrame:
    """Serie horaria sintética que cruza las dos fechas de corte de la partición."""
    margen = pd.Timedelta(days=10)
    indice = pd.date_range(pd.Timestamp(FIN_ENTRENAMIENTO, tz="UTC") - margen,
                           pd.Timestamp(FIN_VALIDACION, tz="UTC") + margen, freq="h")
    return pd.DataFrame({"objetivo": 0}, index=indice)


@pytest.fixture(scope="module")
def particiones(datos) -> dict[str, pd.DataFrame]:
    return particion_temporal(datos, FIN_ENTRENAMIENTO, FIN_VALIDACION, embargo=HORIZONTE_H)


@pytest.mark.parametrize(("anterior", "siguiente"), PERIODOS_SEGUIDOS)
def test_los_periodos_no_se_solapan(particiones, anterior, siguiente):
    assert particiones[anterior].index.max() < particiones[siguiente].index.min()


@pytest.mark.parametrize(("fin_anterior", "siguiente"), [(FIN_ENTRENAMIENTO, "validación"), (FIN_VALIDACION, "prueba")])
def test_cada_periodo_empieza_el_dia_siguiente_a_su_fecha_de_corte(particiones, fin_anterior, siguiente):
    assert particiones[siguiente].index.min() == pd.Timestamp(fin_anterior, tz="UTC") + pd.Timedelta(days=1)


@pytest.mark.parametrize(("anterior", "siguiente"), PERIODOS_SEGUIDOS)
def test_el_objetivo_no_usa_precios_del_periodo_siguiente(particiones, anterior, siguiente):
    """El objetivo de la última hora usa la vela que abre HORIZONTE_H horas después: debe ser del mismo periodo."""
    ultima_vela_usada = particiones[anterior].index.max() + pd.Timedelta(hours=HORIZONTE_H)
    assert ultima_vela_usada < particiones[siguiente].index.min()


def test_solo_se_descartan_las_horas_del_embargo(datos, particiones):
    descartadas = len(datos) - sum(len(particion) for particion in particiones.values())
    assert descartadas == HORIZONTE_H * len(PERIODOS_SEGUIDOS)
