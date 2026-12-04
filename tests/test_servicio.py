"""Pruebas de la API post-ETL sin red ni credenciales de Gemini."""

from pathlib import Path
import sys

import pytest
from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from servicio import logica
from servicio.main import app

cliente = TestClient(app)
cliente_sin_excepciones = TestClient(app, raise_server_exceptions=False)


def test_salud_y_documentacion_openapi(monkeypatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("ENTORNO", raising=False)
    monkeypatch.delenv("MODELO", raising=False)
    assert cliente.get("/salud").json() == {
        "estado": "ok", "entorno": "desarrollo", "modelo": "sin clave",
        "modelo_activo": "simulado",
    }
    monkeypatch.setenv("GEMINI_API_KEY", "clave-falsa-123")
    monkeypatch.setenv("ENTORNO", "produccion")
    assert cliente.get("/salud").json() == {
        "estado": "ok", "entorno": "produccion", "modelo": "configurado",
        "modelo_activo": "simulado",
    }
    assert cliente.get("/docs").status_code == 200
    assert cliente.get("/redoc").status_code == 200

    operacion = cliente.get("/openapi.json").json()
    assert set(operacion["paths"]) == {"/salud", "/consultas"}
    assert operacion["paths"]["/consultas"]["post"]["summary"] == (
        "Generar un reporte"
    )
    assert operacion["paths"]["/consultas"]["post"]["tags"] == ["consultas"]
    respuestas = operacion["paths"]["/consultas"]["post"]["responses"]
    assert {"200", "404", "405", "422", "500"}.issubset(respuestas)
    assert cliente.get("/redoc").status_code == 200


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


def test_espacios_exteriores_se_recortan_antes_de_validar() -> None:
    respuesta = cliente.post(
        "/consultas",
        json={"pregunta": "  Ventas de noviembre de 2026  "},
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["respuesta"]["periodo"] == "2026-11"


def test_pregunta_ausente_o_en_blanco_se_rechaza() -> None:
    assert cliente.post("/consultas", json={}).status_code == 422
    respuesta = cliente.post("/consultas", json={"pregunta": "   "})
    assert respuesta.status_code == 422


@pytest.mark.parametrize(
    ("cuerpo", "campo"),
    [
        ({"pregunta": ""}, "pregunta"),
        ({"pregunta": "  "}, "pregunta"),
        ({"pregunta": "x" * 501}, "pregunta"),
        ({"pregunta": 123}, "pregunta"),
        ({}, "pregunta"),
    ],
)
def test_422_tiene_formato_comun_y_no_refleja_entradas(
    cuerpo: dict[str, object],
    campo: str,
) -> None:
    respuesta = cliente.post("/consultas", json=cuerpo)

    assert respuesta.status_code == 422
    datos = respuesta.json()
    assert datos["codigo"] == "entrada_invalida"
    assert datos["campos"][0]["campo"] == campo
    assert "detail" not in datos
    assert "input" not in respuesta.text
    if isinstance(cuerpo.get("pregunta"), str):
        if cuerpo["pregunta"]:
            assert cuerpo["pregunta"] not in respuesta.text


def test_json_mal_formado_se_reporta_como_error_de_cuerpo() -> None:
    respuesta = cliente.post(
        "/consultas",
        content='{"pregunta":',
        headers={"Content-Type": "application/json"},
    )

    assert respuesta.status_code == 422
    assert respuesta.json()["campos"][0]["campo"] == "cuerpo"
    assert "JSON decode error" in respuesta.json()["campos"][0]["problema"]
    assert "input" not in respuesta.text


def test_ruta_inexistente_y_metodo_incorrecto_usan_el_formato_comun() -> None:
    no_encontrada = cliente.get("/ruta-inexistente")
    metodo_incorrecto = cliente.get("/consultas")

    assert no_encontrada.status_code == 404
    assert no_encontrada.json()["codigo"] == "no_encontrado"
    assert metodo_incorrecto.status_code == 405
    assert metodo_incorrecto.json()["codigo"] == "metodo_no_permitido"


def test_500_es_generico_y_no_filtra_el_mensaje_interno(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def fallar(_pregunta: str) -> None:
        del _pregunta
        raise RuntimeError("dato privado de prueba")

    monkeypatch.setattr(logica, "generar_reporte", fallar)
    respuesta = cliente_sin_excepciones.post(
        "/consultas",
        json={"pregunta": "Ventas de noviembre de 2026"},
    )

    assert respuesta.status_code == 500
    assert respuesta.json() == {
        "codigo": "error_interno",
        "mensaje": "Ocurrió un error inesperado.",
    }
    assert "dato privado de prueba" not in respuesta.text
    registros_servicio = [
        registro
        for registro in caplog.records
        if registro.name == "servicio"
    ]
    assert any(
        "RuntimeError" in registro.getMessage()
        for registro in registros_servicio
    )
    assert all(
        "dato privado de prueba" not in registro.getMessage()
        for registro in registros_servicio
    )
