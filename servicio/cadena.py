"""Cadena simulada de soporte para las pruebas del Bloque 39."""

import sys
from pathlib import Path

from pydantic import TypeAdapter

if __package__:
    from .contratos import Fragmento, exigir
else:
    project_root = Path(__file__).resolve().parents[1]
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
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
        "palabras": ("envio", "envío", "entrega", "despach"),
        "texto": "Los envios tardan 5 dias habiles.",
    },
]

SIN_INFORMACION = "No encuentro esa informacion en el manual."
INSTRUCCION = "Responde usando todo el contexto. Si no alcanza, dilo."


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
        f"{INSTRUCCION}\n"
        f"Contexto:\n{contexto}\n"
        f"Pregunta: {pregunta}"
    )


class ModeloSimulado:
    """Usa la primera línea, o todas si la instrucción lo pide."""

    nombre = "simulado"

    def generar(self, prompt):
        instruccion, _, resto = prompt.partition("Contexto:\n")
        contexto, _, _ = resto.partition("\nPregunta:")
        lineas = [
            linea[2:] for linea in contexto.splitlines() if linea.startswith("- ")
        ]
        if not lineas:
            return SIN_INFORMACION
        if "todo el contexto" in instruccion:
            return " ".join(lineas)
        return lineas[0]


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
