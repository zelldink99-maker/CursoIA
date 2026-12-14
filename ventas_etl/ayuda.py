"""Recuperación local y respuesta extractiva desde el manual de VentasETL."""

import re
from pathlib import Path

if __package__:
    from servicio.seguridad import detectar_inyeccion, normalizar
else:
    from seguridad import detectar_inyeccion, normalizar

MANUAL = Path(__file__).resolve().parent / "docs" / "manual_operacion.md"
FUENTE = "ventas_etl/docs/manual_operacion.md"
OMITIR = {"archivo", "ayuda", "como", "cual", "desde", "donde", "para", "puedo", "quiero", "ventas"}
SIN_EVIDENCIA = "No encontré esa información en el manual de VentasETL."
CASO_SIN_EVIDENCIA = "return policy"


def terminos(texto):
    palabras = set(re.findall(r"[a-z0-9]{4,}", normalizar(texto))) - OMITIR
    return {palabra[:-1] if palabra.endswith("s") else palabra for palabra in palabras}


def recuperar_ayuda(pregunta):
    consulta = terminos(pregunta)
    partes = re.split(r"^## (.+)$", MANUAL.read_text(encoding="utf-8"), flags=re.M)
    coincidencias = []
    for titulo, contenido in zip(partes[1::2], partes[2::2]):
        contenido = contenido.strip()
        if detectar_inyeccion(contenido):
            continue
        puntos = len(consulta & terminos(contenido)) + 2 * len(consulta & terminos(titulo))
        if puntos:
            coincidencias.append((puntos, titulo, contenido))
    if not coincidencias:
        return None
    _, titulo, contenido = max(coincidencias, key=lambda pasaje: pasaje[0])
    return {"archivo": FUENTE, "seccion": titulo, "texto": contenido}


def resolver_ayuda(pregunta):
    pasaje = recuperar_ayuda(pregunta)
    if pasaje is None:
        return {"modo": "sin_evidencia", "mensaje": SIN_EVIDENCIA, "documentos": []}
    return {"modo": "documental", "mensaje": pasaje["texto"],
            "documentos": [{"archivo": pasaje["archivo"], "seccion": pasaje["seccion"]}]}
