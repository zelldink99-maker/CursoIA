from servicio.cadena import ModeloSimulado, SIN_INFORMACION


def test_responde_con_la_primera_linea_del_contexto():
    prompt = "Contexto:\n- Cinco días.\n- Treinta días.\nPregunta: ¿Cuánto tarda?"
    assert ModeloSimulado().generar(prompt) == "Cinco días."


def test_sin_contexto_indica_que_no_hay_informacion():
    prompt = "Contexto:\n\nPregunta: ¿Hay garantía?"
    assert ModeloSimulado().generar(prompt) == SIN_INFORMACION


def test_contrato_la_respuesta_es_texto():
    modelo = ModeloSimulado()
    for prompt in ("Contexto:\n- Datos", "Contexto:\n\nPregunta: ¿Hay datos?"):
        assert isinstance(modelo.generar(prompt), str)
