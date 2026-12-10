# Predicción de movimientos de Bitcoin (BTC/USDT) con Machine Learning

Proyecto de Análisis de Datos · Simon Hurtado · Ingeniería de Sistemas, Fundación Universitaria Los Libertadores

**Pregunta:** ¿el precio de Bitcoin subirá en las próximas 4 horas más de lo que normalmente se mueve (más de 1 desviación esperada según la volatilidad reciente)?
Clasificación binaria supervisada (métrica F1) con datos horarios de Binance desde 2021, desplegada en una aplicación web.

**Aplicación en vivo:** https://prediccion-btc.onrender.com (alerta de movimiento fuerte, bot simulado con precios reales y metas de retiro). Si tarda en cargar, el servidor gratuito se está encendiendo; espera unos segundos.

**Informe escrito (APA 7):** [`presentacion/informe_prediccion_btc.docx`](presentacion/informe_prediccion_btc.docx)

## Resultados

Evaluación final en **prueba (enero–octubre 2026)**, con datos que ningún paso anterior usó (`modelamiento/03_evaluacion` y `05_direccion_y_lineas_base`):

- **Desempeño:** F1 ≈ 0,30 frente a 0,24 de la línea base "siempre sube"; PR-AUC ≈ 0,22 frente a 0,136 del azar; ROC-AUC ≈ 0,66. La mejora sobre "siempre sube" es estadísticamente significativa.
- **Anticipa CUÁNDO, no HACIA DÓNDE.** Con la misma probabilidad, el ROC-AUC es 0,660 para subidas fuertes, 0,632 para bajadas fuertes y 0,674 para movimientos fuertes en cualquier dirección; la diferencia entre subidas y bajadas no es significativa. Tras una señal aumentan casi por igual las subidas (13,6 % → 20,8 %) y las bajadas fuertes (13,9 % → 19,8 %), y el retorno medio a 4 h es prácticamente cero.
- **Mejora pequeña pero medible sobre reglas simples.** Una regresión logística con solo `vol_24h_rel` logra ROC-AUC 0,605, y con la hora del día 0,62–0,63; XGBoost (0,660) las supera de forma significativa en ROC-AUC.
- **Elección del modelo:** en validación, XGBoost, Random Forest y la regresión logística empatan estadísticamente en F1.
- **Valor económico:** con comisión y deslizamiento ninguna estrategia de compra es rentable. En `modelamiento/07_estrategias_bot`, ninguna regla del bot supera a comprar y mantener BTC, ni en validación 2025 ni en prueba 2026. Un **filtro de costos** (comprar solo si el movimiento esperado supera 3 veces el 0,3 % de costos) reduce la pérdida simulada (invirtiendo todo el capital en cada compra) de −93,9 % a −34,6 % en 2025 y de −91,5 % a −36,4 % en 2026, porque opera menos: cada operación sigue perdiendo en promedio entre 0,25 % y 0,30 %. Un control con 1.000 selecciones al azar del mismo número de alertas (165) da en promedio −37,2 % en 2025, y el 33 % de ellas iguala o supera al filtro: no hay evidencia de que el filtro elija mejores momentos que el azar.
- **¿Por qué 4 h y 1σ?** En `modelamiento/06_sensibilidad_objetivo`, con 9 definiciones alternativas del objetivo, 4 h / 1σ resulta razonable. Los umbrales más altos logran un ROC-AUC mayor porque preguntan por eventos más raros, no porque el modelo aporte más. La conclusión "intensidad, no dirección" se mantiene, con un componente de dirección pequeño.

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
│   ├── 05_direccion_y_lineas_base.ipynb      # ¿predice la dirección? y comparación con reglas simples
│   ├── 06_sensibilidad_objetivo.ipynb        # ¿por qué 4 h y 1σ? rejilla de 9 objetivos alternativos
│   └── 07_estrategias_bot.ipynb              # estrategias del bot con costos frente a comprar y mantener
├── src/                       # funciones reutilizables (datos, variables, modelado, gráficos)
├── config/parametros.py       # rutas, periodo de datos y definición del objetivo
├── models/                    # modelo final (json + metadatos) para la web
├── reports/                   # figuras y justificación del tema
├── presentacion/              # diapositivas de la exposición
├── app/ · frontend/           # aplicación web (FastAPI + Vue) con bot simulado
├── Dockerfile · render.yaml   # despliegue
├── tests/                     # pruebas automáticas (pytest) con velas de ejemplo en tests/datos/
├── requirements.txt           # notebooks y pruebas (Python 3.13)
├── requirements-pycaret.txt   # entorno aparte de PyCaret (Python 3.11)
└── requirements-app.txt       # aplicación web (Python 3.12, Docker)
```

## Cómo ejecutar

Los resultados se reproducen con **Python 3.13** y las versiones exactas de `requirements.txt` (pandas 3.0.5, scikit-learn 1.9.1, xgboost 3.4.1). Con otras versiones, algunos valores de XGBoost pueden variar en la tercera cifra decimal.

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Ejecutar los notebooks **en orden**, cada uno desde su carpeta:

1. `cuadernillos/01_exploracion` → `02_limpieza` → `03_preparacion` (el 01 descarga los datos la primera vez).
2. `modelamiento/01_pycaret_comparacion` usa un entorno aparte con **Python 3.11**, porque PyCaret no funciona en versiones nuevas. Sus versiones exactas están en `requirements-pycaret.txt` (PyCaret 3.3.2, scikit-learn 1.4.2, pandas 2.1.4, numpy 1.26.4, LightGBM 4.7.0):
   ```powershell
   py -3.11 -m venv .venv-pycaret
   .venv-pycaret\Scripts\activate
   pip install -r requirements-pycaret.txt
   python -m ipykernel install --user --name pycaret311 --display-name "Python 3.11 (PyCaret)"
   ```
   Luego se elige el kernel **Python 3.11 (PyCaret)** para ese notebook.
3. `modelamiento/02_random_forest_hiperparametros` → `03_evaluacion` (este último exporta el modelo de la web).
4. Análisis complementarios, que no modifican el modelo: `modelamiento/04_desbalance`, `05_direccion_y_lineas_base`, `06_sensibilidad_objetivo` y `07_estrategias_bot`.

### Pruebas automáticas

Comprueban cinco garantías del proyecto, **sin internet** y sin ejecutar los notebooks, con un mes real de velas de ejemplo (`tests/datos/`):

| Archivo | Qué comprueba |
|---|---|
| `tests/test_causalidad.py` | Ninguna variable mira el futuro: al quitar las velas posteriores, las variables de cada hora no cambian |
| `tests/test_app.py` | La aplicación web lee las velas y calcula exactamente las mismas variables que el entrenamiento |
| `tests/test_particion.py` | La partición temporal no mezcla periodos y respeta el embargo de 4 horas |
| `tests/test_bot.py` | El bot no compra si el movimiento esperado no cubre el filtro de costos, y sí compra cuando lo cubre |
| `tests/test_ajustes.py` | Un `FILTRO_COSTOS_K` negativo o que no es un número se reemplaza por el valor por defecto, con un aviso en el log |

```powershell
pip install -r requirements.txt -r requirements-app.txt
python -m pytest
```

## Fuente de datos
[Binance Public Data](https://data.binance.vision) — velas (*klines*) spot mensuales, públicas y sin API key.

## Aplicación web

Web propia (sin plantillas ni constructores de páginas): **FastAPI** en el backend y **Vue 3** en el frontend.

| Sección | Qué muestra |
|---|---|
| Ahora | Alerta de movimiento fuerte: probabilidad calibrada del modelo para las próximas 4 h (anticipa la intensidad, no la dirección), precio y actividad en vivo |
| Bot simulado | Experimento que muestra que usar el modelo como señal de compra no es rentable: valor, ganancias y pérdidas, posición abierta, comparación con mantener BTC y todas las operaciones |
| ¿Retirar o dejar? | Análisis de si conviene retirar ganancias: suerte frente a ventaja real (intervalo de confianza), caída desde el máximo |
| Cómo se evaluó | Resultados de `modelamiento/03_evaluacion` y `05_direccion_y_lineas_base`: F1, significancia, diagnóstico de ajuste, importancia de variables, dirección del movimiento y simulación con costos |
| Proyecto | Metodología, limitaciones y configuración |

**Bot simulado (paper trading):** opera con dinero ficticio sobre precios reales de Binance. Con cada alerta del modelo,
si el movimiento esperado supera *k* veces el costo total de la operación (filtro de costos, *k* = 3, elegido en
`modelamiento/07_estrategias_bot`), compra con una fracción del efectivo y vende 4 horas después, pagando comisión y
deslizamiento. *k* se cambia con la variable de entorno `FILTRO_COSTOS_K` (`0` apaga el filtro; un valor negativo o que no
sea un número se ignora con un aviso en el log) y la web lo lee de `/api/estado` para explicar la regla. Es un **experimento**: muestra
que usar el modelo como señal de compra no es rentable, porque tras una alerta solo el ≈ 51 % de los movimientos fuertes es
al alza. Es **determinista**: al arrancar reconstruye todo su historial desde `BOT_INICIO`, así no pierde nada aunque el
servidor se reinicie.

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
