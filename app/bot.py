"""Bot simulado (paper trading): opera con dinero ficticio sobre precios reales de Binance.

Regla: si la vela que acaba de cerrar trae alerta, no hay posición abierta y el movimiento esperado
supera k veces el costo total de la operación (filtro de costos, modelamiento 07), compra con una
fracción del efectivo al cierre; vende al cierre de la vela que está `horizonte_h` horas después.
Cada compra y cada venta pagan comisión + deslizamiento. El bot es determinista: con los mismos
precios y el mismo modelo siempre llega al mismo estado, así que puede reconstruirse al reiniciar.
"""
from dataclasses import asdict, dataclass

import pandas as pd

from app.formato import numero, porcentaje
from src.estrategias import cubre_costos


@dataclass
class Posicion:
    entrada: pd.Timestamp          # apertura de la vela en la que se compró
    salida_programada: pd.Timestamp
    precio_entrada: float          # precio ejecutado (con deslizamiento)
    cantidad_btc: float
    invertido: float               # USDT que salieron del efectivo
    probabilidad: float


@dataclass
class Operacion:
    entrada: pd.Timestamp
    salida: pd.Timestamp
    precio_entrada: float
    precio_salida: float
    invertido: float
    recibido: float
    ganancia: float
    rentabilidad_pct: float
    probabilidad: float


class BotSimulado:
    def __init__(self, saldo_inicial: float, fraccion: float, costo_por_lado: float, horizonte_h: int,
                 filtro_costos_k: float = 0.0) -> None:
        self.saldo_inicial = saldo_inicial
        self.fraccion = fraccion
        self.costo = costo_por_lado
        self.horizonte_h = horizonte_h
        self.horizonte = pd.Timedelta(hours=horizonte_h)
        self.filtro_costos_k = filtro_costos_k
        self.efectivo = saldo_inicial
        self.posicion: Posicion | None = None
        self.operaciones: list[Operacion] = []
        self.patrimonio: list[dict] = []        # valor total al cierre de cada vela
        self.ultima_vela: pd.Timestamp | None = None

    def valor_total(self, precio: float) -> float:
        return self.efectivo + (self.posicion.cantidad_btc * precio if self.posicion else 0.0)

    def cubre_costos(self, volatilidad_24h: float) -> bool:
        """¿El movimiento esperado supera k veces el costo total (comprar + vender)? Con k = 0 no se filtra."""
        return self.filtro_costos_k == 0 or bool(
            cubre_costos(volatilidad_24h, self.horizonte_h, self.filtro_costos_k, 2 * self.costo))

    def procesar_vela(self, apertura: pd.Timestamp, cierre: float, probabilidad: float, senal: bool,
                      volatilidad_24h: float = float("nan")) -> list[dict]:
        """Procesa una vela cerrada y devuelve los eventos que generó.

        Con el filtro activo, si falta `volatilidad_24h` el bot no compra: sin movimiento esperado no
        puede saber si cubre los costos.
        """
        momento = apertura + pd.Timedelta(hours=1)   # hora real en que cerró la vela
        eventos = []

        if self.posicion and apertura >= self.posicion.salida_programada:
            eventos.append(self._vender(apertura, cierre, momento))

        if senal and self.posicion is None and self.cubre_costos(volatilidad_24h):
            eventos.append(self._comprar(apertura, cierre, probabilidad, momento))

        self.patrimonio.append({"momento": momento, "valor": self.valor_total(cierre), "precio": cierre})
        self.ultima_vela = apertura
        return eventos

    def _comprar(self, apertura: pd.Timestamp, cierre: float, probabilidad: float, momento: pd.Timestamp) -> dict:
        invertido = self.efectivo * self.fraccion
        precio = cierre * (1 + self.costo)           # se paga un poco más por comisión + deslizamiento
        self.posicion = Posicion(apertura, apertura + self.horizonte, precio, invertido / precio,
                                 invertido, probabilidad)
        self.efectivo -= invertido
        return {"tipo": "compra", "momento": momento, "probabilidad": probabilidad, "precio": precio,
                "monto": invertido,
                "mensaje": f"🟢 Bot simulado (experimento) · Compra tras una alerta: {numero(invertido)} USDT a "
                           f"{numero(precio)} (probabilidad del modelo {porcentaje(probabilidad)}). "
                           f"Venta programada en {self.horizonte.components.hours} h."}

    def _vender(self, apertura: pd.Timestamp, cierre: float, momento: pd.Timestamp) -> dict:
        posicion = self.posicion
        precio = cierre * (1 - self.costo)           # se recibe un poco menos
        recibido = posicion.cantidad_btc * precio
        ganancia = recibido - posicion.invertido
        operacion = Operacion(posicion.entrada, apertura, posicion.precio_entrada, precio, posicion.invertido,
                              recibido, ganancia, ganancia / posicion.invertido * 100, posicion.probabilidad)
        self.operaciones.append(operacion)
        self.efectivo += recibido
        self.posicion = None
        icono = "✅" if ganancia > 0 else "🔴"
        return {"tipo": "venta", "momento": momento, "precio": precio, "ganancia": ganancia,
                "rentabilidad_pct": operacion.rentabilidad_pct,
                "mensaje": f"{icono} Bot simulado (experimento) · Venta a {numero(precio)}: {'ganancia' if ganancia > 0 else 'pérdida'} de "
                           f"{numero(abs(ganancia))} USDT ({porcentaje(operacion.rentabilidad_pct / 100, 2, signo=True)})."}

    def resumen(self, precio_actual: float) -> dict:
        valor = self.valor_total(precio_actual)
        realizado = sum(o.ganancia for o in self.operaciones)
        no_realizado = (self.posicion.cantidad_btc * precio_actual - self.posicion.invertido) if self.posicion else 0.0
        ganadoras = sum(o.ganancia > 0 for o in self.operaciones)
        return {
            "saldo_inicial": self.saldo_inicial,
            "efectivo": self.efectivo,
            "valor_total": valor,
            "ganancia_total": valor - self.saldo_inicial,
            "rentabilidad_pct": (valor / self.saldo_inicial - 1) * 100,
            "ganancia_realizada": realizado,
            "ganancia_no_realizada": no_realizado,
            "operaciones": len(self.operaciones),
            "ganadoras": ganadoras,
            "porcentaje_ganadoras": ganadoras / len(self.operaciones) * 100 if self.operaciones else None,
            "posicion": asdict(self.posicion) | {"valor_actual": self.posicion.cantidad_btc * precio_actual}
            if self.posicion else None,
        }

    def tabla_operaciones(self) -> pd.DataFrame:
        return pd.DataFrame([asdict(o) for o in self.operaciones])

    def serie_patrimonio(self) -> pd.DataFrame:
        return pd.DataFrame(self.patrimonio)
