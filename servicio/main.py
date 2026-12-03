"""Aplicacion FastAPI del asistente de revision post-ETL."""

import sys
from pathlib import Path

from fastapi import FastAPI

if __package__:
    from . import cadena, config, logica
    from .errores import registrar
    from .esquemas import (
        Consulta,
        ErrorRespuesta,
        Reporte,
        Respuesta,
    )
else:
    project_root = Path(__file__).resolve().parents[1]
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
    from servicio import cadena, config, logica
    from servicio.errores import registrar
    from servicio.esquemas import (
        Consulta,
        ErrorRespuesta,
        Reporte,
        Respuesta,
    )

ERRORES_HTTP = {
    404: {
        "model": ErrorRespuesta,
        "description": "La ruta solicitada no existe.",
    },
    405: {
        "model": ErrorRespuesta,
        "description": "El método HTTP no está permitido.",
    },
    500: {
        "model": ErrorRespuesta,
        "description": "Error interno no previsto.",
    },
}
ERROR_ENTRADA = {
    422: {
        "model": ErrorRespuesta,
        "description": "La entrada no cumple las reglas de validación.",
    }
}

app = FastAPI(
    title="Asistente de revision de datos post-ETL",
    version="0.1.0",
    description=(
        "Genera reportes deterministas de calidad y ventas desde "
        "data/ventas_prueba.csv."
    ),
)
registrar(app)


@app.get(
    "/salud",
    tags=["sistema"],
    summary="Comprobar el servicio",
    responses=ERRORES_HTTP,
)
def salud() -> dict[str, str]:
    """Indica si la API esta disponible."""
    return {
        "estado": "ok",
        "entorno": config.entorno(),
        "modelo": "configurado" if config.modelo_configurado() else "sin clave",
    }


@app.post(
    "/consultas",
    response_model=Respuesta,
    tags=["consultas"],
    summary="Generar un reporte",
    responses={**ERRORES_HTTP, **ERROR_ENTRADA},
)
def consultar(consulta: Consulta) -> Respuesta:
    """Clasifica la pregunta y devuelve el reporte calculado con su fuente."""
    datos, fuentes = logica.generar_reporte(consulta.pregunta)
    return Respuesta(respuesta=Reporte(**datos), fuentes=fuentes)


@app.post(
    "/soporte/consultas",
    include_in_schema=False,
)
def consultar_soporte(consulta: Consulta) -> dict[str, str | list[str]]:
    """Ejecuta la cadena simulada del Bloque 39."""
    texto, fuentes = cadena.ejecutar(consulta.pregunta)
    return {"respuesta": texto, "fuentes": fuentes}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
