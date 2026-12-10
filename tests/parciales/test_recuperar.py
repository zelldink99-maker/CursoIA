from servicio.cadena import recuperar


def test_devolucion_trae_el_fragmento_de_devoluciones():
    fragmentos = recuperar("¿Cuál es el plazo para devolver?")
    assert [f["texto"] for f in fragmentos] == [
        "Tienes 30 dias desde la compra para devolver."
    ]


def test_envio_trae_el_fragmento_de_envios():
    fragmentos = recuperar("¿Cuánto tarda el envío?")
    assert [f["texto"] for f in fragmentos] == ["Los envios tardan 5 dias habiles."]


def test_despachos_trae_el_fragmento_de_envios():
    fragmentos = recuperar("Hacen despachos a regiones?")
    assert [f["texto"] for f in fragmentos] == [
        "Los envios tardan 5 dias habiles."
    ]


def test_pregunta_fuera_del_manual_no_trae_nada():
    assert recuperar("¿Venden gift cards?") == []


def test_limitacion_lim_02_otro_idioma_y_sinonimos():
    assert recuperar("return policy") == []
    assert recuperar("Cuanto tarda mi pedido?") == []


def test_no_distingue_mayusculas():
    assert recuperar("DEVOLVER") == recuperar("devolver")


def test_contrato_cada_fragmento_tiene_fuente_y_texto():
    for pregunta in ("devolver el envío", "¿Venden gift cards?"):
        fragmentos = recuperar(pregunta)
        assert isinstance(fragmentos, list)
        for fragmento in fragmentos:
            assert set(fragmento) == {"fuente", "texto"}
            assert all(isinstance(valor, str) for valor in fragmento.values())
