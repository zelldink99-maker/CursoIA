"""Ejecuta la tabla HTTP de la actividad core dentro de FastAPI."""

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.casos import CASOS, ejecutar_caso
from servicio.main import app

cliente = TestClient(app, raise_server_exceptions=False)


@pytest.mark.parametrize("caso", CASOS, ids=[caso["id"] for caso in CASOS])
def test_caso(caso):
    ok, estado, cuerpo = ejecutar_caso(cliente, caso)
    assert ok, (
        f"{caso['id']}: esperado {caso['estado']} con {caso['contiene']!r}, "
        f"obtenido {estado}: {cuerpo[:250]}"
    )
