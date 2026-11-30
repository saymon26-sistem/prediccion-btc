# Predicción de movimientos de Bitcoin (BTC/USDT) con Machine Learning

Proyecto de Análisis de Datos · Simon Hurtado · Ingeniería de Sistemas, Fundación Universitaria Los Libertadores

**Pregunta:** ¿el precio de Bitcoin subirá en las próximas 4 horas más de lo que normalmente se mueve (más de 1 desviación esperada según la volatilidad reciente)?
Clasificación binaria supervisada (métrica F1) con datos horarios de Binance desde 2021, desplegada en una aplicación web.

## Resultados

Evaluación final en **prueba (enero–octubre 2026)**, con datos que ningún paso anterior usó (`modelamiento/03_evaluacion` y `05_direccion_y_lineas_base`):

- **Desempeño:** F1 ≈ 0,30 frente a 0,24 de la línea base "siempre sube"; PR-AUC ≈ 0,22 frente a 0,136 del azar; ROC-AUC ≈ 0,66. La mejora sobre "siempre sube" es estadísticamente significativa.
- **Anticipa CUÁNDO, no HACIA DÓNDE.** Con la misma probabilidad, el ROC-AUC es 0,660 para subidas fuertes, 0,632 para bajadas fuertes y 0,674 para movimientos fuertes en cualquier dirección; la diferencia entre subidas y bajadas no es significativa. Tras una señal aumentan casi por igual las subidas (13,6 % → 20,8 %) y las bajadas fuertes (13,9 % → 19,8 %), y el retorno medio a 4 h es prácticamente cero.
- **Mejora pequeña pero medible sobre reglas simples.** Una regresión logística con solo `vol_24h_rel` logra ROC-AUC 0,605, y con la hora del día 0,62–0,63; XGBoost (0,660) las supera de forma significativa en ROC-AUC.
- **Elección del modelo:** en validación, XGBoost, Random Forest y la regresión logística empatan estadísticamente en F1.
- **Valor económico:** con comisión y deslizamiento ninguna estrategia de compra es rentable.

**Recomendación:** usar el modelo como **alerta de volatilidad** para la gestión de riesgo, no como señal de compra.

## Limitaciones

Detalladas en `modelamiento/03_evaluacion` (sección 10.3). Ninguna cambia las conclusiones:

- **La exploración usó todo el periodo, incluida la prueba.** Solo orientó decisiones cualitativas (variables de calendario y descarte de redundantes); el descarte se confirmó con validación cruzada solo en entrenamiento.
- **La validación 2025 se usó para elegir modelo, umbral, calibrador y cuantiles de la simulación.** Son pocas elecciones y la prueba 2026 no intervino; sus cifras quedan muy cerca de las de validación.
- **PyCaret valida sin separación entre pliegues.** Afecta ≈ 0,07 % de cada pliegue y solo se usó para preseleccionar familias de modelos.
- **`shift(-4)` cuenta filas, no horas.** Junto a los 7 huecos (16 horas faltantes) el horizonte real es de 5 a 8 h, en 28 de 50.932 filas (0,055 %), todas de entrenamiento.
- **Inherentes:** la señal es débil porque el mercado es casi eficiente, y los costos de operar superan la ventaja estadística.

## Estructura

```
prediccion-btc/
├── data/
│   ├── raw/                   # zips originales de Binance (no se modifican)
│   ├── modificado/            # velas limpias y dataset con variables y objetivo
│   └── train_test/            # entrenamiento (2021-2024), validación (2025) y prueba (2026)
├── cuadernillos/
│   ├── 01_exploracion.ipynb   # descarga, calidad y análisis exploratorio
│   ├── 02_limpieza.ipynb      # limpieza → data/modificado
│   ├── 03_preparacion.ipynb   # variables, objetivo, selección y partición → data/train_test
│   └── 04_enfoque_aprendizaje.ipynb  # por qué clasificación y no regresión
├── modelamiento/
│   ├── 01_pycaret_comparacion.ipynb          # compara 12 clasificadores (Python 3.11)
│   ├── 02_random_forest_hiperparametros.ipynb # búsqueda de hiperparámetros y diagnóstico
│   ├── 03_evaluacion.ipynb                   # prueba, significancia, calibración, simulación y modelo final
│   ├── 04_desbalance.ipynb                   # ¿hace falta tratar el desbalance? pesos, submuestreo y SMOTE
│   └── 05_direccion_y_lineas_base.ipynb      # ¿predice la dirección? y comparación con reglas simples
├── src/                       # funciones reutilizables (datos, variables, modelado, gráficos)
├── config/parametros.py       # rutas, periodo de datos y definición del objetivo
├── models/                    # modelo final (json + metadatos) para la web
├── reports/                   # figuras y justificación del tema
├── presentacion/              # diapositivas de la exposición
├── app/ · frontend/           # aplicación web (FastAPI + Vue) con bot simulado
├── Dockerfile · render.yaml   # despliegue
├── requirements.txt           # notebooks
└── requirements-app.txt       # aplicación web
```

