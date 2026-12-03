"""Motor de la aplicación: mantiene las velas al día, calcula predicciones, mueve el bot y emite eventos."""
import asyncio
import logging
from collections import deque

import numpy as np
import pandas as pd

from app.ajustes import (
    BOT_INICIO, COSTO_POR_LADO, FILTRO_COSTOS_K, FRACCION_OPERACION, SALDO_INICIAL, SEGUNDOS_ENTRE_REVISIONES,
)
from app.bot import BotSimulado
from app.formato import numero, porcentaje
from config.parametros import HORIZONTE_H
from src.estrategias import movimiento_esperado

registro = logging.getLogger(__name__)
CALENTAMIENTO = pd.Timedelta(days=10)   # historia previa que necesitan las ventanas móviles (7 días + margen)
TIPOS_TELEGRAM = {"compra", "venta"}   # la compra ya incluye la alerta que la originó


class Motor:
    def __init__(self, fuente, predictor, telegram) -> None:
        self.fuente, self.predictor, self.telegram = fuente, predictor, telegram
        self.bot = BotSimulado(SALDO_INICIAL, FRACCION_OPERACION, COSTO_POR_LADO, HORIZONTE_H, FILTRO_COSTOS_K)
        self.velas = pd.DataFrame()
        self.predicciones = pd.DataFrame()
        self.eventos: deque[dict] = deque(maxlen=500)
        self.suscriptores: set[asyncio.Queue] = set()
        self.precio: float | None = None
        self.estado = "iniciando"
        self.listo = False
        self.actualizado: pd.Timestamp | None = None

    # ------------------------------------------------------------------ ciclo de vida
    async def arrancar(self) -> None:
        """Inicia el bot reintentando si el mercado no responde, y luego queda en el ciclo en vivo."""
        espera = 5
        while not self.listo:
            try:
                await self.iniciar()
            except Exception as error:   # p. ej. Binance caído: el servidor sigue arriba y reintenta
                registro.warning("No se pudo iniciar (%s). Reintento en %s s.", error, espera)
                self.estado = f"esperando datos del mercado (reintento en {espera} s)"
                await asyncio.sleep(espera)
                espera = min(espera * 2, 300)
        await self.ciclo()

    async def iniciar(self) -> None:
        """Reconstruye el historial del bot desde BOT_INICIO (determinista) sin enviar avisos."""
        self.velas = await self.fuente.velas_desde(BOT_INICIO - CALENTAMIENTO)
        self._procesar_pendientes()
        self.precio = await self.fuente.precio_actual()
        self.actualizado = pd.Timestamp.now(tz="UTC")
        self.estado = "en vivo"
        self.listo = True
        self._registrar({"tipo": "sistema", "momento": self.actualizado,
                         "mensaje": f"Bot reconstruido desde el {BOT_INICIO:%d/%m/%Y}: "
                                    f"{numero(len(self.bot.patrimonio), 0)} velas analizadas y "
                                    f"{numero(len(self.bot.operaciones), 0)} operaciones cerradas."})

    async def ciclo(self) -> None:
        """Cada minuto: precio actual y, si cerró una vela nueva, predicción y movimiento del bot."""
        while True:
            await asyncio.sleep(SEGUNDOS_ENTRE_REVISIONES)
            try:
                await self.actualizar()
            except Exception as error:   # un fallo de red no debe detener el bot: se reintenta en el siguiente ciclo
                registro.warning("Error al actualizar: %s", error)
                self.estado = "sin conexión (reintentando)"

    async def actualizar(self) -> None:
        nuevas = await self.fuente.velas_desde(self.velas.index[-1] + pd.Timedelta(hours=1))
        if len(nuevas):
            self.velas = pd.concat([self.velas, nuevas])
            for evento in self._procesar_pendientes():
                await self._emitir(evento)
        self.precio = await self.fuente.precio_actual()
        self.actualizado = pd.Timestamp.now(tz="UTC")
        self.estado = "en vivo"
        await self._difundir({"tipo": "precio", "momento": self.actualizado, "precio": self.precio})

    # ------------------------------------------------------------------ lógica
    def _procesar_pendientes(self) -> list[dict]:
        """Predice y pasa al bot cada vela cerrada que aún no procesó."""
        self.predicciones = self.predictor.predecir(self.velas)
        pendientes = self.predicciones[self.predicciones.index >= BOT_INICIO]
        if self.bot.ultima_vela is not None:
            pendientes = pendientes[pendientes.index > self.bot.ultima_vela]

        eventos = []
        for apertura, fila in pendientes.iterrows():
            momento = apertura + pd.Timedelta(hours=1)
            ocupado = self.bot.posicion is not None and apertura < self.bot.posicion.salida_programada
            eventos.append(self._evento_analisis(apertura, fila, momento, ocupado))
            eventos.extend(self.bot.procesar_vela(apertura, fila["close"], fila["probabilidad"], fila["senal"],
                                                  fila["volatilidad_24h"]))
        for evento in eventos:
            self._registrar(evento)
        return eventos

    def _evento_analisis(self, apertura: pd.Timestamp, fila: pd.Series, momento: pd.Timestamp, ocupado: bool) -> dict:
        probabilidad, precio = fila["probabilidad"], numero(fila["close"])
        if fila["senal"]:
            accion = self._accion_del_bot(fila["volatilidad_24h"], ocupado)
            return {"tipo": "senal", "momento": momento, "probabilidad": probabilidad, "precio": fila["close"],
                    "mensaje": f"⚡ Alerta de movimiento fuerte: probabilidad del modelo {porcentaje(probabilidad)} "
                               f"(umbral {porcentaje(self.predictor.umbral)}, normal {porcentaje(self.predictor.tasa_base)}) "
                               f"con BTC en {precio}. Anticipa la intensidad, no la dirección. {accion}"}
        return {"tipo": "analisis", "momento": momento, "probabilidad": probabilidad, "precio": fila["close"],
                "mensaje": f"Vela cerrada en {precio}: probabilidad del modelo {porcentaje(probabilidad)}, sin alerta."}

    def _accion_del_bot(self, volatilidad_24h: float, ocupado: bool) -> str:
        if ocupado:
            return "Bot simulado: ya tiene una posición abierta, no compra."
        if np.isnan(volatilidad_24h):
            return "Bot simulado: aún no hay historia para estimar el movimiento esperado, no compra."
        if not self.bot.cubre_costos(volatilidad_24h):
            esperado = movimiento_esperado(volatilidad_24h, HORIZONTE_H)
            minimo = self.bot.filtro_costos_k * 2 * self.bot.costo
            return (f"Bot simulado: el movimiento esperado ({porcentaje(esperado, 2)}) no cubre "
                    f"{self.bot.filtro_costos_k:g} veces los costos ({porcentaje(minimo, 2)}), no compra.")
        return "Bot simulado (experimento): compra."

    def _registrar(self, evento: dict) -> None:
        self.eventos.append(evento)

    async def _emitir(self, evento: dict) -> None:
        await self._difundir(evento)
        if evento["tipo"] in TIPOS_TELEGRAM:
            await self.telegram.enviar(evento["mensaje"])

    async def _difundir(self, mensaje: dict) -> None:
        for cola in list(self.suscriptores):
            cola.put_nowait(a_json(mensaje))

    # ------------------------------------------------------------------ consultas
    def prediccion_actual(self) -> dict:
        ultima = self.predicciones.iloc[-1]
        movimiento = movimiento_esperado(ultima["volatilidad_24h"], HORIZONTE_H)
        return {
            "vela": self.predicciones.index[-1],
            "cierre": ultima["close"],
            "probabilidad": ultima["probabilidad"],
            "umbral": self.predictor.umbral,
            "tasa_base": self.predictor.tasa_base,
            "senal": bool(ultima["senal"]),
            "movimiento_esperado_pct": movimiento * 100,
            "precio_objetivo": ultima["close"] * (1 + movimiento),
            "vol_24h_rel": ultima["vol_24h_rel"],
            "vol_4h_rel": ultima["vol_4h_rel"],
        }

    def precio_inicial(self) -> float:
        return float(self.velas.loc[self.velas.index >= BOT_INICIO, "close"].iloc[0])


def a_json(valor):
    """Convierte recursivamente fechas, números de numpy y NaN a tipos que acepta JSON."""
    if isinstance(valor, dict):
        return {clave: a_json(v) for clave, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [a_json(v) for v in valor]
    if isinstance(valor, pd.Timestamp):
        return valor.isoformat()
    if isinstance(valor, (np.bool_, bool)):
        return bool(valor)
    if isinstance(valor, (np.integer, int)):
        return int(valor)
    if isinstance(valor, (np.floating, float)):
        return None if np.isnan(valor) else float(valor)
    return valor
