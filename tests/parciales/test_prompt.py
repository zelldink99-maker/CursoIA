from servicio.cadena import construir_prompt


def test_el_prompt_incluye_la_pregunta_y_el_contexto():
    prompt = construir_prompt(
        "¿Cuánto tarda?", [{"fuente": "manual.pdf", "texto": "Cinco días."}]
    )
    assert "Contexto:\n- Cinco días." in prompt
    assert prompt.endswith("Pregunta: ¿Cuánto tarda?")


def test_varios_fragmentos_van_uno_por_linea():
    fragmentos = [
        {"fuente": "a.pdf", "texto": "Primer fragmento."},
        {"fuente": "b.pdf", "texto": "Segundo fragmento."},
    ]
    prompt = construir_prompt("¿Qué dice el manual?", fragmentos)
    assert "Contexto:\n- Primer fragmento.\n- Segundo fragmento.\n" in prompt


def test_contexto_vacio_conserva_la_pregunta():
    assert construir_prompt("¿Hay garantía?", []).endswith(
        "Contexto:\n\nPregunta: ¿Hay garantía?"
    )


def test_contrato_el_prompt_es_texto():
    for fragmentos in ([], [{"fuente": "a.pdf", "texto": "Dato"}]):
        assert isinstance(construir_prompt("Pregunta", fragmentos), str)
