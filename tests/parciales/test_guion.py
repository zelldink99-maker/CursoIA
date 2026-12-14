import pytest

from scripts.entrega import medir_guion as m


@pytest.fixture
def guion():
    return m.GUION.read_text(encoding="utf-8")


@pytest.mark.parametrize(("regla", "original", "cambio"), [
    (1, "Problema (1 min)", "Problema (2 min)"),
    (2, "Un equipo comercial", "palabra " * 140 + "Un equipo comercial"),
    (3, "D-08", "D-99"),
    (4, "R-01", "R-02"),
    (5, "359 pruebas aprobadas", "400 pruebas aprobadas"),
    (6, "Python, FastAPI", "Python, Laravel, FastAPI"),
    (7, "| 7 | Cierre | Evidencias, decisiones y siguiente validación |", ""),
    (8, "Quedo disponible", "[COMPLETAR] Quedo disponible"),
])
def test_medidor_identifica_desviaciones(guion, regla, original, cambio):
    assert original in guion
    alterado = guion.replace(original, cambio)
    assert not m.revisar(alterado, (359, 3))[regla - 1][0]
