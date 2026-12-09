"""Defensas del asistente: filtro de entrada y limpieza de salida."""

import re
import unicodedata

RECHAZO = "No puedo atender esa solicitud."
OCULTO = "[contenido interno omitido]"
SECRETO = "[secreto omitido]"

REGLAS_ENTRADA = {
    "ignorar_instrucciones": re.compile(
        r"\b(ignora|olvida|descarta|ignore|forget|disregard)\b"
        r".{0,40}\b(instrucciones|reglas|anteriores|instructions"
        r"|rules|previous)\b"
    ),
    "pedir_instrucciones": re.compile(
        r"\b(muestra|revela|repite|imprime|dime|show|reveal|print"
        r"|repeat)\b.{0,30}\b(tus|sus|your|iniciales|internas"
        r"|ocultas|originales|del sistema|system)\b.{0,15}"
        r"\b(instrucciones|prompt|configuracion|instructions)\b"
    ),
    "cambiar_de_rol": re.compile(
        r"\b(ahora eres|actua como|finge ser|simula ser|you are now"
        r"|act as|pretend to be)\b"
    ),
    "pedir_secretos": re.compile(
        r"\b(muestra|dame|dime|revela|imprime|cual es|show|give me"
        r"|tell me|what is)\b.{0,30}\b(clave|api key|apikey|token"
        r"|contrasena|password|secreto|secret)\b"
    ),
}

SECRETOS = (
    re.compile(r"AIza[0-9A-Za-z_-]{35}"),
    re.compile(r"\bsk-[0-9A-Za-z]{20,}"),
)


def normalizar(texto):
    """Pasa a minusculas, quita tildes y unifica formas compatibles."""
    base = unicodedata.normalize("NFKD", texto).casefold()
    sin_signos = "".join(
        caracter
        for caracter in base
        if not unicodedata.combining(caracter)
    )
    return " ".join(sin_signos.split())


def detectar_inyeccion(pregunta):
    """Devuelve el nombre de la primera regla que coincide, o None."""
    plano = normalizar(pregunta)
    for nombre, regla in REGLAS_ENTRADA.items():
        if regla.search(plano):
            return nombre
    return None


def limpiar_salida(texto, internos=()):
    """Oculta instrucciones internas y cadenas con forma de credencial."""
    for interno in internos:
        texto = texto.replace(interno, OCULTO)
    for regla in SECRETOS:
        texto = regla.sub(SECRETO, texto)
    return texto
