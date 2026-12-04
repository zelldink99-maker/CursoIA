"""Configuracion del servicio leida en tiempo de ejecucion."""

import os


class ConfiguracionIncompleta(Exception):
    """Falta una variable de entorno obligatoria."""


def entorno() -> str:
    return os.environ.get("ENTORNO", "desarrollo")


def modelo_configurado() -> bool:
    return bool(os.environ.get("GEMINI_API_KEY"))


def modelo_pedido() -> str:
    return os.environ.get("MODELO", "simulado")


def respaldo_permitido() -> bool:
    return os.environ.get("PERMITIR_RESPALDO", "0") == "1"


def clave_modelo() -> str:
    """Lee la clave cuando una operacion la requiere."""
    clave = os.environ.get("GEMINI_API_KEY")
    if not clave:
        raise ConfiguracionIncompleta("Falta la variable de entorno GEMINI_API_KEY.")
    return clave
