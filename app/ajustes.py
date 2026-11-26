"""Ajustes de la aplicación, leídos de variables de entorno (con valores por defecto)."""
import os

import pandas as pd
from dotenv import load_dotenv

from config.parametros import COMISION, DESLIZAMIENTO, RAIZ

load_dotenv(RAIZ / ".env")   # en local, las claves pueden ir en un archivo .env (nunca se sube a GitHub)

# Bot simulado (paper trading): dinero ficticio, precios reales
SALDO_INICIAL = float(os.getenv("SALDO_INICIAL", "1000"))
FRACCION_OPERACION = float(os.getenv("FRACCION_OPERACION", "0.5"))  # parte del efectivo que usa cada compra
COSTO_POR_LADO = COMISION + DESLIZAMIENTO
# Fecha fija de inicio: el bot es determinista y reconstruye su historial desde aquí al arrancar
BOT_INICIO = pd.Timestamp(os.getenv("BOT_INICIO", "2026-11-01"), tz="UTC")

# Datos de mercado: "binance" (en vivo) o "archivo" (parquet local, para pruebas sin internet)
FUENTE_DATOS = os.getenv("FUENTE_DATOS", "binance")
SEGUNDOS_ENTRE_REVISIONES = int(os.getenv("SEGUNDOS_ENTRE_REVISIONES", "60"))
ZONA_HORARIA = os.getenv("ZONA_HORARIA", "America/Bogota")

# Telegram (opcional): si faltan, los avisos solo se muestran en la web
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")
