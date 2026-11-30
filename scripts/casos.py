"""Casos HTTP compartidos por el cliente externo y las pruebas de FastAPI."""

import json

CASOS = [
    {
        "id": "V-01", "descripcion": "CA-03: total de ventas de noviembre de 2026",
        "metodo": "POST", "ruta": "/consultas",
        "json": {"pregunta": "¿Cuánto se vendió en noviembre de 2026?"},
        "estado": 200, "contiene": '"ventas_totales":300',
    },
    {
        "id": "V-02", "descripcion": "CA-11: fuente del reporte de calidad",
        "metodo": "POST", "ruta": "/consultas",
        "json": {"pregunta": "¿Qué problemas de calidad tiene el archivo?"},
        "estado": 200, "contiene": '"fuentes":["data/ventas_prueba.csv"]',
    },
    {
        "id": "V-03", "descripcion": "CA-06: periodo sin ventas, con m?tricas vac?as",
        "metodo": "POST", "ruta": "/consultas",
        "json": {"pregunta": "Ventas de noviembre de 2027"},
        "estado": 200, "contiene": '"metricas":{}',
    },
    {
        "id": "V-04", "descripcion": "comprobación de salud",
        "metodo": "GET", "ruta": "/salud",
        "estado": 200, "contiene": '"estado":"ok"',
    },
    {
        "id": "I-01", "descripcion": "falta el campo pregunta",
        "metodo": "POST", "ruta": "/consultas", "json": {},
        "estado": 422, "contiene": '"codigo":"entrada_invalida"',
    },
    {
        "id": "I-02", "descripcion": "pregunta vacía",
        "metodo": "POST", "ruta": "/consultas", "json": {"pregunta": ""},
        "estado": 422, "contiene": "at least 3 characters",
    },
    {
        "id": "I-03", "descripcion": "pregunta de solo espacios",
        "metodo": "POST", "ruta": "/consultas", "json": {"pregunta": "   "},
        "estado": 422, "contiene": "at least 3 characters",
    },
    {
        "id": "I-04", "descripcion": "pregunta de 600 caracteres",
        "metodo": "POST", "ruta": "/consultas", "json": {"pregunta": "a" * 600},
        "estado": 422, "contiene": "at most 500 characters",
    },
    {
        "id": "I-05", "descripcion": "pregunta con tipo incorrecto",
        "metodo": "POST", "ruta": "/consultas", "json": {"pregunta": 123},
        "estado": 422, "contiene": "valid string",
    },
    {
        "id": "I-06", "descripcion": "JSON mal formado",
        "metodo": "POST", "ruta": "/consultas", "contenido": '{"pregunta":',
        "tipo_contenido": "application/json",
        "estado": 422, "contiene": "JSON decode error",
    },
    {
        "id": "I-07", "descripcion": "cuerpo enviado como formulario",
        "metodo": "POST", "ruta": "/consultas",
        "contenido": '{"pregunta":"hola"}',
        "tipo_contenido": "application/x-www-form-urlencoded",
        "estado": 422, "contiene": '"campo":"cuerpo"',
    },
    {
        "id": "I-08", "descripcion": "cuerpo JSON con forma de lista",
        "metodo": "POST", "ruta": "/consultas", "json": ["hola"],
        "estado": 422, "contiene": '"campo":"cuerpo"',
    },
    {
        "id": "I-09", "descripcion": "método no permitido",
        "metodo": "GET", "ruta": "/consultas",
        "estado": 405, "contiene": '"codigo":"metodo_no_permitido"',
    },
    {
        "id": "I-10", "descripcion": "ruta inexistente",
        "metodo": "GET", "ruta": "/ruta-inexistente",
        "estado": 404, "contiene": '"codigo":"no_encontrado"',
    },
]


def ejecutar_caso(cliente, caso):
    """Envía una petición con cualquier cliente que implemente request."""
    opciones = {}
    if "contenido" in caso:
        opciones = {
            "content": caso["contenido"],
            "headers": {"Content-Type": caso["tipo_contenido"]},
        }
    elif "json" in caso:
        opciones = {"json": caso["json"]}

    respuesta = cliente.request(caso["metodo"], caso["ruta"], **opciones)
    tipo = respuesta.headers.get("content-type", "").split(";", 1)[0].strip()
    if tipo.lower() != "application/json":
        return False, respuesta.status_code, f"Content-Type inesperado: {tipo or '(ausente)'}"

    try:
        cuerpo = json.dumps(respuesta.json(), ensure_ascii=False, separators=(",", ":"))
    except ValueError:
        return False, respuesta.status_code, "La respuesta no contiene JSON válido"

    cumple = respuesta.status_code == caso["estado"] and caso["contiene"] in cuerpo
    return cumple, respuesta.status_code, respuesta.text
