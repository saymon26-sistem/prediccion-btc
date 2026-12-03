"""Partición temporal, selección del umbral de decisión y métricas de evaluación."""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.compose import make_column_transformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score, f1_score, precision_recall_curve,
    precision_score, recall_score, roc_auc_score,
)
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


def particion_temporal(datos: pd.DataFrame, fin_entrenamiento: str, fin_validacion: str,
                       embargo: int) -> dict[str, pd.DataFrame]:
    """Divide por fechas en entrenamiento, validación y prueba.

    Se descartan las últimas `embargo` filas de entrenamiento y validación: su objetivo
    se calcula con precios del periodo siguiente, lo que filtraría información.
    """
    inicio_validacion = pd.Timestamp(fin_entrenamiento, tz="UTC") + pd.Timedelta(days=1)
    inicio_prueba = pd.Timestamp(fin_validacion, tz="UTC") + pd.Timedelta(days=1)
    return {
        "entrenamiento": datos[datos.index < inicio_validacion].iloc[:-embargo],
        "validación": datos[(datos.index >= inicio_validacion) & (datos.index < inicio_prueba)].iloc[:-embargo],
        "prueba": datos[datos.index >= inicio_prueba],
    }


# Nombre de cada partición y su archivo en data/train_test (sin tildes en los nombres de archivo)
ARCHIVOS_PARTICION = {"entrenamiento": "entrenamiento.parquet", "validación": "validacion.parquet",
                      "prueba": "prueba.parquet"}


def guardar_particiones(particiones: dict[str, pd.DataFrame], carpeta: Path) -> None:
    carpeta.mkdir(parents=True, exist_ok=True)
    for nombre, datos in particiones.items():
        datos.to_parquet(carpeta / ARCHIVOS_PARTICION[nombre])


def cargar_particiones(carpeta: Path) -> dict[str, pd.DataFrame]:
    return {nombre: pd.read_parquet(carpeta / archivo) for nombre, archivo in ARCHIVOS_PARTICION.items()}


def umbral_optimo(y_real: pd.Series, probabilidad: np.ndarray) -> float:
    """Umbral de probabilidad que maximiza el F1 (se elige en validación, nunca en prueba)."""
    precision, recall, umbrales = precision_recall_curve(y_real, probabilidad)
    f1 = 2 * precision * recall / np.clip(precision + recall, 1e-12, None)
    return float(umbrales[np.argmax(f1[:-1])])


def probabilidad_fuera_de_muestra(modelo, X: pd.DataFrame, y: pd.Series, cv) -> pd.Series:
    """Probabilidades de validación cruzada temporal.

    Cada bloque se predice con un modelo entrenado solo con los bloques anteriores; el primer
    bloque queda sin predicción y se descarta. Sirve para elegir el umbral sin usar validación.
    """
    probabilidad = pd.Series(np.nan, index=X.index)
    for entrena, valida in cv.split(X):
        ajustado = clone(modelo).fit(X.iloc[entrena], y.iloc[entrena])
        probabilidad.iloc[valida] = ajustado.predict_proba(X.iloc[valida])[:, 1]
    return probabilidad.dropna()


def umbral_fuera_de_muestra(modelo, X: pd.DataFrame, y: pd.Series, cv) -> float:
    """Umbral que maximiza el F1 usando solo el entrenamiento (validación cruzada temporal)."""
    probabilidad = probabilidad_fuera_de_muestra(modelo, X, y, cv)
    return umbral_optimo(y.loc[probabilidad.index], probabilidad.to_numpy())


def con_pesos_de_clase(modelo, y: pd.Series):
    """Copia sin entrenar del modelo con `scale_pos_weight` = negativos / positivos de `y`.

    Es la regla del modelamiento 02 para el desbalance, recalculada para cada variable objetivo.
    """
    return clone(modelo).set_params(scale_pos_weight=(1 - y.mean()) / y.mean())


# Métricas que miden qué tan bien un puntaje ordena los casos, sin depender de un umbral
METRICAS_ORDEN = {"ROC-AUC": roc_auc_score, "PR-AUC": average_precision_score}


