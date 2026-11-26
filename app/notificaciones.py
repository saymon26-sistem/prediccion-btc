"""Avisos por Telegram (opcionales: si no hay token configurado, no se envía nada)."""
import logging

import httpx

from app.ajustes import TELEGRAM_CHAT_ID, TELEGRAM_TOKEN

registro = logging.getLogger(__name__)


class Telegram:
    def __init__(self) -> None:
        self.activo = bool(TELEGRAM_TOKEN and TELEGRAM_CHAT_ID)
        self.cliente = httpx.AsyncClient(base_url=f"https://api.telegram.org/bot{TELEGRAM_TOKEN}", timeout=10)

    async def enviar(self, texto: str) -> None:
        if not self.activo:
            return
        try:
            respuesta = await self.cliente.post("/sendMessage", json={"chat_id": TELEGRAM_CHAT_ID, "text": texto})
            respuesta.raise_for_status()
        except httpx.HTTPError as error:   # un fallo de Telegram nunca debe detener el bot
            registro.warning("No se pudo enviar el aviso de Telegram: %s", error)


if __name__ == "__main__":
    # Prueba rápida de la configuración:  python -m app.notificaciones
    import asyncio

    telegram = Telegram()
    if not telegram.activo:
        raise SystemExit("Faltan TELEGRAM_TOKEN y TELEGRAM_CHAT_ID (en el archivo .env o en las variables de entorno).")
    asyncio.run(telegram.enviar("✅ Prueba del bot de Predicción BTC: los avisos están funcionando."))
    print("Mensaje de prueba enviado. Revisa Telegram.")
