"""Partición temporal, selección del umbral de decisión y métricas de evaluación."""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import (
    average_precision_score, f1_score, precision_recall_curve,
    precision_score, recall_score, roc_auc_score,
)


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


def metricas(y_real: pd.Series, probabilidad: np.ndarray, umbral: float) -> dict[str, float]:
    """Métricas de clasificación con el umbral dado y métricas independientes del umbral."""
    prediccion = (probabilidad >= umbral).astype(int)
    return {
        "F1": f1_score(y_real, prediccion),
        "precisión": precision_score(y_real, prediccion, zero_division=0),
        "recall": recall_score(y_real, prediccion),
        "ROC-AUC": roc_auc_score(y_real, probabilidad),
        "PR-AUC": average_precision_score(y_real, probabilidad),
    }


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


def bootstrap_mejora_f1(y_real: pd.Series, prediccion: np.ndarray, prediccion_base: np.ndarray,
                        repeticiones: int = 2000, semilla: int = 42) -> tuple[float, float, float]:
    """Mejora de F1 del modelo sobre la línea base, con intervalo de confianza del 95 %.

    Remuestrea **días completos** (bootstrap por bloques) para respetar la dependencia
    entre horas consecutivas. Devuelve (mejora observada, límite inferior, límite superior).
    """
    dias = y_real.index.floor("D")
    posiciones_por_dia = [np.flatnonzero(dias == dia) for dia in dias.unique()]
    real = y_real.to_numpy()

    def mejora(posiciones: np.ndarray) -> float:
        return (f1_score(real[posiciones], prediccion[posiciones])
                - f1_score(real[posiciones], prediccion_base[posiciones]))

    generador = np.random.default_rng(semilla)
    mejoras = [
        mejora(np.concatenate([posiciones_por_dia[i] for i in
                               generador.integers(0, len(posiciones_por_dia), len(posiciones_por_dia))]))
        for _ in range(repeticiones)
    ]
    inferior, superior = np.percentile(mejoras, [2.5, 97.5])
    return mejora(np.arange(len(real))), float(inferior), float(superior)
