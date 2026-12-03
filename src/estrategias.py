"""Simulación de estrategias de trading con el bot de la aplicación y sus métricas (modelamiento 07)."""
import numpy as np
import pandas as pd

from src.modelado import bootstrap_por_dias

BOT_ACTUAL = "a) Bot actual"
COMPRAR_Y_MANTENER = "c) Comprar y mantener"
SIN_MODELO = "d) Comprar cada 4 h sin modelo"


def alertas_del_modelo(predictor, datos: pd.DataFrame) -> pd.Series:
    """Alerta de la web en cada hora: probabilidad calibrada del modelo final ≥ umbral calibrado.

    `predictor` es el `Predictor` de la app (`app/predictor.py`), así que la regla es la misma del bot en vivo.
    """
    probabilidad = predictor.calibrar(predictor.modelo.predict_proba(datos[predictor.variables])[:, 1])
    return pd.Series(probabilidad >= predictor.umbral, index=datos.index)


def movimiento_esperado(volatilidad_24h, horizonte_h: int):
    """Movimiento esperado del precio en `horizonte_h` horas: volatilidad horaria de 24 h × √horizonte.

    Es la misma escala con la que se define la variable objetivo y solo usa información pasada.
    """
    return volatilidad_24h * np.sqrt(horizonte_h)


def cubre_costos(volatilidad_24h, horizonte_h: int, factor: float, costo_total: float):
    """True cuando el movimiento esperado supera `factor` veces el costo total de una operación."""
    return movimiento_esperado(volatilidad_24h, horizonte_h) > factor * costo_total


def simular_bot(bot, cierres: pd.Series, senal: pd.Series) -> pd.Series:
    """Pasa las velas, una a una, por el bot simulado de la app (`app/bot.py`).

    Así la simulación usa exactamente la regla de compra y venta del bot en vivo. Devuelve el
    patrimonio al inicio y al cierre de cada vela; las operaciones quedan en `bot.tabla_operaciones()`.
    """
    for apertura, cierre in cierres.items():
        bot.procesar_vela(apertura, cierre, np.nan, bool(senal[apertura]))
    al_cierre = bot.serie_patrimonio().set_index("momento")["valor"]
    return pd.concat([pd.Series({cierres.index[0]: bot.saldo_inicial}), al_cierre])


def patrimonio_comprar_y_mantener(cierres: pd.Series, saldo_inicial: float, costo_por_lado: float) -> pd.Series:
    """Patrimonio de comprar BTC al inicio y venderlo al final, pagando costos al comprar y al vender.

    Igual que el bot, la compra se hace al cierre de la primera vela; el primer punto es el capital inicial.
    """
    al_cierre = saldo_inicial / (1 + costo_por_lado) * cierres / cierres.iloc[0]
    al_cierre.iloc[-1] *= 1 - costo_por_lado
    al_cierre.index = al_cierre.index + pd.Timedelta(hours=1)   # momento en que cierra cada vela
    return pd.concat([pd.Series({cierres.index[0]: saldo_inicial}), al_cierre])


def caida_maxima(patrimonio: pd.Series) -> float:
    """Mayor caída desde un máximo previo, en %."""
    return (patrimonio / patrimonio.cummax() - 1).min() * 100


def resumen_estrategia(patrimonio: pd.Series, operaciones: pd.DataFrame, semilla: int) -> dict[str, float]:
    """Rentabilidad total, operaciones, % ganadoras, retorno medio por operación con IC 95 % y caída máxima.

    El intervalo del retorno medio remuestrea días completos (bootstrap por bloques), porque las
    operaciones de un mismo día se parecen entre sí.
    """
    resumen = {
        "rentabilidad total (%)": (patrimonio.iloc[-1] / patrimonio.iloc[0] - 1) * 100,
        "operaciones": len(operaciones),
        "% ganadoras": (operaciones["rentabilidad_pct"] > 0).mean() * 100 if len(operaciones) else np.nan,
        "caída máxima (%)": caida_maxima(patrimonio),
    }
    if len(operaciones) == 0:
        return resumen
    retornos = operaciones.set_index("entrada")["rentabilidad_pct"]
    medio, inferior, superior = bootstrap_por_dias(
        lambda posiciones: retornos.iloc[posiciones].mean(), retornos.index, semilla=semilla,
    )
    return resumen | {"retorno medio por operación (%)": medio, "IC 95 % inferior (%)": inferior,
                      "IC 95 % superior (%)": superior}


