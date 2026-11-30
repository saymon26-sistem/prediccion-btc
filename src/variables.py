"""Variables explicativas (indicadores técnicos) y variable objetivo.

Este módulo lo usan tanto los notebooks como la aplicación web, para que el modelo
desplegado reciba exactamente las mismas variables con las que se entrenó.
"""
import numpy as np
import pandas as pd

# Variables candidatas: indicadores técnicos clásicos y de régimen de volatilidad
VARIABLES = [
    "log_retorno", "rango_pct", "volatilidad_24h", "rsi_14", "macd_hist",
    "bb_posicion", "dist_media_50", "volumen_rel", "presion_compra",
    "vol_4h_rel", "vol_24h_rel", "rango_rel", "retorno_24h",
]
VARIABLES_CALENDARIO = ["hora_sin", "hora_cos", "fin_de_semana"]

# Descartadas en el modelado: redundantes entre sí (correlación ≈ 0,90) y sin aporte al modelo
VARIABLES_DESCARTADAS = ["log_retorno", "rsi_14", "bb_posicion", "dist_media_50"]
VARIABLES_MODELO = [v for v in VARIABLES if v not in VARIABLES_DESCARTADAS] + VARIABLES_CALENDARIO


def calcular_rsi(cierre: pd.Series, periodo: int = 14) -> pd.Series:
    """RSI de Wilder (media exponencial con alpha = 1/periodo)."""
    delta = cierre.diff()
    suavizar = dict(alpha=1 / periodo, adjust=False, min_periods=periodo)
    ganancia = delta.clip(lower=0).ewm(**suavizar).mean()
    perdida = (-delta.clip(upper=0)).ewm(**suavizar).mean()
    return 100 - 100 / (1 + ganancia / perdida)


def agregar_indicadores(velas: pd.DataFrame) -> pd.DataFrame:
    """Agrega las variables explicativas. Todas usan solo información pasada."""
    cierre = velas["close"]
    media_20, desv_20 = cierre.rolling(20).mean(), cierre.rolling(20).std()
    macd = cierre.ewm(span=12, adjust=False).mean() - cierre.ewm(span=26, adjust=False).mean()
    log_retorno = np.log(cierre).diff()
    volatilidad_24h = log_retorno.rolling(24).std()
    rango_pct = (velas["high"] - velas["low"]) / cierre

    return velas.assign(
        log_retorno=log_retorno,
        rango_pct=rango_pct,
        volatilidad_24h=volatilidad_24h,
        rsi_14=calcular_rsi(cierre),
        macd_hist=macd - macd.ewm(span=9, adjust=False).mean(),
        bb_posicion=(cierre - (media_20 - 2 * desv_20)) / (4 * desv_20),
        dist_media_50=cierre / cierre.rolling(50).mean() - 1,
        volumen_rel=velas["volume"] / velas["volume"].rolling(24 * 7).mean(),
        presion_compra=velas["taker_buy_base"] / velas["volume"],
        vol_4h_rel=log_retorno.rolling(4).std() / volatilidad_24h,
        vol_24h_rel=volatilidad_24h / log_retorno.rolling(24 * 7).std(),
        rango_rel=rango_pct / rango_pct.rolling(24 * 7).mean(),
        retorno_24h=np.log(cierre).diff(24),
    )


def agregar_calendario(velas: pd.DataFrame) -> pd.DataFrame:
    """Agrega la hora del día (codificada en seno/coseno, porque es cíclica) y si es fin de semana."""
    angulo = 2 * np.pi * velas.index.hour / 24
    return velas.assign(
        hora_sin=np.sin(angulo),
        hora_cos=np.cos(angulo),
        fin_de_semana=(velas.index.dayofweek >= 5).astype(int),
    )


def preparar_variables(velas: pd.DataFrame) -> pd.DataFrame:
    """Todas las variables del modelo (indicadores + calendario). La usa también la app web."""
    return velas.pipe(agregar_indicadores).pipe(agregar_calendario)


def agregar_objetivo(velas: pd.DataFrame, horizonte_h: int, umbral_sigmas: float) -> pd.DataFrame:
    """Agrega la variable objetivo, relativa a la volatilidad del momento.

    - `movimiento_esperado`: desviación esperada del precio en `horizonte_h` horas
      (volatilidad horaria de las últimas 24 h escalada por raíz de `horizonte_h`).
    - `retorno_futuro`: cambio real del cierre en `horizonte_h` horas.
    - `objetivo`: 1 si `retorno_futuro` supera `umbral_sigmas` veces el `movimiento_esperado`.

    Así una subida de 1 % cuenta como "fuerte" en un día tranquilo y no en uno agitado, y la
    proporción de positivos se mantiene estable entre años. Usa datos FUTUROS: `retorno_futuro`
    y `retorno_normalizado` nunca deben entrar como variables explicativas.
    """
    volatilidad_24h = np.log(velas["close"]).diff().rolling(24).std()
    movimiento_esperado = volatilidad_24h * np.sqrt(horizonte_h)
    retorno_futuro = velas["close"].shift(-horizonte_h) / velas["close"] - 1
    retorno_normalizado = retorno_futuro / movimiento_esperado
    return velas.assign(
        movimiento_esperado=movimiento_esperado,
        retorno_futuro=retorno_futuro,
        retorno_normalizado=retorno_normalizado,
        objetivo=(retorno_normalizado > umbral_sigmas).astype("Int64").where(retorno_normalizado.notna()),
    )


def construir_dataset(velas: pd.DataFrame, horizonte_h: int, umbral_sigmas: float) -> pd.DataFrame:
    """Variables y objetivo de cada vela, sin las filas que no tienen historia u objetivo suficientes.

    Es el conjunto de datos del modelo (cuadernillo 03). Se descartan las primeras filas, porque las
    ventanas móviles necesitan hasta 7 días de historia, y las últimas `horizonte_h`, sin objetivo.
    """
    return (
        velas
        .pipe(preparar_variables)
        .pipe(agregar_objetivo, horizonte_h, umbral_sigmas)
        .dropna(subset=VARIABLES + VARIABLES_CALENDARIO + ["objetivo"])
        .astype({"objetivo": "int64"})
    )
