"""Asesor educativo: ¿conviene retirar las ganancias del bot o dejarlas trabajando?

No es asesoría financiera. Traduce a lenguaje simple lo que dicen los números del bot:
cuánto se ganó, si la ganancia puede ser suerte (intervalo de confianza), cuánto se ha
devuelto desde el máximo y cómo le fue frente a simplemente mantener BTC.
"""
import pandas as pd

from app.formato import numero
from src.modelado import intervalo_bootstrap

MINIMO_OPERACIONES = 20        # por debajo, la evidencia estadística es insuficiente
DEVOLUCION_ALERTA = 0.5        # alerta si se ha devuelto más de la mitad de la ganancia máxima


def analizar(bot, precio_actual: float, precio_inicial: float) -> dict:
    resumen = bot.resumen(precio_actual)
    patrimonio = bot.serie_patrimonio()
    operaciones = bot.tabla_operaciones()

    maximo = patrimonio["valor"].cummax() if len(patrimonio) else pd.Series([bot.saldo_inicial])
    caida_maxima = ((patrimonio["valor"] / maximo - 1).min() * 100) if len(patrimonio) else 0.0
    ganancia_maxima = maximo.max() - bot.saldo_inicial
    # Parte de la mejor ganancia alcanzada que ya se perdió (solo tiene sentido si hoy hay ganancia)
    devuelto = ((ganancia_maxima - resumen["ganancia_total"]) / ganancia_maxima
                if ganancia_maxima > 0 and resumen["ganancia_total"] > 0 else None)
    mantener_btc = (precio_actual / precio_inicial - 1) * 100

    intervalo = None
    if len(operaciones) >= 5:
        inferior, superior = intervalo_bootstrap(operaciones["rentabilidad_pct"])
        intervalo = {"inferior": inferior, "superior": superior}

    veredicto, titulo, razones = _veredicto(resumen, intervalo, devuelto, mantener_btc)
    return {
        "veredicto": veredicto,
        "titulo": titulo,
        "razones": razones,
        "metricas": {
            "ganancia_total": resumen["ganancia_total"],
            "rentabilidad_pct": resumen["rentabilidad_pct"],
            "rentabilidad_mantener_btc_pct": mantener_btc,
            "ganancia_maxima": ganancia_maxima,
            "porcentaje_devuelto": devuelto * 100 if devuelto is not None else None,
            "caida_maxima_pct": caida_maxima,
            "operaciones": resumen["operaciones"],
            "porcentaje_ganadoras": resumen["porcentaje_ganadoras"],
            "rentabilidad_media_operacion_pct": operaciones["rentabilidad_pct"].mean() if len(operaciones) else None,
            "intervalo_95_operacion_pct": intervalo,
        },
        "aviso": "Herramienta educativa con dinero simulado. No es asesoría financiera.",
    }


def _veredicto(resumen: dict, intervalo: dict | None, devuelto: float | None, mantener_btc: float) -> tuple[str, str, list[str]]:
    ganancia, n = resumen["ganancia_total"], resumen["operaciones"]
    razones = []

    if mantener_btc > resumen["rentabilidad_pct"]:
        razones.append(f"Solo mantener BTC habría rendido {_signo(mantener_btc)} %, más que el bot "
                       f"({_signo(resumen['rentabilidad_pct'])} %).")
    if devuelto is not None and devuelto > DEVOLUCION_ALERTA:
        razones.append(f"El bot ya devolvió el {devuelto:.0%} de su ganancia máxima.")

    if ganancia <= 0:
        razones.insert(0, f"El bot va {_signo(ganancia)} USDT: no hay ganancias que retirar.")
        razones.append("En la evaluación del modelo (modelamiento 03), con comisiones, ninguna estrategia del modelo fue rentable en 2026: "
                       "una racha negativa es lo esperado, no mala suerte.")
        return "sin_ganancias", "No hay ganancias que retirar", razones

    razones.insert(0, f"El bot va {_signo(ganancia)} USDT ({_signo(resumen['rentabilidad_pct'])} %).")
    if n < MINIMO_OPERACIONES:
        razones.append(f"Solo hay {n} operaciones cerradas (se necesitan al menos {MINIMO_OPERACIONES}): "
                       "la ganancia todavía puede ser suerte.")
        return "retirar_parcial", "Asegura una parte", razones
    if intervalo and intervalo["superior"] < 0:
        razones.append("El intervalo de confianza de la rentabilidad por operación es negativo: la ganancia "
                       "acumulada probablemente es suerte y tiende a perderse.")
        return "retirar", "Conviene retirar", razones
    if intervalo and intervalo["inferior"] > 0:
        razones.append("El intervalo de confianza de la rentabilidad por operación es positivo: hay evidencia "
                       "de una ventaja real. Aun así, retirar una parte de forma periódica reduce el riesgo.")
        return "dejar", "Puedes dejarlas trabajando", razones
    razones.append("El intervalo de confianza de la rentabilidad por operación incluye el 0: no hay evidencia "
                   "suficiente de que el bot gane de forma consistente.")
    return "retirar_parcial", "Asegura una parte", razones


def _signo(valor: float) -> str:
    return f"{'+' if valor > 0 else '−' if valor < 0 else ''}{numero(abs(valor))}"