## Cómo ejecutar

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Ejecutar los notebooks **en orden**, cada uno desde su carpeta:

1. `cuadernillos/01_exploracion` → `02_limpieza` → `03_preparacion` (el 01 descarga los datos la primera vez).
2. `modelamiento/01_pycaret_comparacion` usa un entorno aparte con **Python 3.11**, porque PyCaret no funciona en versiones nuevas. Las instrucciones están en el propio notebook.
3. `modelamiento/02_random_forest_hiperparametros` → `03_evaluacion` (este último exporta el modelo de la web).
4. Análisis complementarios, que no modifican el modelo: `modelamiento/04_desbalance` y `05_direccion_y_lineas_base`.

## Fuente de datos
[Binance Public Data](https://data.binance.vision) — velas (*klines*) spot mensuales, públicas y sin API key.

## Aplicación web

Web propia (sin plantillas ni constructores de páginas): **FastAPI** en el backend y **Vue 3** en el frontend.

| Sección | Qué muestra |
|---|---|
| Ahora | Probabilidad calibrada de una subida fuerte en las próximas 4 h, señal, precio y actividad en vivo |
| Bot simulado | Valor, ganancias y pérdidas, posición abierta, comparación con mantener BTC y todas las operaciones |
| ¿Retirar o dejar? | Análisis de si conviene retirar ganancias: suerte frente a ventaja real (intervalo de confianza), caída desde el máximo |
| Cómo se evaluó | Resultados de `modelamiento/03_evaluacion`: F1, significancia, diagnóstico de ajuste, importancia de variables, simulación con costos |
| Proyecto | Metodología, limitaciones y configuración |

**Bot simulado (paper trading):** opera con dinero ficticio sobre precios reales de Binance. Con cada señal compra con una
fracción del efectivo y vende 4 horas después, pagando comisión y deslizamiento. Es **determinista**: al arrancar
reconstruye todo su historial desde `BOT_INICIO`, así no pierde nada aunque el servidor se reinicie.

### Ejecutar en local

```bash
pip install -r requirements.txt -r requirements-app.txt
cd frontend && npm install && npm run build && cd ..   # compila la web en app/static
uvicorn app.main:app --reload                          # http://localhost:8000
```
Para desarrollar la interfaz con recarga automática: `npm run dev` dentro de `frontend/` (abre http://localhost:5173).
Sin internet: `FUENTE_DATOS=archivo` usa `data/modificado/btcusdt_1h_limpio.parquet`.

### Avisos por Telegram (opcional)
1. En Telegram, habla con **@BotFather**, envía `/newbot` y copia el *token* que te da.
2. Escríbele cualquier mensaje a tu bot nuevo.
3. Abre `https://api.telegram.org/bot<TOKEN>/getUpdates` en el navegador y copia el número de `"chat":{"id": ...}`.
4. Copia `.env.ejemplo` como `.env` y completa `TELEGRAM_TOKEN` y `TELEGRAM_CHAT_ID`.
5. Prueba: `python -m app.notificaciones` (debe llegarte un mensaje).

### Desplegar en Render (gratis)
1. Sube el proyecto a GitHub (los datos y el `.env` no se suben; los modelos sí).
2. En Render: **New → Blueprint** → elige el repositorio. Render lee `render.yaml` y construye el `Dockerfile`.
3. En el servicio, pestaña **Environment**, escribe `TELEGRAM_TOKEN` y `TELEGRAM_CHAT_ID`.
4. El plan gratis apaga el servidor tras 15 minutos sin visitas. El bot no pierde historial (lo reconstruye al
   despertar), pero los avisos de Telegram solo llegan mientras está encendido. Para mantenerlo activo, configura un
   monitor gratuito (por ejemplo UptimeRobot) que visite `https://<tu-app>.onrender.com/api/salud` cada 10 minutos.
