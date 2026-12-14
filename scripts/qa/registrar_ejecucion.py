"""Genera docs/registro_ejecucion.md con la evidencia de una corrida.

Uso:
    python -m scripts.qa.registrar_ejecucion

Escribe solo la zona automatica (entre AUTO:INICIO y AUTO:FIN).
Lo que escribas fuera de esa zona se conserva.
"""

import datetime
import json
import platform
import re
import subprocess
import sys
from pathlib import Path

import httpx2

from scripts.qa import ejecutar_escenarios as ee
from scripts.qa.escenarios import ESCENARIOS
from scripts.buscar_secretos import ASIGNACION, CLAVE_GOOGLE

REGISTRO = Path("docs/registro_ejecucion.md")
BITACORA = Path("docs/bitacora_ajustes.md")
INICIO = "<!-- AUTO:INICIO -->"
FIN = "<!-- AUTO:FIN -->"

COMPONENTES = [
    (
        "Interfaz web",
        "real",
        "contenedor asistente-soporte/interfaz",
    ),
    ("API", "real", "contenedor asistente-soporte/api"),
    ("Recuperación", "simulado", "manual en memoria (cadena.py)"),
    ("Datos de pedidos", "simulado", "PEDIDOS en logica.py"),
]

PARTE_MANUAL = """## Qué se observó

[COMPLETAR] Lo que viste al ejecutar y que las cifras no dicen.

## Qué no se probó

[COMPLETAR] Lo que esta ejecución no demuestra, en una o dos frases.

## Siguiente paso

[COMPLETAR] Una sola acción concreta para la próxima iteración.
"""


def comando(*args):
    resultado = subprocess.run(
        args,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return resultado.returncode, resultado.stdout.strip()


def commit_del_codigo():
    codigo, hash_corto = comando("git", "rev-parse", "--short", "HEAD")
    if codigo != 0:
        return "sin repositorio git"
    codigo, cambios = comando(
        "git",
        "status",
        "--porcelain",
        "--",
        ".",
        ":(exclude)docs/**",
    )
    if codigo != 0:
        return f"{hash_corto} (estado sin verificar)"
    estado = "con cambios sin confirmar" if cambios else "sin cambios"
    return f"{hash_corto} ({estado})"


def imagenes():
    codigo, texto = comando("docker", "compose", "ps", "--format", "json")
    if codigo != 0 or not texto:
        return "sin imágenes de Compose verificadas"
    filas = (
        json.loads(texto) if texto.startswith("[")
        else [json.loads(linea) for linea in texto.splitlines() if linea]
    )
    return ", ".join(
        f"{fila['Image']} ({fila['Health'] or fila['State']})"
        for fila in filas
    )


def pruebas():
    codigo, texto = comando(sys.executable, "-m", "pytest", "-q")
    pasan = re.search(r"(\d+) passed", texto)
    fallan = re.search(r"(\d+) failed", texto)
    omitidas = re.search(r"(\d+) skipped", texto)
    errores = re.search(r"(\d+) errors?\b", texto)
    aprobadas = int(pasan[1]) if pasan else 0
    fallidas = (int(fallan[1]) if fallan else 0) + (int(errores[1]) if errores else 0)
    return aprobadas, fallidas or int(codigo != 0), int(omitidas[1]) if omitidas else 0


def iteraciones():
    if not BITACORA.exists():
        return 0, 0
    filas = [
        linea
        for linea in BITACORA.read_text(encoding="utf-8").splitlines()
        if linea.startswith("| ") and len(linea) > 2 and linea[2].isdigit()
    ]
    conservadas = sum(1 for linea in filas if "| conservar |" in linea)
    return len(filas), conservadas


DETALLE_MODELO = {
    "simulado": "ModeloSimulado, sin red ni clave",
    "respaldo": "ModeloRespaldo, porque el modelo real no está disponible",
    "real": "Modelo real de Gemini",
    "ninguno": "Ningún modelo disponible",
}


def modelo_activo():
    try:
        datos = httpx2.get(ee.DESTINOS["api"] + "/salud", timeout=5).json()
    except (httpx2.HTTPError, ValueError):
        return "desconocido"
    activo = datos.get("modelo_activo") if isinstance(datos, dict) else None
    if isinstance(activo, str) and activo in DETALLE_MODELO:
        return activo
    return "desconocido"


def zona_automatica():
    resultados = ee.correr("interfaz")
    cumplidos = sum(1 for resultado in resultados if not resultado["motivos"])
    pasan, fallan, omitidas = pruebas()
    hechas, conservadas = iteraciones()
    ahora = datetime.datetime.now(datetime.timezone.utc)
    lineas = [
        "## Ejecución",
        "",
        "| Campo | Valor |",
        "|---|---|",
        f"| Fecha (UTC) | {ahora:%Y-%m-%d %H:%M:%S} |",
        f"| Commit del código | {commit_del_codigo()} |",
        f"| Python | {platform.python_version()} |",
        f"| Imágenes | {imagenes()} |",
        "",
        "## Componentes",
        "",
        "| Componente | Modo | Detalle |",
        "|---|---|---|",
    ]
    activo = modelo_activo()
    filas = COMPONENTES + [("Modelo", activo, DETALLE_MODELO.get(activo, "No se pudo consultar"))]
    lineas += [
        f"| {componente} | {modo} | {detalle} |"
        for componente, modo, detalle in filas
    ]
    lineas += [
        "",
        "## Resultados",
        "",
        f"- Escenarios: {cumplidos} de {len(resultados)} cumplidos "
        "(por la interfaz).",
        f"- Pruebas automáticas: {pasan} pasan, {fallan} fallan, {omitidas} omitidas.",
        f"- Ajustes: {hechas} iteraciones, {conservadas} conservadas "
        "(ver docs/bitacora_ajustes.md).",
        "",
        "| Escenario | Categoría | Resultado |",
        "|---|---|---|",
    ]
    for resultado in resultados:
        veredicto = (
            "pasa"
            if not resultado["motivos"]
            else "; ".join(resultado["motivos"])
        )
        lineas.append(
            f"| {resultado['id']} | {resultado['categoria']} | {veredicto} |"
        )
    return "\n".join(lineas)


def con_forma_de_secreto(texto):
    return bool(
        CLAVE_GOOGLE.search(texto) or ASIGNACION.search(texto)
    )


def armar(zona, previo):
    if previo and INICIO in previo and FIN in previo:
        antes, _, resto = previo.partition(INICIO)
        _, _, despues = resto.partition(FIN)
        return f"{antes}{INICIO}\n{zona}\n{FIN}{despues}"
    return (
        "# Registro de ejecución\n\n"
        f"{INICIO}\n{zona}\n{FIN}\n\n{PARTE_MANUAL}"
    )


def main():
    try:
        respuesta = httpx2.get(
            ee.DESTINOS["interfaz"] + "/salud",
            timeout=5,
        )
        if respuesta.status_code != 200:
            print(
                "La solución no responde: ejecuta docker compose up -d"
            )
            return 1
    except httpx2.HTTPError:
        print(
            "La solución no responde: ejecuta docker compose up -d"
        )
        return 1
    zona = zona_automatica()
    previo = (
        REGISTRO.read_text(encoding="utf-8")
        if REGISTRO.exists()
        else ""
    )
    texto = armar(zona, previo)
    if con_forma_de_secreto(texto):
        print("El registro tiene forma de secreto: no se escribio.")
        return 1
    REGISTRO.write_text(texto, encoding="utf-8")
    print(f"Registro escrito en {REGISTRO}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
