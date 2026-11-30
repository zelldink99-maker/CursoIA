"""Modelos de entrada y salida de la API de reportes."""

from typing import Literal

from pydantic import BaseModel, Field, field_validator


class Consulta(BaseModel):
    """Pregunta enviada por quien consume el servicio."""

    pregunta: str = Field(
        min_length=1,
        description="Pregunta sobre la calidad o las ventas del archivo.",
        examples=["¿Cuánto se vendió en noviembre de 2026?"],
    )

    @field_validator("pregunta")
    @classmethod
    def validar_pregunta_no_vacia(cls, pregunta: str) -> str:
        pregunta = pregunta.strip()
        if not pregunta:
            raise ValueError("La pregunta no puede estar vacia.")
        return pregunta


class Reporte(BaseModel):
    """Resultado calculado para un periodo."""

    tipo_reporte: Literal["calidad", "ventas"] = Field(
        description="Tipo de reporte generado.",
        examples=["ventas"],
    )
    resumen: str = Field(
        description="Resumen legible de los resultados calculados.",
        examples=["Ventas totales en 2026-11: 300; pedidos: 2."],
    )
    periodo: str | None = Field(
        description="Periodo analizado en formato AAAA-MM, si se conoce.",
        examples=["2026-11"],
    )
    metricas: dict[str, int | float | str] = Field(
        description="Indicadores calculados desde los datos procesados.",
        examples=[{"ventas_totales": 300, "cantidad_pedidos": 2}],
    )


class Respuesta(BaseModel):
    """Respuesta estable con el reporte y sus fuentes."""

    respuesta: Reporte = Field(
        description="Reporte de calidad o ventas generado."
    )
    fuentes: list[str] = Field(
        description="Archivos de datos utilizados para calcular el reporte.",
        examples=[["data/ventas_prueba.csv"]],
    )
