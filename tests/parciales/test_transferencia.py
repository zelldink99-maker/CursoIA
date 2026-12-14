from scripts.documentacion import registrar_transferencia as reg
from scripts.documentacion import transferencia as t
from scripts.documentacion import verificar_transferencia as v


PASADA = {"numero": 1, "minutos": 30, "preguntas_al_autor": 0, "llego_a_respuesta": True}
OBSERVACION = {"id": "T-01", "pasada": 1, "momento": "al consultar",
               "que_paso": "Ejemplo de prueba", "pregunto": True,
               "causa": "producto", "arreglo": "Declarar alcance", "estado": "declarada"}


def test_la_meta_exige_tiempo_y_cero_preguntas():
    assert reg.cumple(PASADA)
    assert not reg.cumple({**PASADA, "minutos": 31})
    assert not reg.cumple({**PASADA, "preguntas_al_autor": 1})
    assert not reg.cumple({**PASADA, "llego_a_respuesta": False})


def test_las_preguntas_de_cada_pasada_coinciden(monkeypatch):
    monkeypatch.setattr(t, "PASADAS", [{**PASADA, "preguntas_al_autor": 1}])
    monkeypatch.setattr(t, "OBSERVACIONES", [OBSERVACION])
    assert v.preguntas_coherentes()[0]


def test_una_pregunta_de_mas_se_detecta(monkeypatch):
    monkeypatch.setattr(t, "PASADAS", [{**PASADA, "preguntas_al_autor": 2}])
    monkeypatch.setattr(t, "OBSERVACIONES", [OBSERVACION])
    ok, evidencia = v.preguntas_coherentes()
    assert not ok
    assert "pasada 1: dice 2" in evidencia


def test_un_producto_sin_limitacion_no_pasa(monkeypatch):
    monkeypatch.setattr(t, "OBSERVACIONES", [{**OBSERVACION, "ref": "LIM-01"}])
    assert v.productos_declarados()[0]
    monkeypatch.setattr(t, "OBSERVACIONES", [{**OBSERVACION, "ref": "LIM-99"}])
    ok, evidencia = v.productos_declarados()
    assert not ok
    assert "T-01" in evidencia


def test_la_huella_cambia_si_cambia_una_observacion(monkeypatch):
    monkeypatch.setattr(t, "OBSERVACIONES", [OBSERVACION])
    antes = reg.huella()
    monkeypatch.setattr(t, "OBSERVACIONES", [{**OBSERVACION, "que_paso": "Texto actualizado"}])
    assert reg.huella() != antes
