"""Formato de números en español (punto de miles, coma decimal) para los mensajes del bot."""


def numero(valor: float, decimales: int = 2) -> str:
    return f"{valor:,.{decimales}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def porcentaje(fraccion: float, decimales: int = 1, signo: bool = False) -> str:
    texto = numero(abs(fraccion) * 100, decimales)
    prefijo = "−" if fraccion < 0 else ("+" if signo else "")
    return f"{prefijo}{texto} %"