def metricas_orden(y_real: pd.Series, puntaje: np.ndarray) -> dict[str, float]:
    """ROC-AUC y PR-AUC del puntaje."""
    return {nombre: metrica(y_real, puntaje) for nombre, metrica in METRICAS_ORDEN.items()}


def metricas(y_real: pd.Series, probabilidad: np.ndarray, umbral: float) -> dict[str, float]:
    """Métricas de clasificación con el umbral dado y métricas independientes del umbral."""
    prediccion = (probabilidad >= umbral).astype(int)
    return {
        "F1": f1_score(y_real, prediccion),
        "precisión": precision_score(y_real, prediccion, zero_division=0),
        "recall": recall_score(y_real, prediccion),
        **metricas_orden(y_real, probabilidad),
    }


def evaluar_modelo(modelo, X_entrenamiento: pd.DataFrame, y_entrenamiento: pd.Series,
                   X_evaluacion: pd.DataFrame, y_evaluacion: pd.Series, cv) -> tuple[dict[str, float], np.ndarray]:
    """Entrena con todo el entrenamiento y mide en el conjunto de evaluación.

    El umbral del F1 se elige solo con el entrenamiento (validación cruzada temporal), así que ninguna
    métrica se ajusta mirando el conjunto evaluado. "PR-AUC / azar" es cuántas veces supera el PR-AUC
    a la frecuencia del evento. Devuelve las métricas y la probabilidad en el conjunto evaluado.
    """
    umbral = umbral_fuera_de_muestra(modelo, X_entrenamiento, y_entrenamiento, cv)
    probabilidad = clone(modelo).fit(X_entrenamiento, y_entrenamiento).predict_proba(X_evaluacion)[:, 1]
    resultado = metricas(y_evaluacion, probabilidad, umbral)
    return {"umbral": umbral, **resultado, "PR-AUC / azar": resultado["PR-AUC"] / y_evaluacion.mean()}, probabilidad


def logistica_linea_base(numericas: list[str], categoricas: tuple[str, ...] = ()) -> Pipeline:
    """Regresión logística simple para usar como línea base.

    Estandariza las variables numéricas y convierte las categóricas en indicadores (una columna
    por categoría). Usa pesos de clase, igual que los modelos del modelamiento 02.
    """
    return make_pipeline(
        make_column_transformer((StandardScaler(), list(numericas)), (OneHotEncoder(), list(categoricas))),
        LogisticRegression(class_weight="balanced", max_iter=2000),
    )


def simular_operaciones(retorno_futuro: pd.Series, senal: pd.Series,
                        horizonte_h: int, costo_por_lado: float) -> pd.DataFrame:
    """Compra en cada señal y vende `horizonte_h` horas después, sin superponer operaciones.

    `costo_por_lado` (comisión + deslizamiento) se descuenta dos veces: al comprar y al vender.
    """
    entradas, libre_desde = [], None
    for fecha in senal.index[senal.astype(bool)]:
        if libre_desde is None or fecha >= libre_desde:
            entradas.append(fecha)
            libre_desde = fecha + pd.Timedelta(hours=horizonte_h)
    bruto = retorno_futuro.loc[entradas]
    return pd.DataFrame({"retorno_bruto": bruto, "retorno_neto": bruto - 2 * costo_por_lado})


def intervalo_bootstrap(valores: pd.Series, repeticiones: int = 5000,
                        semilla: int = 42) -> tuple[float, float]:
    """Intervalo de confianza del 95 % para la media, por remuestreo (bootstrap)."""
    generador = np.random.default_rng(semilla)
    medias = generador.choice(valores.to_numpy(), size=(repeticiones, len(valores))).mean(axis=1)
    inferior, superior = np.percentile(medias, [2.5, 97.5])
    return float(inferior), float(superior)


def resumen_operaciones(operaciones: pd.DataFrame) -> dict[str, float]:
    """Operaciones, retornos medios, IC 95 % del retorno neto, % ganadoras y retorno acumulado (en %)."""
    neto = operaciones["retorno_neto"]
    inferior, superior = intervalo_bootstrap(neto)
    return {
        "operaciones": len(operaciones),
        "retorno medio bruto (%)": operaciones["retorno_bruto"].mean() * 100,
        "retorno medio neto (%)": neto.mean() * 100,
        "IC 95 % inferior (%)": inferior * 100,
        "IC 95 % superior (%)": superior * 100,
        "% ganadoras (neto)": (neto > 0).mean() * 100,
        "retorno acumulado neto (%)": ((1 + neto).prod() - 1) * 100,
    }