def diferencia_rentabilidad(patrimonio: pd.Series, referencia: pd.Series,
                            semilla: int) -> tuple[float, float, float]:
    """Diferencia de rentabilidad total (puntos porcentuales) entre dos estrategias, con IC 95 %.

    Ambas curvas cubren las mismas horas. Se remuestrean días completos de sus retornos horarios y en
    cada remuestra se recalcula la rentabilidad total de cada una. Si el intervalo no incluye el 0, la
    diferencia no se explica por azar.
    """
    retornos = pd.DataFrame({"caso": np.log(patrimonio), "referencia": np.log(referencia)}).diff().dropna()

    def diferencia(posiciones: np.ndarray) -> float:
        total = np.exp(retornos.iloc[posiciones].sum())
        return (total["caso"] - total["referencia"]) * 100

    return bootstrap_por_dias(diferencia, retornos.index, semilla=semilla)


def nombre_filtro(factor: float) -> str:
    """Nombre de la estrategia (b) con filtro de costos de factor `factor`, usado en tablas y figuras."""
    return f"b) Filtro de costos, k = {factor}"


def senales_por_estrategia(alerta: pd.Series, volatilidad_24h: pd.Series, horizonte_h: int,
                           factores: list[float], costo_total: float) -> dict[str, pd.Series]:
    """Señal de compra de cada estrategia que usa el bot: (a) cada alerta, (b) alerta + filtro de costos
    con cada `factor` y (d) comprar siempre, sin modelo."""
    return {
        BOT_ACTUAL: alerta,
        **{nombre_filtro(factor): alerta & cubre_costos(volatilidad_24h, horizonte_h, factor, costo_total)
           for factor in factores},
        SIN_MODELO: pd.Series(True, index=alerta.index),
    }


def simular_estrategias(senales: dict[str, pd.Series], cierres: pd.Series, crear_bot,
                        semilla: int) -> tuple[pd.DataFrame, dict[str, pd.Series]]:
    """Simula cada estrategia con un bot nuevo y agrega comprar y mantener con el mismo capital y costos.

    `crear_bot` es una función sin argumentos que devuelve un bot simulado de la app. Devuelve la tabla
    de métricas (una fila por estrategia) y la curva de patrimonio de cada una.
    """
    resumen, patrimonios = {}, {}
    for nombre, senal in senales.items():
        bot = crear_bot()
        patrimonios[nombre] = simular_bot(bot, cierres, senal)
        resumen[nombre] = resumen_estrategia(patrimonios[nombre], bot.tabla_operaciones(), semilla)
    referencia = crear_bot()
    patrimonios[COMPRAR_Y_MANTENER] = patrimonio_comprar_y_mantener(cierres, referencia.saldo_inicial, referencia.costo)
    resumen[COMPRAR_Y_MANTENER] = resumen_estrategia(
        patrimonios[COMPRAR_Y_MANTENER], pd.DataFrame(columns=["entrada", "rentabilidad_pct"]), semilla,
    )
    return pd.DataFrame(resumen).T, patrimonios


def alertas_al_azar(alerta: pd.Series, operaciones: int, horizonte_h: int, generador: np.random.Generator) -> pd.Series:
    """Señal en `operaciones` horas con alerta elegidas al azar, separadas al menos `horizonte_h` horas.

    La separación garantiza que el bot pueda comprar en todas (nunca está ocupado), y se descartan las
    últimas `horizonte_h` horas para que todas las operaciones alcancen a cerrarse. Así el bot opera
    exactamente `operaciones` veces, igual que la estrategia con la que se compara.
    """
    elegidas: list[pd.Timestamp] = []
    separacion = pd.Timedelta(hours=horizonte_h)
    candidatas = alerta.index[alerta & (alerta.index <= alerta.index[-1] - separacion)]
    for hora in generador.permutation(candidatas):
        if all(abs(hora - otra) >= separacion for otra in elegidas):
            elegidas.append(hora)
            if len(elegidas) == operaciones:
                break
    return pd.Series(alerta.index.isin(elegidas), index=alerta.index)


def control_al_azar(alerta: pd.Series, cierres: pd.Series, operaciones: int, crear_bot, horizonte_h: int,
                    repeticiones: int, semilla: int) -> pd.DataFrame:
    """Rentabilidad total y retorno medio por operación del bot en `repeticiones` selecciones al azar de alertas."""
    generador = np.random.default_rng(semilla)
    resultados = []
    for _ in range(repeticiones):
        bot = crear_bot()
        patrimonio = simular_bot(bot, cierres, alertas_al_azar(alerta, operaciones, horizonte_h, generador))
        resultados.append({
            "rentabilidad total (%)": (patrimonio.iloc[-1] / patrimonio.iloc[0] - 1) * 100,
            "operaciones": len(bot.operaciones),
            "retorno medio por operación (%)": bot.tabla_operaciones()["rentabilidad_pct"].mean(),
        })
    return pd.DataFrame(resultados)
