"""Modelos de entrada y salida de la API de reportes."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Consulta(BaseModel):
    """Pregunta enviada por quien consume el servicio."""

    model_config = ConfigDict(str_strip_whitespace=True)

    pregunta: str = Field(
        min_length=3,
        max_length=500,
        description=(
            "Pregunta sobre la calidad o las ventas del archivo, "
            "entre 3 y 500 caracteres."
        ),
        examples=["¿Cuánto se vendió en noviembre de 2026?"],
    )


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


class CampoInvalido(BaseModel):
    """Detalle de una regla incumplida en la petición."""

    campo: str = Field(
        description="Nombre del campo que no cumple las reglas.",
        examples=["pregunta"],
    )
    problema: str = Field(
        description="Regla que debe corregir quien consume la API.",
        examples=["String should have at least 3 characters"],
    )


class ErrorRespuesta(BaseModel):
    """Formato común de los errores HTTP devueltos por la API."""

    codigo: str = Field(
        description="Código estable que identifica el tipo de error.",
        examples=["entrada_invalida"],
    )
    mensaje: str = Field(
        description="Explicación segura y legible del error.",
        examples=["La petición no cumple el formato esperado."],
    )
    campos: list[CampoInvalido] | None = Field(
        default=None,
        description="Detalles de validación, si el error corresponde a entradas.",
    )
