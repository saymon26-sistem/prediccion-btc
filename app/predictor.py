"""Carga el modelo exportado por modelamiento/03_evaluacion y calcula probabilidades calibradas y señales."""
import json

import joblib
import numpy as np
import pandas as pd
from xgboost import XGBClassifier

from config.parametros import ARCHIVO_METADATOS, ARCHIVO_MODELO, ARCHIVO_MODELO_JSON
from src.variables import preparar_variables


class Predictor:
    """Modelo + calibrador. Usa el formato nativo de XGBoost si existe (no depende de versiones)."""

    def __init__(self) -> None:
        self.metadatos = json.loads(ARCHIVO_METADATOS.read_text(encoding="utf-8"))
        if ARCHIVO_MODELO_JSON.exists():
            self.modelo = XGBClassifier()
            self.modelo.load_model(ARCHIVO_MODELO_JSON)
        else:
            self.modelo = joblib.load(ARCHIVO_MODELO)["modelo"]
        calibrador = self.metadatos["calibrador"]
        self._x_calibrador = np.asarray(calibrador["x"])
        self._y_calibrador = np.asarray(calibrador["y"])
        self.variables = self.metadatos["variables"]
        self.umbral = self.metadatos["umbral"]
        self.tasa_base = self.metadatos["tasa_base"]

    def calibrar(self, probabilidad: np.ndarray) -> np.ndarray:
        """Regresión isotónica: interpolación lineal entre los puntos guardados (con recorte en los extremos)."""
        return np.interp(probabilidad, self._x_calibrador, self._y_calibrador)

    def predecir(self, velas: pd.DataFrame) -> pd.DataFrame:
        """Variables, probabilidad calibrada y señal para cada vela con historia suficiente."""
        datos = preparar_variables(velas).dropna(subset=self.variables)
        probabilidad = self.calibrar(self.modelo.predict_proba(datos[self.variables])[:, 1])
        return datos.assign(probabilidad=probabilidad, senal=probabilidad >= self.umbral)
