"""Velas y precio de BTC/USDT: en vivo desde la API pública de Binance o desde el parquet local."""
import httpx
import pandas as pd

from config.parametros import ARCHIVO_VELAS, INTERVALO, SIMBOLO
from src.datos import COLUMNAS_FLOAT, COLUMNAS_KLINE

URL_API = "https://data-api.binance.vision/api/v3"  # host público sin geo-bloqueo
MAXIMO_POR_PETICION = 1000


def _a_dataframe(filas: list[list]) -> pd.DataFrame:
    """Convierte la respuesta de /klines al mismo formato que los zips de data/raw."""
    return (
        pd.DataFrame(filas, columns=COLUMNAS_KLINE)
        .drop(columns=["close_time", "ignore"])
        .assign(open_time=lambda d: pd.to_datetime(d["open_time"].astype("int64"), unit="ms", utc=True))
        .astype({**dict.fromkeys(COLUMNAS_FLOAT, "float64"), "trades": "int64"})
        .set_index("open_time")
        .sort_index()
    )


def solo_cerradas(velas: pd.DataFrame, ahora: pd.Timestamp) -> pd.DataFrame:
    """Descarta la vela en curso: solo se usan velas que ya cerraron."""
    return velas[velas.index + pd.Timedelta(hours=1) <= ahora]


class FuenteBinance:
    """Datos en vivo desde la API pública de Binance (sin API key)."""

    def __init__(self) -> None:
        self.cliente = httpx.AsyncClient(base_url=URL_API, timeout=20)

    async def velas_desde(self, desde: pd.Timestamp) -> pd.DataFrame:
        """Todas las velas cerradas desde `desde` hasta ahora (paginando de a 1000)."""
        partes, inicio = [], int(desde.timestamp() * 1000)
        while True:
            respuesta = await self.cliente.get("/klines", params={
                "symbol": SIMBOLO, "interval": INTERVALO, "startTime": inicio, "limit": MAXIMO_POR_PETICION,
            })
            respuesta.raise_for_status()
            filas = respuesta.json()
            if not filas:
                break
            partes.append(_a_dataframe(filas))
            if len(filas) < MAXIMO_POR_PETICION:
                break
            inicio = filas[-1][0] + 1
        velas = pd.concat(partes) if partes else pd.DataFrame()
        return solo_cerradas(velas[~velas.index.duplicated()], pd.Timestamp.now(tz="UTC"))

    async def precio_actual(self) -> float:
        respuesta = await self.cliente.get("/ticker/price", params={"symbol": SIMBOLO})
        respuesta.raise_for_status()
        return float(respuesta.json()["price"])


class FuenteArchivo:
    """Datos del parquet local: permite probar la app sin internet (el reloj se detiene en la última vela)."""

    def __init__(self) -> None:
        self.velas = pd.read_parquet(ARCHIVO_VELAS)

    async def velas_desde(self, desde: pd.Timestamp) -> pd.DataFrame:
        return self.velas[self.velas.index >= desde]

    async def precio_actual(self) -> float:
        return float(self.velas["close"].iloc[-1])


def crear_fuente(nombre: str) -> FuenteBinance | FuenteArchivo:
    return FuenteArchivo() if nombre == "archivo" else FuenteBinance()
