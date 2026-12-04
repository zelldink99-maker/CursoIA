"""Manejadores HTTP con formato uniforme y errores internos sanitizados."""

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from servicio.contratos import ContratoIncumplido
from servicio.respaldo import ModeloNoDisponible

logger = logging.getLogger("servicio")

MENSAJES_HTTP = {
    404: ("no_encontrado", "No existe la ruta solicitada."),
    405: ("metodo_no_permitido", "El método no está permitido en esta ruta."),
}


def crear_error(
    estado: int,
    codigo: str,
    mensaje: str,
    **extra: Any,
) -> JSONResponse:
    """Construye la respuesta de error con el esquema compartido."""
    contenido = {"codigo": codigo, "mensaje": mensaje, **extra}
    return JSONResponse(status_code=estado, content=contenido)


async def entrada_invalida(
    _: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """Traduce errores de entrada sin devolver los valores recibidos."""
    campos = []
    for detalle in exc.errors():
        ubicacion = detalle.get("loc", ())
        partes = [
            parte
            for parte in ubicacion[1:]
            if isinstance(parte, str)
        ]
        campos.append(
            {
                "campo": ".".join(partes) or "cuerpo",
                "problema": detalle["msg"],
            }
        )
    return crear_error(
        422,
        "entrada_invalida",
        "La petición no cumple el formato esperado.",
        campos=campos,
    )


async def error_http(
    _: Request,
    exc: StarletteHTTPException,
) -> JSONResponse:
    """Normaliza errores HTTP previstos sin exponer detalles arbitrarios."""
    codigo_y_mensaje = MENSAJES_HTTP.get(exc.status_code)
    if codigo_y_mensaje:
        codigo, mensaje = codigo_y_mensaje
    else:
        codigo = f"http_{exc.status_code}"
        mensaje = "La solicitud no pudo completarse."
    return crear_error(exc.status_code, codigo, mensaje)


async def error_interno(request: Request, exc: Exception) -> JSONResponse:
    """Registra el detalle seguro de contratos y el tipo de otros fallos."""
    detalle = str(exc) if isinstance(exc, ContratoIncumplido) else type(exc).__name__
    logger.error(
        "error interno en %s %s: %s",
        request.method,
        request.url.path,
        detalle,
    )
    return crear_error(
        500,
        "error_interno",
        "Ocurrió un error inesperado.",
    )


async def modelo_no_disponible(_: Request, exc: ModeloNoDisponible) -> JSONResponse:
    return crear_error(503, "modelo_no_disponible", f"El modelo no está disponible: {exc}.")


def registrar(app: FastAPI) -> None:
    """Registra manejadores para errores de entrada, HTTP e inesperados."""
    app.add_exception_handler(RequestValidationError, entrada_invalida)
    app.add_exception_handler(StarletteHTTPException, error_http)
    app.add_exception_handler(ContratoIncumplido, error_interno)
    app.add_exception_handler(ModeloNoDisponible, modelo_no_disponible)
    app.add_exception_handler(Exception, error_interno)
