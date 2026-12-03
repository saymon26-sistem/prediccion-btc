"""API web del proyecto: datos en vivo, predicción, bot simulado, asesor y resultados del modelo.

Ejecutar desde la raíz del proyecto:  uvicorn app.main:app --reload
"""
import asyncio
import json
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles

from app import asesor
from app.ajustes import BOT_INICIO, FILTRO_COSTOS_K, FUENTE_DATOS, FRACCION_OPERACION, SALDO_INICIAL, ZONA_HORARIA
from app.mercado import crear_fuente
from app.motor import Motor, a_json
from app.notificaciones import Telegram
from app.predictor import Predictor
from config.parametros import COMISION, DESLIZAMIENTO, RUTA_FIGURAS

CARPETA_WEB = Path(__file__).parent / "static"   # frontend compilado (lo genera el Dockerfile)
motor = Motor(crear_fuente(FUENTE_DATOS), Predictor(), Telegram())


@asynccontextmanager
async def ciclo_de_vida(_: FastAPI):
    tarea = asyncio.create_task(motor.arrancar())   # el servidor responde mientras el bot carga
    yield
    tarea.cancel()


def requiere_datos() -> None:
    if not motor.listo:
        raise HTTPException(503, f"El servidor está {motor.estado}. Intenta de nuevo en unos segundos.")


app = FastAPI(title="Predicción BTC — Hurtado Systems", lifespan=ciclo_de_vida)
con_datos = [Depends(requiere_datos)]


@app.get("/api/salud")
def salud() -> dict:
    """Siempre responde: lo usa Render para saber que el servidor está vivo."""
    return {"listo": motor.listo, "estado": motor.estado}


@app.get("/api/estado", dependencies=con_datos)
def estado() -> dict:
    return a_json({
        "estado": motor.estado,
        "actualizado": motor.actualizado,
        "precio": motor.precio,
        "prediccion": motor.prediccion_actual(),
        "bot": motor.bot.resumen(motor.precio),
        "telegram_activo": motor.telegram.activo,
        "configuracion": {"bot_inicio": BOT_INICIO, "saldo_inicial": SALDO_INICIAL,
                          "fraccion_operacion": FRACCION_OPERACION, "comision": COMISION,
                          "deslizamiento": DESLIZAMIENTO, "zona_horaria": ZONA_HORARIA,
                          "fuente_datos": FUENTE_DATOS, "filtro_costos_k": FILTRO_COSTOS_K},
    })


@app.get("/api/velas", dependencies=con_datos)
def velas(horas: int = 168) -> list[dict]:
    recientes = motor.predicciones.tail(horas)
    return a_json([
        {"momento": apertura, "apertura": fila["open"], "maximo": fila["high"], "minimo": fila["low"],
         "cierre": fila["close"], "probabilidad": fila["probabilidad"], "senal": fila["senal"]}
        for apertura, fila in recientes.iterrows()
    ])


@app.get("/api/bot", dependencies=con_datos)
def bot() -> dict:
    patrimonio = motor.bot.serie_patrimonio()
    precio_inicial = motor.precio_inicial()
    return a_json({
        "resumen": motor.bot.resumen(motor.precio),
        "operaciones": motor.bot.tabla_operaciones().iloc[::-1].to_dict(orient="records"),
        "patrimonio": [
            {"momento": fila["momento"], "bot": fila["valor"],
             "mantener_btc": SALDO_INICIAL * fila["precio"] / precio_inicial}
            for _, fila in patrimonio.iterrows()
        ],
    })


@app.get("/api/eventos", dependencies=con_datos)
def eventos(limite: int = 200, incluir_analisis: bool = True) -> list[dict]:
    lista = [e for e in motor.eventos if incluir_analisis or e["tipo"] != "analisis"]
    return a_json(lista[-limite:][::-1])


@app.get("/api/asesor", dependencies=con_datos)
def asesor_retiro() -> dict:
    return a_json(asesor.analizar(motor.bot, motor.precio, motor.precio_inicial()))


@app.get("/api/modelo", dependencies=con_datos)
def modelo() -> dict:
    metadatos = {k: v for k, v in motor.predictor.metadatos.items() if k != "calibrador"}
    figuras = sorted(p.name for p in RUTA_FIGURAS.glob("*.png"))
    return a_json(metadatos | {"figuras": figuras})


@app.websocket("/ws")
async def tiempo_real(conexion: WebSocket) -> None:
    """Envía los últimos eventos al conectarse y luego cada evento nuevo en cuanto ocurre."""
    await conexion.accept()
    cola: asyncio.Queue = asyncio.Queue()
    motor.suscriptores.add(cola)
    try:
        await conexion.send_text(json.dumps({"tipo": "historial", "eventos": a_json(list(motor.eventos)[-50:])}))
        while True:
            await conexion.send_text(json.dumps(await cola.get()))
    except WebSocketDisconnect:
        pass
    finally:
        motor.suscriptores.discard(cola)


app.mount("/figuras", StaticFiles(directory=RUTA_FIGURAS), name="figuras")
if CARPETA_WEB.exists():
    app.mount("/", StaticFiles(directory=CARPETA_WEB, html=True), name="web")
