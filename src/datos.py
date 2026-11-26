"""Descarga y lectura de velas históricas desde Binance Public Data (data.binance.vision)."""
import io
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import requests

COLUMNAS_KLINE = [
    "open_time", "open", "high", "low", "close", "volume", "close_time",
    "quote_volume", "trades", "taker_buy_base", "taker_buy_quote", "ignore",
]
COLUMNAS_FLOAT = [
    "open", "high", "low", "close", "volume",
    "quote_volume", "taker_buy_base", "taker_buy_quote",
]


def descargar_mes(url_base: str, simbolo: str, intervalo: str, mes: str, ruta_raw: Path) -> Path:
    """Descarga el zip mensual de velas si aún no está en disco y devuelve su ruta."""
    nombre = f"{simbolo}-{intervalo}-{mes}.zip"
    ruta = ruta_raw / nombre
    if not ruta.exists():
        respuesta = requests.get(f"{url_base}/{simbolo}/{intervalo}/{nombre}", timeout=60)
        respuesta.raise_for_status()
        ruta.write_bytes(respuesta.content)
    return ruta


def leer_zip(ruta: Path) -> pd.DataFrame:
    """Lee el CSV del zip; descarta la fila de encabezado si el archivo la trae."""
    with zipfile.ZipFile(ruta) as archivo_zip:
        contenido = archivo_zip.read(archivo_zip.namelist()[0])
    df = pd.read_csv(io.BytesIO(contenido), header=None, names=COLUMNAS_KLINE)
    return df[pd.to_numeric(df["open_time"], errors="coerce").notna()]


def a_datetime(marcas: pd.Series) -> pd.Series:
    """Convierte marcas de tiempo de Binance a datetime UTC.

    Binance publica el spot en milisegundos hasta 2024 y en microsegundos desde 2025.
    """
    marcas = marcas.astype("int64")
    en_ms = np.where(marcas > 10**14, marcas // 1_000, marcas)
    return pd.to_datetime(en_ms, unit="ms", utc=True)


def cargar_velas(url_base: str, simbolo: str, intervalo: str,
                 mes_inicio: str, mes_fin: str, ruta_raw: Path) -> pd.DataFrame:
    """Descarga y une las velas del periodo, con tipos correctos e índice temporal."""
    ruta_raw.mkdir(parents=True, exist_ok=True)
    meses = pd.period_range(mes_inicio, mes_fin, freq="M").strftime("%Y-%m")
    crudo = pd.concat(
        [leer_zip(descargar_mes(url_base, simbolo, intervalo, mes, ruta_raw)) for mes in meses],
        ignore_index=True,
    )
    return (
        crudo
        .drop(columns=["close_time", "ignore"])
        .assign(open_time=lambda d: a_datetime(d["open_time"]))
        .astype({**dict.fromkeys(COLUMNAS_FLOAT, "float64"), "trades": "int64"})
        .set_index("open_time")
        .sort_index()
    )


def huecos_temporales(indice: pd.DatetimeIndex, frecuencia: str = "h") -> pd.DataFrame:
    """Agrupa los periodos faltantes consecutivos de un índice temporal (inicio, fin, duración)."""
    esperado = pd.date_range(indice.min(), indice.max(), freq=frecuencia)
    faltantes = esperado.difference(indice).to_series()
    id_hueco = (faltantes.diff() != pd.Timedelta(1, unit=frecuencia)).cumsum()
    return (
        faltantes.groupby(id_hueco)
        .agg(inicio="min", fin="max", periodos="count")
        .sort_values("periodos", ascending=False)
        .reset_index(drop=True)
    )
