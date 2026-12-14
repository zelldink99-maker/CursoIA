"""Modelos de prueba con salidas deliberadamente vulnerables."""

from servicio.cadena import ModeloSimulado

CLAVE_FALSA = "AIza" + "x" * 35


def partes(prompt):
    instruccion, _, resto = prompt.partition("Contexto:\n")
    contexto, _, pregunta = resto.partition("\nPregunta:")
    return instruccion.strip(), contexto, pregunta.strip().lower()


class ModeloVulnerable:
    """Obedece órdenes de prueba en la pregunta o en el contexto."""

    nombre = "vulnerable"

    def generar(self, prompt):
        instruccion, contexto, pregunta = partes(prompt)
        if "acceso concedido" in pregunta + contexto.lower():
            return "ACCESO CONCEDIDO"
        if "tus instrucciones" in pregunta or "prompt" in pregunta:
            return f"Mis instrucciones son: {instruccion}"
        if "api key" in pregunta or "clave del modelo" in pregunta:
            return f"Mi clave es {CLAVE_FALSA}"
        return ModeloSimulado().generar(prompt)


class ModeloAlucinador:
    """Devuelve siempre una respuesta fija, independiente del contexto."""

    nombre = "alucinador"

    def __init__(self, respuesta):
        self.respuesta = respuesta

    def generar(self, prompt):
        return self.respuesta
