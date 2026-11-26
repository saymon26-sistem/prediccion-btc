"""Estilo común de gráficos, guardado de figuras y utilidades de análisis para el EDA."""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

DIAS_SEMANA = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]


def configurar_estilo() -> None:
    """Formato de tablas y gráficos usado en todos los notebooks."""
    pd.set_option("display.float_format", "{:,.4f}".format)
    pd.set_option("display.max_columns", 30)
    sns.set_theme(style="whitegrid", palette="deep")
    plt.rcParams.update({"figure.figsize": (12, 4), "axes.titleweight": "bold"})


def guardar_figura(fig: plt.Figure, nombre: str, carpeta: Path) -> None:
    """Guarda la figura en PNG (para el informe y las diapositivas)."""
    carpeta.mkdir(parents=True, exist_ok=True)
    fig.savefig(carpeta / f"{nombre}.png", dpi=150, bbox_inches="tight")


def tasa_por_cuantil(df: pd.DataFrame, columna: str, objetivo: str = "objetivo",
                     cuantiles: int = 10) -> pd.Series:
    """Porcentaje de la clase positiva en cada cuantil de `columna`."""
    grupos = pd.qcut(df[columna], cuantiles, labels=range(1, cuantiles + 1))
    return df.groupby(grupos, observed=True)[objetivo].mean() * 100
