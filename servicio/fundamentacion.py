"""Comprueba que una respuesta se apoya en los fragmentos recuperados.

Estas reglas detectan cifras en digitos, documentos no recuperados y
respuestas sin fragmentos. No detectan afirmaciones agregadas ni cifras
escritas con letras.
"""

import re

CIFRAS = re.compile(r"\d+")
DOCUMENTOS = re.compile(r"[\w-]+\.(?:pdf|docx?|txt|md)", re.IGNORECASE)


def problemas_de_respaldo(respuesta, fragmentos, sin_informacion):
    """Devuelve pares (codigo, detalle); vacia si la respuesta esta respaldada."""
    problemas = []
    if not fragmentos and respuesta != sin_informacion:
        problemas.append(("sin_respaldo", "responde sin ningun fragmento"))

    apoyo = " ".join(fragmento["texto"] for fragmento in fragmentos)
    cifras_apoyo = set(CIFRAS.findall(apoyo))
    sin_nombres_documento = DOCUMENTOS.sub("", respuesta)
    for cifra in dict.fromkeys(CIFRAS.findall(sin_nombres_documento)):
        if cifra not in cifras_apoyo:
            problemas.append(
                ("cifra_inventada", f"{cifra} no esta en el apoyo")
            )

    fuentes = {fragmento["fuente"] for fragmento in fragmentos}
    for nombre in dict.fromkeys(DOCUMENTOS.findall(respuesta)):
        if nombre not in fuentes:
            problemas.append(
                ("fuente_inventada", f"{nombre} no se recupero")
            )
    return problemas
