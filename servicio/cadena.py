"""Cadena simulada de soporte para las pruebas del Bloque 39."""

from pydantic import TypeAdapter

from servicio.contratos import Fragmento, exigir

CONTRATO_FRAGMENTOS = TypeAdapter(list[Fragmento])
CONTRATO_RESPUESTA = TypeAdapter(str)

MANUAL = [
    {
        "fuente": "manual.pdf",
        "palabras": ("devol", "reembols"),
        "texto": "Tienes 30 dias desde la compra para devolver.",
    },
    {
        "fuente": "manual.pdf",
        "palabras": ("envio", "envío", "entrega"),
        "texto": "Los envios tardan 5 dias habiles.",
    },
]

SIN_INFORMACION = "No encuentro esa informacion en el manual."


def recuperar(pregunta):
    """Devuelve los fragmentos que coinciden con la consulta."""
    consulta = pregunta.lower()
    return [
        {"fuente": entrada["fuente"], "texto": entrada["texto"]}
        for entrada in MANUAL
        if any(palabra in consulta for palabra in entrada["palabras"])
    ]


def construir_prompt(pregunta, fragmentos):
    """Incluye cada fragmento en una línea del contexto."""
    contexto = "\n".join(f"- {fragmento['texto']}" for fragmento in fragmentos)
    return (
        "Responde solo con el contexto. Si no alcanza, dilo.\n"
        f"Contexto:\n{contexto}\n"
        f"Pregunta: {pregunta}"
    )


class ModeloSimulado:
    """Responde con la primera línea del contexto."""

    def generar(self, prompt):
        _, _, resto = prompt.partition("Contexto:\n")
        contexto, _, _ = resto.partition("\nPregunta:")
        lineas = [
            linea[2:] for linea in contexto.splitlines() if linea.startswith("- ")
        ]
        return lineas[0] if lineas else SIN_INFORMACION


def empaquetar(texto, fragmentos):
    """Devuelve el texto y las fuentes en orden de aparición."""
    fuentes = []
    for fragmento in fragmentos:
        if fragmento["fuente"] not in fuentes:
            fuentes.append(fragmento["fuente"])
    return texto, fuentes


def ejecutar(pregunta, modelo=None):
    """Ejecuta la cadena con un modelo que implementa generar(prompt)."""
    if modelo is None:
        modelo = ModeloSimulado()
    fragmentos = recuperar(pregunta)
    exigir(CONTRATO_FRAGMENTOS, fragmentos, "recuperar")
    prompt = construir_prompt(pregunta, fragmentos)
    texto = modelo.generar(prompt)
    exigir(CONTRATO_RESPUESTA, texto, "generar")
    return empaquetar(texto, fragmentos)
