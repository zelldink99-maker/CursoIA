"""Genera docs/api.md desde OpenAPI y peticiones ejecutadas en memoria."""

import argparse
import json
import os
import re
import shlex
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient

from scripts.documentacion.ejemplos_api import EJEMPLOS, SALUD_CAMPOS
from servicio import logica
from servicio.main import app

SALIDA = Path(__file__).resolve().parents[2] / "docs" / "api.md"
BASE = "http://127.0.0.1:8000"
METODOS_HTTP = {"get", "put", "post", "delete", "options", "head", "patch", "trace"}
ENTORNO_EJEMPLOS = {
    "ENTORNO": "desarrollo",
    "MODELO": "simulado",
    "GEMINI_API_KEY": "",
    "PERMITIR_RESPALDO": "0",
}


def regla(esquema):
    partes = []
    minimo = esquema.get("minLength")
    maximo = esquema.get("maxLength")
    if minimo is not None and maximo is not None:
        partes.append(f"{minimo} a {maximo} caracteres")
    elif minimo is not None:
        partes.append(f"al menos {minimo} caracteres")
    elif maximo is not None:
        partes.append(f"hasta {maximo} caracteres")
    if "pattern" in esquema:
        partes.append(f"formato `{esquema['pattern']}`")
    return ", ".join(partes) or "sin restricción"


def curl(ejemplo):
    metodo = ejemplo["metodo"]
    comando = "curl -s"
    if metodo != "GET" or "json" in ejemplo:
        comando += f" -X {metodo}"
    comando += f" {shlex.quote(BASE + ejemplo['ruta'])}"
    if "json" in ejemplo:
        cuerpo = json.dumps(ejemplo["json"], ensure_ascii=False)
        comando += f" -H 'Content-Type: application/json' -d {shlex.quote(cuerpo)}"
    return comando


def python_en_powershell(ejemplo):
    cuerpo = f", json={ascii(ejemplo['json'])}" if "json" in ejemplo else ""
    return [
        "```powershell", "@'", "import httpx2",
        f"r = httpx2.request({ejemplo['metodo']!r}, {ascii(BASE + ejemplo['ruta'])}{cuerpo})",
        "print(r.status_code, r.text)", "'@ | python -", "```", "",
    ]


def operaciones(spec):
    return {
        (metodo.upper(), ruta): operacion
        for ruta, elemento in spec["paths"].items()
        for metodo, operacion in elemento.items()
        if metodo in METODOS_HTTP
    }


def ruta_de(ruta_ejemplo, rutas):
    if ruta_ejemplo in rutas:
        return ruta_ejemplo
    for ruta in rutas:
        segmentos = re.split(r"(\{[^{}]+\})", ruta)
        patron = "".join(
            "[^/]+" if segmento.startswith("{") else re.escape(segmento)
            for segmento in segmentos
        )
        if re.fullmatch(patron, ruta_ejemplo):
            return ruta
    return ruta_ejemplo


def operacion_de(ejemplo, contrato):
    metodo = ejemplo["metodo"]
    rutas = [ruta for verbo, ruta in contrato if verbo == metodo]
    return metodo, ruta_de(ejemplo["ruta"], rutas)


def sin_ejemplos(spec):
    contrato = operaciones(spec)
    cubiertas = {
        operacion_de(ejemplo, contrato)
        for ejemplo in EJEMPLOS
        if not ejemplo.get("error_global")
    }
    return [f"{metodo} {ruta}" for metodo, ruta in contrato if (metodo, ruta) not in cubiertas]


def ejecutar(cliente, ejemplo):
    entorno = ENTORNO_EJEMPLOS | ejemplo.get("entorno", {})
    with ExitStack() as contexto:
        contexto.enter_context(patch.dict(os.environ, entorno))
        if ejemplo.get("sin_archivo"):
            carpeta = contexto.enter_context(TemporaryDirectory())
            ruta = Path(carpeta) / "ventas_prueba.csv"
            contexto.enter_context(patch.object(logica, "RUTA_DATOS", ruta))
        respuesta = cliente.request(
            ejemplo["metodo"], ejemplo["ruta"], json=ejemplo.get("json")
        )
    return respuesta.status_code, respuesta.json()


def seccion_ejemplo(cliente, ejemplo):
    estado, cuerpo = ejecutar(cliente, ejemplo)
    lineas = [f"#### {ejemplo['id']}. {ejemplo['titulo']}", ""]
    if ejemplo.get("entorno"):
        lineas += ["Inicia el servicio con `MODELO=real`, sin `GEMINI_API_KEY` y con `PERMITIR_RESPALDO=0`.", ""]
    if ejemplo.get("sin_archivo"):
        lineas += ["Ejemplo ejecutado con el CSV de ventas ausente en un directorio temporal.", ""]
    return lineas + [
        "```bash", curl(ejemplo), "```", "",
    ] + python_en_powershell(ejemplo) + [
        f"Respuesta HTTP **{estado}**.", "",
        "```json", json.dumps(cuerpo, ensure_ascii=False, indent=2), "```", "",
    ]


def resolver(spec, esquema):
    if "$ref" in esquema:
        return spec["components"]["schemas"][esquema["$ref"].rsplit("/", 1)[1]]
    return esquema


def tabla_campos(campos):
    lineas = ["| Campo | Obligatorio | Regla | Descripción |", "|---|---|---|---|"]
    for nombre, requerido, esquema, descripcion in campos:
        obligacion = "Sí" if requerido else "No"
        lineas.append(f"| `{nombre}` | {obligacion} | {regla(esquema)} | {descripcion} |")
    return lineas + [""]


