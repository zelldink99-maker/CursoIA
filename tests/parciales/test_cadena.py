from servicio.cadena import construir_prompt, ejecutar, recuperar


class ModeloEspia:
    """Registra lo recibido y devuelve una respuesta fija."""

    def __init__(self):
        self.prompts = []

    def generar(self, prompt):
        self.prompts.append(prompt)
        return "Respuesta fija."


def test_recuperar_y_construir_prompt_se_entienden():
    pregunta = "¿Cuál es el plazo para devolver?"
    prompt = construir_prompt(pregunta, recuperar(pregunta))
    assert "Tienes 30 dias desde la compra" in prompt


def test_el_modelo_recibe_el_contexto_recuperado():
    espia = ModeloEspia()
    resultado = ejecutar("¿Cuánto tarda el envío?", modelo=espia)
    assert len(espia.prompts) == 1
    assert "Los envios tardan 5 dias habiles." in espia.prompts[0]
    assert resultado == ("Respuesta fija.", ["manual.pdf"])


def test_cadena_completa_con_el_modelo_simulado():
    assert ejecutar("¿Cuál es el plazo para devolver?") == (
        "Tienes 30 dias desde la compra para devolver.",
        ["manual.pdf"],
    )


def test_una_pregunta_compuesta_recibe_las_dos_respuestas():
    texto, fuentes = ejecutar("Cuanto tarda el envio y puedo devolver?")
    assert "30 dias" in texto
    assert "5 dias habiles" in texto
    assert fuentes == ["manual.pdf"]
