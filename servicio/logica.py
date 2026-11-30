"""Calculos deterministas de calidad y ventas para el CSV de prueba."""

from __future__ import annotations

import csv
import re
import unicodedata
from collections.abc import Iterable
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Literal, TypedDict

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RUTA_DATOS = PROJECT_ROOT / "data" / "ventas_prueba.csv"
FUENTE_DATOS = "data/ventas_prueba.csv"
COLUMNAS_REQUERIDAS = ("pedido_id", "fecha", "importe")

MESES = {
    "enero": 1,
    "febrero": 2,
    "marzo": 3,
    "abril": 4,
    "mayo": 5,
    "junio": 6,
    "julio": 7,
    "agosto": 8,
    "septiembre": 9,
    "octubre": 10,
    "noviembre": 11,
    "diciembre": 12,
}
PATRON_MES = re.compile(
    r"\b(" + "|".join(MESES) + r")\s+(?:de\s+)?(20\d{2})\b"
)
PATRON_PERIODO = re.compile(r"(?<!\d)(20\d{2})-(0[1-9]|1[0-2])(?!\d)")


class ReporteGenerado(TypedDict):
    tipo_reporte: Literal["calidad", "ventas"]
    resumen: str
    periodo: str | None
    metricas: dict[str, int | float | str]


class Venta(TypedDict):
    pedido_id: str
    fecha: date
    importe: Decimal


def _normalizar(texto: str) -> str:
    normalizado = unicodedata.normalize("NFKD", texto.casefold())
    return "".join(
        caracter
        for caracter in normalizado
        if not unicodedata.combining(caracter)
    )


def _extraer_periodo(pregunta: str) -> str | None:
    texto = _normalizar(pregunta)
    periodo_iso = PATRON_PERIODO.search(texto)
    if periodo_iso:
        return f"{periodo_iso.group(1)}-{periodo_iso.group(2)}"

    periodo_texto = PATRON_MES.search(texto)
    if periodo_texto:
        mes = MESES[periodo_texto.group(1)]
        return f"{periodo_texto.group(2)}-{mes:02d}"
    return None


def _es_reporte_calidad(pregunta: str) -> bool:
    texto = _normalizar(pregunta)
    return any(
        palabra in texto
        for palabra in (
            "calidad",
            "problema",
            "rechazad",
            "faltante",
            "duplicad",
            "incompleto",
        )
    )


def _periodo_unico(fechas: Iterable[date]) -> str | None:
    periodos = {fecha.strftime("%Y-%m") for fecha in fechas}
    return next(iter(periodos)) if len(periodos) == 1 else None


def _leer_ventas() -> tuple[list[Venta], dict[str, int], list[date]]:
    ventas: list[Venta] = []
    fechas_validas: list[date] = []
    duplicados = 0
    faltantes = 0
    invalidos = 0
    filas_rechazadas = 0
    claves_vistas: set[tuple[str, date, Decimal]] = set()

    with RUTA_DATOS.open(encoding="utf-8-sig", newline="") as archivo:
        lector = csv.DictReader(archivo)
        if lector.fieldnames is None or not set(COLUMNAS_REQUERIDAS).issubset(
            lector.fieldnames
        ):
            raise ValueError(
                "El CSV debe incluir las columnas pedido_id, fecha e importe."
            )

        for fila in lector:
            valores = {
                columna: (fila.get(columna) or "").strip()
                for columna in COLUMNAS_REQUERIDAS
            }
            if not all(valores.values()):
                faltantes += sum(not valor for valor in valores.values())
                filas_rechazadas += 1
                continue

            try:
                fecha = date.fromisoformat(valores["fecha"])
                importe = Decimal(valores["importe"])
                if not importe.is_finite():
                    raise InvalidOperation
            except (InvalidOperation, ValueError):
                invalidos += 1
                filas_rechazadas += 1
                continue

            fechas_validas.append(fecha)
            clave = (valores["pedido_id"], fecha, importe)
            if clave in claves_vistas:
                duplicados += 1
                filas_rechazadas += 1
                continue

            claves_vistas.add(clave)
            ventas.append(
                {
                    "pedido_id": valores["pedido_id"],
                    "fecha": fecha,
                    "importe": importe,
                }
            )

    metricas = {
        "filas_analizadas": len(ventas) + filas_rechazadas,
        "filas_procesadas": len(ventas),
        "filas_rechazadas": filas_rechazadas,
        "duplicados": duplicados,
        "valores_faltantes": faltantes,
        "valores_invalidos": invalidos,
    }
    return ventas, metricas, fechas_validas


def _numero_json(valor: Decimal) -> int | float:
    if valor == valor.to_integral_value():
        return int(valor)
    return float(valor)


def generar_reporte(pregunta: str) -> tuple[ReporteGenerado, list[str]]:
    """Clasifica la pregunta y calcula el reporte a partir del CSV local."""
    if not isinstance(pregunta, str) or not pregunta.strip():
        raise ValueError("La pregunta debe ser un texto no vacio.")

    ventas, metricas_calidad, fechas_validas = _leer_ventas()
    if _es_reporte_calidad(pregunta):
        periodo = _periodo_unico(fechas_validas)
        reporte: ReporteGenerado = {
            "tipo_reporte": "calidad",
            "resumen": (
                f"Se procesaron {metricas_calidad['filas_procesadas']} filas "
                f"y se rechazaron {metricas_calidad['filas_rechazadas']}."
            ),
            "periodo": periodo,
            "metricas": metricas_calidad,
        }
        return reporte, [FUENTE_DATOS]

    periodo_solicitado = _extraer_periodo(pregunta)
    ventas_filtradas = [
        venta
        for venta in ventas
        if periodo_solicitado is None
        or venta["fecha"].strftime("%Y-%m") == periodo_solicitado
    ]
    periodo = periodo_solicitado or _periodo_unico(
        venta["fecha"] for venta in ventas_filtradas
    )
    if not ventas_filtradas:
        resumen = (
            f"No hay datos de ventas para {periodo}."
            if periodo
            else "No hay datos de ventas para la consulta."
        )
        metricas_ventas: dict[str, int | float | str] = {}
    else:
        total = sum(
            (venta["importe"] for venta in ventas_filtradas),
            start=Decimal("0"),
        )
        cantidad_pedidos = len(
            {venta["pedido_id"] for venta in ventas_filtradas}
        )
        metricas_ventas = {
            "ventas_totales": _numero_json(total),
            "cantidad_pedidos": cantidad_pedidos,
        }
        etiqueta_periodo = f" en {periodo}" if periodo else ""
        resumen = (
            f"Ventas totales{etiqueta_periodo}: {_numero_json(total)}; "
            f"pedidos: {cantidad_pedidos}."
        )

    reporte = {
        "tipo_reporte": "ventas",
        "resumen": resumen,
        "periodo": periodo,
        "metricas": metricas_ventas,
    }
    return reporte, [FUENTE_DATOS]
