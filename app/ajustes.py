"""Ajustes de la aplicación, leídos de variables de entorno (con valores por defecto)."""
import logging
import math
import os

import pandas as pd
from dotenv import load_dotenv

from config.parametros import COMISION, DESLIZAMIENTO, FACTOR_FILTRO_COSTOS, RAIZ

load_dotenv(RAIZ / ".env")   # en local, las claves pueden ir en un archivo .env (nunca se sube a GitHub)

registro = logging.getLogger(__name__)


def leer_filtro_costos_k(valor: str | None) -> float:
    """Factor k del filtro de costos a partir del texto de la variable de entorno.

    Si falta usa el valor por defecto; si no es un número finito o es negativo, también, y deja un aviso
    en el log: un error de configuración no debe tumbar la app ni dejar el bot con una regla absurda.
    """
    if valor is None:
        return float(FACTOR_FILTRO_COSTOS)
    try:
        factor = float(valor)
    except ValueError:
        factor = math.nan
    if not math.isfinite(factor) or factor < 0:
        registro.warning("FILTRO_COSTOS_K=%r no es un número válido (≥ 0); se usa %s.", valor, FACTOR_FILTRO_COSTOS)
        return float(FACTOR_FILTRO_COSTOS)
    return factor


# Bot simulado (paper trading): dinero ficticio, precios reales
SALDO_INICIAL = float(os.getenv("SALDO_INICIAL", "1000"))
FRACCION_OPERACION = float(os.getenv("FRACCION_OPERACION", "0.5"))  # parte del efectivo que usa cada compra
COSTO_POR_LADO = COMISION + DESLIZAMIENTO
# Filtro de costos (modelamiento 07): solo compra si el movimiento esperado supera k veces el costo total; 0 lo apaga
FILTRO_COSTOS_K = leer_filtro_costos_k(os.getenv("FILTRO_COSTOS_K"))
# Fecha fija de inicio: el bot es determinista y reconstruye su historial desde aquí al arrancar
BOT_INICIO = pd.Timestamp(os.getenv("BOT_INICIO", "2026-11-01"), tz="UTC")

# Datos de mercado: "binance" (en vivo) o "archivo" (parquet local, para pruebas sin internet)
FUENTE_DATOS = os.getenv("FUENTE_DATOS", "binance")
SEGUNDOS_ENTRE_REVISIONES = int(os.getenv("SEGUNDOS_ENTRE_REVISIONES", "60"))
ZONA_HORARIA = os.getenv("ZONA_HORARIA", "America/Bogota")

# Telegram (opcional): si faltan, los avisos solo se muestran en la web
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")
