import pytest

from servicio import cadena
from servicio.contratos import ContratoIncumplido, exigir


def test_un_fragmento_correcto_cumple_el_contrato():
    fragmentos = [{"fuente": "manual.pdf", "texto": "Hola."}]
    exigir(cadena.CONTRATO_FRAGMENTOS, fragmentos, "recuperar")


def test_un_campo_con_otro_nombre_nombra_al_componente():
    fragmentos = [{"fuente": "manual.pdf", "contenido": "Hola."}]
    with pytest.raises(ContratoIncumplido) as error:
        exigir(cadena.CONTRATO_FRAGMENTOS, fragmentos, "recuperar")
    mensaje = str(error.value)
    assert mensaje.startswith("recuperar no cumple su contrato")
    assert "0.texto: Field required" in mensaje
    assert "0.contenido: Extra inputs are not permitted" in mensaje


def test_el_mensaje_no_incluye_los_datos_recibidos():
    fragmentos = [{"fuente": "manual.pdf", "texto": b"SECRETO", "CLAVE_PRIVADA": 1}]
    with pytest.raises(ContratoIncumplido) as error:
        exigir(cadena.CONTRATO_FRAGMENTOS, fragmentos, "recuperar")
    assert "0.texto: Input should be a valid string" in str(error.value)
    assert "SECRETO" not in str(error.value)
    assert "CLAVE_PRIVADA" not in str(error.value)


def test_la_cadena_rechaza_un_recuperador_con_otro_contrato(monkeypatch):
    monkeypatch.setattr(cadena, "recuperar", lambda pregunta: [{"contenido": "x"}])
    with pytest.raises(ContratoIncumplido, match="recuperar no cumple su contrato"):
        cadena.ejecutar("¿Cuál es el plazo para devolver?")


def test_la_cadena_rechaza_un_modelo_que_devuelve_un_objeto():
    class ModeloQueDevuelveUnObjeto:
        def generar(self, prompt):
            return {"respuesta": "Tienes 30 dias."}

    with pytest.raises(ContratoIncumplido, match="generar no cumple su contrato"):
        cadena.ejecutar("¿Cuál es el plazo para devolver?", ModeloQueDevuelveUnObjeto())
