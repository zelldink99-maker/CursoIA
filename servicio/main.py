"""Aplicacion FastAPI del asistente de revision post-ETL."""

import sys
from pathlib import Path

from fastapi import FastAPI

if __package__:
    from . import logica
    from .esquemas import Consulta, Reporte, Respuesta
else:
    project_root = Path(__file__).resolve().parents[1]
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
    from servicio import logica
    from servicio.esquemas import Consulta, Reporte, Respuesta

app = FastAPI(
    title="Asistente de revision de datos post-ETL",
    version="0.1.0",
    description=(
        "Genera reportes deterministas de calidad y ventas desde "
        "data/ventas_prueba.csv."
    ),
)


@app.get(
    "/salud",
    tags=["sistema"],
    summary="Comprobar el servicio",
)
def salud() -> dict[str, str]:
    """Indica si la API esta disponible."""
    return {"estado": "ok"}


@app.post(
    "/consultas",
    response_model=Respuesta,
    tags=["consultas"],
    summary="Generar un reporte",
)
def consultar(consulta: Consulta) -> Respuesta:
    """Clasifica la pregunta y devuelve el reporte calculado con su fuente."""
    datos, fuentes = logica.generar_reporte(consulta.pregunta)
    return Respuesta(respuesta=Reporte(**datos), fuentes=fuentes)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
