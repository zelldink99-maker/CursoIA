from servicio.cadena import empaquetar


def test_devuelve_el_texto_y_sus_fuentes():
    fragmentos = [{"fuente": "manual.pdf", "texto": "Contexto."}]
    assert empaquetar("Respuesta.", fragmentos) == ("Respuesta.", ["manual.pdf"])


def test_no_repite_fuentes_y_respeta_el_orden():
    fragmentos = [
        {"fuente": "b.pdf", "texto": "Primero."},
        {"fuente": "a.pdf", "texto": "Segundo."},
        {"fuente": "b.pdf", "texto": "Tercero."},
    ]
    assert empaquetar("Respuesta.", fragmentos) == ("Respuesta.", ["b.pdf", "a.pdf"])


def test_sin_fragmentos_devuelve_una_lista_vacia():
    assert empaquetar("Sin información.", []) == ("Sin información.", [])


def test_las_fuentes_son_una_lista_de_textos():
    _, fuentes = empaquetar("Respuesta.", [{"fuente": "manual.pdf", "texto": "Dato"}])
    assert isinstance(fuentes, list)
    assert all(isinstance(fuente, str) for fuente in fuentes)
