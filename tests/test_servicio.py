"""Pruebas de la API post-ETL sin red ni credenciales de Gemini."""

from pathlib import Path
import sys

from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from servicio.main import app

cliente = TestClient(app)


def test_salud_y_documentacion_openapi() -> None:
    assert cliente.get("/salud").json() == {"estado": "ok"}
    assert cliente.get("/docs").status_code == 200
    assert cliente.get("/redoc").status_code == 200

    operacion = cliente.get("/openapi.json").json()
    assert set(operacion["paths"]) == {"/salud", "/consultas"}
    assert operacion["paths"]["/consultas"]["post"]["summary"] == (
        "Generar un reporte"
    )
    assert operacion["paths"]["/consultas"]["post"]["tags"] == ["consultas"]


def test_consulta_de_calidad_devuelve_conteos_y_fuente() -> None:
    respuesta = cliente.post(
        "/consultas",
        json={"pregunta": "¿Qué problemas de calidad tiene el archivo?"},
    )

    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["respuesta"]["tipo_reporte"] == "calidad"
    assert datos["respuesta"]["metricas"] == {
        "filas_analizadas": 4,
        "filas_procesadas": 2,
        "filas_rechazadas": 2,
        "duplicados": 1,
        "valores_faltantes": 1,
        "valores_invalidos": 0,
    }
    assert datos["fuentes"] == ["data/ventas_prueba.csv"]


def test_consulta_de_ventas_filtra_periodo_y_calcula_metricas() -> None:
    respuesta = cliente.post(
        "/consultas",
        json={"pregunta": "Ventas de noviembre de 2026"},
    )

    assert respuesta.status_code == 200
    reporte = respuesta.json()["respuesta"]
    assert reporte["tipo_reporte"] == "ventas"
    assert reporte["periodo"] == "2026-11"
    assert reporte["metricas"] == {
        "ventas_totales": 300,
        "cantidad_pedidos": 2,
    }


def test_periodo_sin_ventas_no_publica_metricas_numericas() -> None:
    respuesta = cliente.post(
        "/consultas",
        json={"pregunta": "Ventas de noviembre de 2027"},
    )

    assert respuesta.status_code == 200
    reporte = respuesta.json()["respuesta"]
    assert reporte["periodo"] == "2027-11"
    assert reporte["metricas"] == {}
    assert "no hay datos" in reporte["resumen"].casefold()


def test_pregunta_ausente_o_en_blanco_se_rechaza() -> None:
    assert cliente.post("/consultas", json={}).status_code == 422
    assert cliente.post(
        "/consultas",
        json={"pregunta": "   "},
    ).status_code == 422