def elegir_sin_sobreajuste(resultados_cv: dict) -> int:
    """Criterio de selección para `RandomizedSearchCV(refit=...)` (regla de un error estándar).

    Entre las combinaciones cuyo puntaje de validación cruzada está a menos de una desviación
    del mejor (empate estadístico), elige la de menor brecha entre entrenamiento y validación.
    Requiere `return_train_score=True`.
    """
    resultados = pd.DataFrame(resultados_cv)
    mejor = resultados["mean_test_score"].idxmax()
    limite = resultados.loc[mejor, "mean_test_score"] - resultados.loc[mejor, "std_test_score"]
    empatados = resultados[resultados["mean_test_score"] >= limite]
    brecha = empatados["mean_train_score"] - empatados["mean_test_score"]
    return int(brecha.idxmin())


def bootstrap_por_dias(estadistico, indice: pd.DatetimeIndex, repeticiones: int = 2000,
                       semilla: int = 42) -> tuple[float, float, float]:
    """Valor observado de un estadístico e intervalo de confianza del 95 %.

    Remuestrea **días completos** (bootstrap por bloques) para respetar la dependencia entre
    horas consecutivas. `estadistico` recibe las posiciones de las filas elegidas y devuelve un
    número. Devuelve (valor observado, límite inferior, límite superior).
    """
    dias = indice.floor("D")
    posiciones_por_dia = [np.flatnonzero(dias == dia) for dia in dias.unique()]
    generador = np.random.default_rng(semilla)
    remuestras = [
        estadistico(np.concatenate([posiciones_por_dia[i] for i in
                                    generador.integers(0, len(posiciones_por_dia), len(posiciones_por_dia))]))
        for _ in range(repeticiones)
    ]
    inferior, superior = np.percentile(remuestras, [2.5, 97.5])
    return estadistico(np.arange(len(indice))), float(inferior), float(superior)


def diferencia_por_dias(metrica, caso: tuple[pd.Series, np.ndarray], referencia: tuple[pd.Series, np.ndarray],
                        repeticiones: int = 2000, semilla: int = 42) -> tuple[float, float, float]:
    """Diferencia `metrica(caso) − metrica(referencia)` con su intervalo de confianza del 95 %.

    Cada argumento es un par (valores reales, puntaje o predicción) sobre las mismas horas. Sirve
    para comparar dos modelos frente al mismo objetivo o un mismo modelo frente a dos objetivos.
    """
    (real, puntaje), (real_referencia, puntaje_referencia) = (
        (np.asarray(valores), np.asarray(prediccion)) for valores, prediccion in (caso, referencia)
    )

    def diferencia(posiciones: np.ndarray) -> float:
        return (metrica(real[posiciones], puntaje[posiciones])
                - metrica(real_referencia[posiciones], puntaje_referencia[posiciones]))

    return bootstrap_por_dias(diferencia, caso[0].index, repeticiones, semilla)


def resumen_diferencia(diferencia: float, inferior: float, superior: float) -> dict[str, float | str]:
    """Diferencia con su IC 95 % y si es significativa (el intervalo no incluye el 0)."""
    return {
        "diferencia": diferencia,
        "IC 95 % inferior": inferior,
        "IC 95 % superior": superior,
        "¿significativa?": "sí" if inferior > 0 or superior < 0 else "no",
    }


def bootstrap_mejora_f1(y_real: pd.Series, prediccion: np.ndarray, prediccion_base: np.ndarray,
                        repeticiones: int = 2000, semilla: int = 42) -> tuple[float, float, float]:
    """Mejora de F1 del modelo sobre la línea base, con intervalo de confianza del 95 % (bootstrap por días)."""
    return diferencia_por_dias(f1_score, (y_real, prediccion), (y_real, prediccion_base), repeticiones, semilla)
