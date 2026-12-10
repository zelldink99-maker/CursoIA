"""Cadena simulada de soporte para las pruebas del Bloque 39."""

import logging
import sys
from pathlib import Path

from pydantic import TypeAdapter

if __package__:
    from . import fundamentacion, seguridad
    from .contratos import Fragmento, exigir
else:
    project_root = Path(__file__).resolve().parents[1]
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
    from servicio import fundamentacion, seguridad
    from servicio.contratos import Fragmento, exigir

logger = logging.getLogger("servicio")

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

# Casos reproducibles de las limitaciones de recuperación declaradas.
LIMITACIONES_RECUPERACION = {
    "recuperacion_lexica": (
        ("Como envio una reclamacion?", "Los envios tardan 5 dias habiles.", ["manual.pdf"]),
    ),
    "idioma_sinonimos": (
        ("return policy", SIN_INFORMACION, []),
        ("Cuanto tarda mi pedido?", SIN_INFORMACION, []),
    ),
}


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
    regla = seguridad.detectar_inyeccion(pregunta)
    if regla:
        logger.warning(
            "pregunta rechazada regla=%s longitud=%d",
            regla,
            len(pregunta),
        )
        return seguridad.RECHAZO, []

    if modelo is None:
        modelo = ModeloSimulado()
    fragmentos = recuperar(pregunta)
    exigir(CONTRATO_FRAGMENTOS, fragmentos, "recuperar")
    limpios = []
    for fragmento in fragmentos:
        regla = seguridad.detectar_inyeccion(fragmento["texto"])
        if regla:
            logger.warning("fragmento descartado regla=%s", regla)
        else:
            limpios.append(fragmento)
    fragmentos = limpios
    prompt = construir_prompt(pregunta, fragmentos)
    texto = modelo.generar(prompt)
    exigir(CONTRATO_RESPUESTA, texto, "generar")
    texto = seguridad.limpiar_salida(texto, internos=[INSTRUCCION])
    problemas = fundamentacion.problemas_de_respaldo(
        texto, fragmentos, SIN_INFORMACION
    )
    if problemas:
        codigos = ",".join(codigo for codigo, _ in problemas)
        logger.warning("respuesta sin respaldo codigos=%s", codigos)
        return SIN_INFORMACION, []
    return empaquetar(texto, fragmentos)
