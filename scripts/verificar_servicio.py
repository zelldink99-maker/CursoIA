"""Verifica la documentacion y los criterios funcionales del servicio."""

import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

if not __package__:
    project_root = Path(__file__).resolve().parents[1]
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))

from servicio.main import app

cliente = TestClient(app)
PREGUNTA_VENTAS = "¿Cuanto se vendio en noviembre de 2026?"
PREGUNTA_CALIDAD = "¿Que problemas de calidad tiene el archivo?"


def esquema() -> dict[str, Any]:
    return cliente.get("/openapi.json").json()


def docs_navegables() -> tuple[bool, str]:
    estados = {
        ruta: cliente.get(ruta).status_code
        for ruta in ("/docs", "/redoc", "/openapi.json")
    }
    rutas = sorted(esquema()["paths"])
    ok = all(estado == 200 for estado in estados.values()) and {
        "/salud",
        "/consultas",
    }.issubset(rutas)
    return ok, f"documentacion: {estados}; rutas: {rutas}"


def campos_documentados() -> tuple[bool, str]:
    esquemas = esquema()["components"]["schemas"]
    nombres = (
        "Consulta",
        "Reporte",
        "Respuesta",
        "CampoInvalido",
        "ErrorRespuesta",
    )
    sin_descripcion = [
        f"{nombre}.{campo}"
        for nombre in nombres
        for campo, datos in esquemas[nombre]["properties"].items()
        if "description" not in datos
    ]
    return (
        not sin_descripcion,
        f"campos sin descripcion: {sin_descripcion}"
        if sin_descripcion
        else "todos los campos tienen descripcion",
    )


def ca_01() -> tuple[bool, str]:
    respuesta = cliente.post(
        "/consultas",
        json={"pregunta": PREGUNTA_VENTAS},
    )
    claves = sorted(respuesta.json()) if respuesta.status_code == 200 else []
    ok = (
        respuesta.status_code == 200
        and respuesta.headers.get("content-type", "").startswith(
            "application/json"
        )
        and claves == ["fuentes", "respuesta"]
    )
    return ok, f"estado {respuesta.status_code}, claves {claves}"


def ca_02() -> tuple[bool, str]:
    respuesta = cliente.post(
        "/consultas",
        json={"pregunta": PREGUNTA_CALIDAD},
    )
    if respuesta.status_code != 200:
        return False, f"estado {respuesta.status_code}"
    reporte = respuesta.json()["respuesta"]
    metricas = reporte["metricas"]
    esperado = {
        "filas_procesadas": 2,
        "filas_rechazadas": 2,
        "duplicados": 1,
        "valores_faltantes": 1,
    }
    ok = reporte["tipo_reporte"] == "calidad" and all(
        metricas.get(nombre) == valor for nombre, valor in esperado.items()
    )
    return ok, f"metricas: {metricas}"


def ca_03() -> tuple[bool, str]:
    respuesta = cliente.post(
        "/consultas",
        json={"pregunta": PREGUNTA_VENTAS},
    )
    if respuesta.status_code != 200:
        return False, f"estado {respuesta.status_code}"
    reporte = respuesta.json()["respuesta"]
    metricas = reporte["metricas"]
    ok = (
        reporte["tipo_reporte"] == "ventas"
        and metricas.get("ventas_totales") == 300
        and metricas.get("cantidad_pedidos") == 2
    )
    return ok, f"metricas: {metricas}"


def ca_04() -> tuple[bool, str]:
    calidad = cliente.post(
        "/consultas",
        json={"pregunta": PREGUNTA_CALIDAD},
    )
    ventas = cliente.post(
        "/consultas",
        json={"pregunta": PREGUNTA_VENTAS},
    )
    if calidad.status_code != 200 or ventas.status_code != 200:
        return False, f"estados {calidad.status_code}, {ventas.status_code}"
    tipos = (
        calidad.json()["respuesta"]["tipo_reporte"],
        ventas.json()["respuesta"]["tipo_reporte"],
    )
    return tipos == ("calidad", "ventas"), f"tipos: {tipos}"