def seccion_operacion(spec, metodo, ruta, operacion):
    lineas = [f"## {metodo} {ruta}", "", operacion.get("summary", ""), ""]
    if operacion.get("description"):
        lineas += [operacion["description"], ""]
    if operacion.get("parameters"):
        lineas += ["**Parámetros**", ""]
        lineas += tabla_campos(
            (p["name"], p.get("required", False), p.get("schema", {}), p.get("description", ""))
            for p in operacion["parameters"]
        )
    contenido = operacion.get("requestBody", {}).get("content", {})
    if "application/json" in contenido:
        esquema = resolver(spec, contenido["application/json"]["schema"])
        lineas += ["**Cuerpo JSON**", ""]
        lineas += tabla_campos(
            (nombre, nombre in esquema.get("required", []), campo, campo.get("description", ""))
            for nombre, campo in esquema.get("properties", {}).items()
        )
    lineas += ["**Respuestas**", "", "| Estado | Significado |", "|---|---|"]
    for estado, respuesta in operacion["responses"].items():
        descripcion = respuesta["description"]
        if descripcion == "Successful Response":
            descripcion = "Respuesta correcta."
        lineas.append(f"| {estado} | {descripcion} |")
    if (metodo, ruta) == ("GET", "/salud"):
        lineas += ["", "### Campos de la respuesta", "", "| Campo | Significado |", "|---|---|"]
        for campo, descripcion in SALUD_CAMPOS.items():
            lineas.append(f"| `{campo}` | {descripcion} |")
        lineas += ["", "Si aparece un 503 al iniciar con `MODELO=real`, revisa `motivo`. "
                   "Para la prueba local, vuelve a iniciar con `MODELO=simulado`."]
    if (metodo, ruta) == ("POST", "/consultas"):
        lineas += ["", "Los ejemplos usan `data/ventas_prueba.csv`. Compara el total y la cantidad "
                   "de pedidos con E-03 y las filas procesadas y rechazadas con E-08. "
                   "Si un período carece de ventas, el servicio devuelve HTTP 200 con "
                   "`metricas` vacío, como en E-09.", "",
                   "**LIM-01.** La API genera reportes de ventas y calidad del CSV. Usa palabras "
                   "clave para seleccionar calidad y genera un reporte de ventas en los demás casos. "
                   "Consulta el [registro de limitaciones](limitaciones.md) para ver su origen y efecto."]
    return lineas + ["", "### Ejemplos", ""]


def documento():
    spec = app.openapi()
    contrato = operaciones(spec)
    lineas = [
        "# Referencia de la API", "",
        "Documento generado por `scripts/documentacion/generar_api_md.py` desde OpenAPI y respuestas reales del servicio.", "",
        f"Dirección base local: `{BASE}`. Los comandos `curl` usan sintaxis de Bash.", "",
        "En Windows PowerShell, usa el bloque de Python de cada ejemplo con el entorno virtual activo. "
        "Para un GET simple también puedes usar `curl.exe`.", "",
    ]
    with TestClient(app, raise_server_exceptions=False) as cliente:
        for (metodo, ruta), operacion in contrato.items():
            lineas += seccion_operacion(spec, metodo, ruta, operacion)
            for ejemplo in EJEMPLOS:
                if not ejemplo.get("error_global") and operacion_de(ejemplo, contrato) == (metodo, ruta):
                    lineas += seccion_ejemplo(cliente, ejemplo)

        lineas += [
            "## Formato de los errores", "",
            "Los manejadores HTTP comunes devuelven los campos de `ErrorRespuesta`. "
            "La respuesta 503 de `/salud` informa la configuración y el motivo en su propio cuerpo.", "",
            "| Campo | Descripción |", "|---|---|",
        ]
        esquema = spec["components"]["schemas"]["ErrorRespuesta"]
        for nombre, campo in esquema["properties"].items():
            lineas.append(f"| `{nombre}` | {campo['description']} |")
        lineas += ["", "### Ejemplos de errores de enrutamiento", ""]
        for ejemplo in EJEMPLOS:
            if ejemplo.get("error_global"):
                lineas += seccion_ejemplo(cliente, ejemplo)
    return "\n".join(lineas)


def main(argumentos=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--comprobar", action="store_true", help="Verifica la referencia guardada.")
    opciones = parser.parse_args(argumentos)
    spec = app.openapi()
    faltan = sin_ejemplos(spec)
    if faltan:
        print("sin ejemplos: " + ", ".join(faltan))
        return 1
    contrato = operaciones(spec)
    for ejemplo in EJEMPLOS:
        if not ejemplo.get("error_global") and operacion_de(ejemplo, contrato) not in contrato:
            print(f"ejemplo {ejemplo['id']} sin operación OpenAPI: {ejemplo['metodo']} {ejemplo['ruta']}")
            return 1
    texto = documento()
    if opciones.comprobar:
        if not SALIDA.is_file() or SALIDA.read_text(encoding="utf-8") != texto:
            print("docs/api.md falta o está desactualizado: ejecuta python -m scripts.documentacion.generar_api_md")
            return 1
        print("docs/api.md está al día con el servicio")
        return 0
    SALIDA.write_text(texto, encoding="utf-8")
    print(f"escrito docs/api.md: {len(EJEMPLOS)} ejemplos ejecutados")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
