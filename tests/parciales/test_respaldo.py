"""Contrato y selección del modelo de la cadena de soporte."""

import pytest
from fastapi.testclient import TestClient

from servicio.cadena import ModeloSimulado, SIN_INFORMACION, construir_prompt
from servicio.main import app
from servicio.respaldo import ModeloReal, ModeloRespaldo, elegir_modelo


@pytest.fixture(params=[ModeloSimulado, ModeloRespaldo, ModeloReal])
def modelo(request):
    clase = request.param
    if clase is ModeloReal:
        motivo = clase.motivo_no_disponible()
        if motivo:
            pytest.skip(f"Modelo real no disponible: {motivo}")
    return clase()


def test_contrato_devuelve_texto(modelo):
    prompt = construir_prompt("¿Cuál es el plazo?", [
        {"texto": "El plazo es de 30 días.", "fuente": "manual"},
    ])
    assert isinstance(modelo.generar(prompt), str)


def test_contrato_responde_sin_informacion(modelo):
    assert modelo.generar(construir_prompt("¿Cuál es el plazo?", [])) == SIN_INFORMACION


def test_contrato_identifica_el_modelo(modelo):
    assert modelo.nombre in {"simulado", "respaldo", "real"}


@pytest.mark.parametrize(
    "pedido,permiso,clave,activo,motivo",
    [
        (None, "0", False, "simulado", None),
        (None, "1", False, "simulado", None),
        ("real", "0", False, "ninguno", "falta GEMINI_API_KEY"),
        ("real", "true", False, "ninguno", "falta GEMINI_API_KEY"),
        ("real", "1", False, "respaldo", None),
        ("real", "0", True, "ninguno", "aún no está integrado"),
        ("real", "1", True, "respaldo", None),
    ],
)
def test_salud_y_consultas(monkeypatch, pedido, permiso, clave, activo, motivo):
    monkeypatch.delenv("MODELO", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("PERMITIR_RESPALDO", permiso)
    if pedido:
        monkeypatch.setenv("MODELO", pedido)
    if clave:
        monkeypatch.setenv("GEMINI_API_KEY", "clave-de-prueba")

    cliente = TestClient(app)
    salud = cliente.get("/salud")
    consulta = cliente.post("/soporte/consultas", json={"pregunta": "plazo de devolucion"})
    assert salud.json()["modelo_activo"] == activo
    assert cliente.post("/soporte/consultas", json={"pregunta": ""}).status_code == 422
    if motivo:
        assert salud.status_code == consulta.status_code == 503
        assert motivo in salud.json()["motivo"]
        assert consulta.json()["codigo"] == "modelo_no_disponible"
        assert "clave-de-prueba" not in consulta.text + salud.text
    else:
        assert salud.status_code == consulta.status_code == 200
        assert isinstance(consulta.json()["respuesta"], str)


def test_modelo_real_disponible_tiene_prioridad(monkeypatch):
    monkeypatch.setenv("MODELO", "real")
    monkeypatch.setenv("PERMITIR_RESPALDO", "1")
    monkeypatch.setattr(ModeloReal, "motivo_no_disponible", staticmethod(lambda: None))
    assert isinstance(elegir_modelo(), ModeloReal)