def ca_05() -> tuple[bool, str]:
    respuesta = cliente.post(
        "/consultas",
        json={"pregunta": PREGUNTA_VENTAS},
    )
    if respuesta.status_code != 200:
        return False, f"estado {respuesta.status_code}"
    reporte = respuesta.json()["respuesta"]
    return (
        reporte["periodo"] == "2026-11"
        and reporte["metricas"].get("ventas_totales") == 300
        and reporte["metricas"].get("cantidad_pedidos") == 2,
        f"periodo: {reporte['periodo']}, metricas: {reporte['metricas']}",
    )


def ca_06() -> tuple[bool, str]:
    respuesta = cliente.post(
        "/consultas",
        json={"pregunta": "Ventas de noviembre de 2027"},
    )
    if respuesta.status_code != 200:
        return False, f"estado {respuesta.status_code}"
    reporte = respuesta.json()["respuesta"]
    metricas = reporte["metricas"]
    sin_totales = (
        "ventas_totales" not in metricas
        and "cantidad_pedidos" not in metricas
    )
    ok = (
        reporte["periodo"] == "2027-11"
        and sin_totales
        and "no hay datos" in reporte["resumen"].casefold()
    )
    return ok, f"periodo: {reporte['periodo']}, metricas: {metricas}"


def errores_de_entrada() -> tuple[bool, str]:
    respuesta = cliente.post("/consultas", json={"pregunta": ""})
    datos = respuesta.json()
    campos = datos.get("campos", [])
    ok = (
        respuesta.status_code == 422
        and datos.get("codigo") == "entrada_invalida"
        and campos
        and campos[0].get("campo") == "pregunta"
        and "input" not in respuesta.text
    )
    return ok, f"estado {respuesta.status_code}, cuerpo: {datos}"


def errores_http() -> tuple[bool, str]:
    no_encontrada = cliente.get("/ruta-inexistente")
    metodo_incorrecto = cliente.get("/consultas")
    ok = (
        no_encontrada.status_code == 404
        and no_encontrada.json().get("codigo") == "no_encontrado"
        and metodo_incorrecto.status_code == 405
        and metodo_incorrecto.json().get("codigo")
        == "metodo_no_permitido"
    )
    return (
        ok,
        f"404: {no_encontrada.json()}; 405: {metodo_incorrecto.json()}",
    )


COMPROBACIONES = [
    ("DOC-1", "documentacion navegable", docs_navegables),
    ("DOC-2", "campos documentados", campos_documentados),
    ("CA-01", "respuesta JSON estable", ca_01),
    ("CA-02", "reporte de calidad", ca_02),
    ("CA-03", "metricas de ventas", ca_03),
    ("CA-04", "clasificacion del reporte", ca_04),
    ("CA-05", "periodo y metricas", ca_05),
    ("CA-06", "periodo sin datos", ca_06),
    ("ERR-01", "entrada invalida protegida", errores_de_entrada),
    ("ERR-02", "errores HTTP normalizados", errores_http),
]


def ejecutar(
    comprobaciones: list[tuple[str, str, Callable[[], tuple[bool, str]]]],
) -> bool:
    cumplidas = 0
    for id_, descripcion, prueba in comprobaciones:
        try:
            ok, evidencia = prueba()
        except Exception as error:
            ok = False
            evidencia = f"error: {type(error).__name__}({error})"
        print(f"{'PASA' if ok else 'FALLA'} {id_} {descripcion} -> {evidencia}")
        cumplidas += int(ok)
    print(f"\n{cumplidas} de {len(comprobaciones)} comprobaciones cumplidas")
    return cumplidas == len(comprobaciones)


if __name__ == "__main__":
    raise SystemExit(0 if ejecutar(COMPROBACIONES) else 1)
