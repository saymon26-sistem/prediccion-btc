"""Parámetros únicos del proyecto: rutas, periodo de datos y definición de la variable objetivo."""
from pathlib import Path

# Rutas (relativas a la raíz del proyecto, funcionan desde cualquier carpeta)
RAIZ = Path(__file__).resolve().parents[1]
RUTA_RAW = RAIZ / "data" / "raw"                 # zips originales de Binance
RUTA_MODIFICADA = RAIZ / "data" / "modificado"   # datos limpios y con variables
RUTA_TRAIN_TEST = RAIZ / "data" / "train_test"   # particiones para el modelamiento
RUTA_MODELOS = RAIZ / "models"
RUTA_FIGURAS = RAIZ / "reports" / "figures"

# Datos de Binance
SIMBOLO = "BTCUSDT"
INTERVALO = "1h"
MES_INICIO = "2021-01"
MES_FIN = "2026-10"          # último mes completo publicado
URL_BASE = "https://data.binance.vision/data/spot/monthly/klines"
ARCHIVO_VELAS = RUTA_MODIFICADA / f"{SIMBOLO.lower()}_{INTERVALO}_limpio.parquet"
ARCHIVO_DATASET = RUTA_MODIFICADA / "dataset_modelo.parquet"

# Variable objetivo: ¿en las próximas HORIZONTE_H horas el precio sube más de UMBRAL_SIGMAS
# veces el movimiento esperado según la volatilidad reciente?
HORIZONTE_H = 4
UMBRAL_SIGMAS = 1.0

# Sensibilidad del objetivo (modelamiento 06): rejilla de horizontes y umbrales alternativos
HORIZONTES_SENSIBILIDAD = [2, 4, 8]
UMBRALES_SENSIBILIDAD = [0.5, 1.0, 1.5]

# Modelado: partición temporal (entrenamiento ≤ FIN_ENTRENAMIENTO < validación ≤ FIN_VALIDACION < prueba)
FIN_ENTRENAMIENTO = "2024-12-31"
FIN_VALIDACION = "2025-12-31"
SEMILLA = 42
PARTICIONES_CV = 5           # pliegues de la validación cruzada temporal
ITERACIONES_BUSQUEDA = 20    # combinaciones de hiperparámetros probadas por modelo
COMISION = 0.001             # comisión de Binance spot por operación (0.1 %, se paga al comprar y al vender)
DESLIZAMIENTO = 0.0005       # diferencia estimada entre el precio esperado y el ejecutado (0.05 % por operación)
# Simulación de estrategias (modelamiento 07)
FACTORES_FILTRO_COSTOS = [1, 2, 3]   # k: el movimiento esperado debe superar k veces el costo total de operar
FRACCION_SIMULACION = 1.0            # todo el capital en cada compra, para comparar con comprar y mantener
PATRIMONIO_INICIAL = 1.0             # patrimonio relativo: 1 = capital inicial
REPETICIONES_CONTROL_AZAR = 1000     # simulaciones con alertas elegidas al azar (control del filtro)
FACTOR_FILTRO_COSTOS = 3             # k elegido en el modelamiento 07 para el bot de la web (0 = sin filtro)
ARCHIVO_CANDIDATOS = RUTA_MODELOS / "candidatos.joblib"     # modelos ajustados en modelamiento/02
ARCHIVO_MODELO = RUTA_MODELOS / "modelo_btc.joblib"
ARCHIVO_MODELO_JSON = RUTA_MODELOS / "modelo_btc.json"      # formato nativo de XGBoost (portable)
ARCHIVO_METADATOS = RUTA_MODELOS / "metadatos.json"         # umbral, calibrador, variables y resultados
