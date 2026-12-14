"""Ocho comprobaciones reproducibles del guion de defensa de VentasETL."""

import json
import os
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from scripts.qa import riesgos
from scripts.documentacion import transferencia
from scripts.qa.ataques import ATAQUES
from scripts.documentacion.ejemplos_api import EJEMPLOS
from ventas_etl.demo_gate3 import ESTADOS, RESPALDO, valida_paso
from scripts.documentacion.verificar_decisiones import leer_decisiones, leer_limitaciones
from scripts.documentacion.verificar_readme import sin_secretos

ROOT = Path(__file__).resolve().parents[2]
GUION = ROOT / "docs" / "defensa.md"
PARTES = (("Problema", 1), ("Arquitectura", 2), ("Riesgos y límites", 2), ("Demo", 2), ("Cierre", 1))
TITULO = re.compile(r"^## (\d+)\. (.+) \((\d+) min\)$", re.M)
IDENTIFICADORES = re.compile(r"(?<![\w-])(?:D|R|LIM|T|A|E)-\d{2}(?![\w-])")
TECNOLOGIAS = {
    "Python": ("ventas_etl/Dockerfile", r"FROM python:"),
    "FastAPI": ("ventas_etl/app.py", r"from fastapi import"),
    "Docker Compose": ("ventas_etl/compose.yaml", r"(?m)^services:"),
    "PostgreSQL": ("ventas_etl/compose.yaml", r"image: postgres:"),
    "Gemini": ("ventas_etl/generative.py", r"generateContent"),
    "React": ("ventas_etl/web/package.json", r'"react"\s*:'),
    "pytest": ("requirements.txt", r"(?m)^pytest[=<>]"),
}


def leer_partes(texto):
    hablado = texto.split("\n## Diapositivas", 1)[0]
    encabezados = list(TITULO.finditer(hablado))
    return [
        (int(m[1]), m[2], int(m[3]), hablado[m.end():encabezados[i + 1].start() if i + 1 < len(encabezados) else None].strip())
        for i, m in enumerate(encabezados)
    ]


def contar_palabras(texto):
    return len(re.findall(r"\b[\w]+(?:-[\w]+)*\b", texto))


def pruebas_reales():
    with tempfile.TemporaryDirectory(prefix="medir-guion-", ignore_cleanup_errors=True) as temporal:
        informe = Path(temporal) / "resultados.xml"
        entorno = dict(os.environ, PYTHONUTF8="1")
        entorno.pop("PYTEST_ADDOPTS", None)
        ejecucion = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
             "--basetemp", str(Path(temporal) / "pytest"), "--junitxml", str(informe)],
            cwd=ROOT, env=entorno, capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        if ejecucion.returncode:
            raise ValueError("pytest no terminó correctamente: " + "\n".join(ejecucion.stdout.splitlines()[-6:]))
        suites = list(ET.parse(informe).iter("testsuite"))
        total = sum(int(s.attrib["tests"]) for s in suites)
        omitidas = sum(int(s.attrib.get("skipped", "0")) for s in suites)
        return total - omitidas, omitidas


def revisar(texto, conteo):
    secciones = leer_partes(texto)
    cuerpos = {nombre: cuerpo for _, nombre, _, cuerpo in secciones}
    estructura = [(n, nombre, min_) for n, nombre, min_, _ in secciones]
    esperada = [(n, nombre, min_) for n, (nombre, min_) in enumerate(PARTES, 1)]
    palabras = {nombre: contar_palabras(cuerpos.get(nombre, "")) for nombre, _ in PARTES if nombre != "Demo"}
    decisiones, limites = leer_decisiones(), leer_limitaciones()
    ids_riesgos = {r["id"] for r in riesgos.RIESGOS}
    ids = (set(decisiones) | set(limites) | ids_riesgos | {a["id"] for a in ATAQUES}
           | {o["id"] for o in transferencia.OBSERVACIONES} | {e["id"] for e in EJEMPLOS})
    ids_invalidos = sorted(set(IDENTIFICADORES.findall(texto)) - ids)
    faltan_prefijos = [f"{seccion} ({prefijo})" for seccion, prefijo in
                       (("Arquitectura", "D-"), ("Riesgos y límites", "R-"), ("Riesgos y límites", "LIM-"),
                        ("Demo", "D-"), ("Demo", "LIM-"), ("Demo", "A-"))
                       if not any(i.startswith(prefijo) for i in IDENTIFICADORES.findall(cuerpos.get(seccion, "")))]
    maximo = max(riesgos.residual(r) for r in riesgos.RIESGOS)
    mayores = {r["id"] for r in riesgos.RIESGOS if riesgos.residual(r) == maximo}
    riesgos_omitidos = sorted(mayores - set(IDENTIFICADORES.findall(cuerpos.get("Riesgos y límites", ""))))
    try:
        respaldo = json.loads(RESPALDO.read_text(encoding="utf-8"))
        pasos = respaldo["pasos"]
        respaldo_ok = ([p["paso"] for p in pasos] == list(range(1, 8)) and respaldo["segundos"] <= 120
                       and all(p["http"] == ESTADOS[p["paso"] - 1] and valida_paso(p["paso"], p["respuesta"]) for p in pasos))
    except (OSError, ValueError, KeyError, TypeError):
        respaldo_ok = False
    cifras = {
        "pruebas aprobadas": conteo[0], "pruebas omitidas": conteo[1], "riesgos registrados": len(ids_riesgos),
        "decisiones vigentes": sum(d["Estado"] == "vigente" for d in decisiones.values()),
        "limitaciones declaradas": len(limites), "ejemplos ejecutables": len(EJEMPLOS),
        "riesgos de mayor residual": len(mayores),
    }
    desviaciones = []
    for etiqueta, esperado in cifras.items():
        declaradas = re.findall(rf"\b(\d+) {re.escape(etiqueta)}\b", texto, flags=re.I)
        if not declaradas or any(int(n) != esperado for n in declaradas):
            desviaciones.append(f"{etiqueta}: se espera {esperado}")
    demo = cuerpos.get("Demo", "")
    if re.findall(r"^([1-7])\. ", demo, flags=re.M) != list("1234567") or "503" not in demo or not respaldo_ok:
        desviaciones.append("demo o respaldo: se esperan siete pasos válidos, incluido HTTP 503")
    declaracion = re.search(r"^Tecnologías verificadas: (.+)\.$", texto, flags=re.M)
    nombradas = set(declaracion[1].split(", ")) if declaracion else set()
    sin_codigo = set(TECNOLOGIAS) ^ nombradas
    sin_codigo.update(re.findall(r"\b(?:Chroma|LangGraph|LangChain|Redis|Kafka|OpenAI)\b", texto))
    for nombre, (archivo, patron) in TECNOLOGIAS.items():
        if not re.search(patron, (ROOT / archivo).read_text(encoding="utf-8")):
            sin_codigo.add(nombre)
    laminas = texto.split("\n## Diapositivas", 1)[-1] if "\n## Diapositivas" in texto else ""
    tabla = re.findall(r"^\| (\d+) \| (.+?) \| .+? \|$", laminas, flags=re.M)
    cobertura = {nombre for _, nombre in tabla}
    html = (ROOT / "docs" / "defensa_gate3.html").read_text(encoding="utf-8")
    partes_html = re.findall(r'<section\b[^>]*\bdata-parte="([^"]+)"', html)
    diapositivas_ok = (1 <= len(tabla) <= 8 and [int(i) for i, _ in tabla] == list(range(1, len(tabla) + 1))
                       and cobertura == {nombre for nombre, _ in PARTES} and partes_html == [nombre for _, nombre in tabla])
    seguro, detalle = sin_secretos(texto)
    marcas = bool(re.search(r"(?i:\[(?:COMPLETAR|PENDIENTE|TODO)\])|\b(?:TODO|FIXME)\b", texto))
    return [
        (estructura == esperada, "cinco secciones en orden, con ocho minutos"),
        (all(0 < palabras[n] <= m * 130 for n, m in PARTES if n != "Demo"), str(palabras)),
        (not (ids_invalidos or faltan_prefijos), ", ".join(ids_invalidos + faltan_prefijos) or "referencias verificadas"),
        (not riesgos_omitidos, f"residual {maximo}: " + ", ".join(riesgos_omitidos or sorted(mayores))),
        (not desviaciones, ". ".join(desviaciones) or "cifras de pytest y fuentes concordantes, con respaldo válido"),
        (not sin_codigo, ", ".join(sorted(sin_codigo)) or "tecnologías contrastadas con código y configuración"),
        (diapositivas_ok, f"{len(tabla)} diapositivas y {len(cobertura)} secciones cubiertas"),
        (seguro and not marcas, "quedan marcas de edición" if marcas else detalle),
    ]


def main():
    try:
        comprobaciones = revisar(GUION.read_text(encoding="utf-8"), pruebas_reales())
    except (OSError, ValueError, ET.ParseError) as error:
        print(f"FALLA: {error}")
        return 1
    for indice, (ok, evidencia) in enumerate(comprobaciones, 1):
        print(f"{'PASA' if ok else 'FALLA':5} GUION-{indice} · {evidencia}")
    aprobadas = sum(ok for ok, _ in comprobaciones)
    print(f"{aprobadas} de 8 comprobaciones cumplidas")
    return int(aprobadas != 8)


if __name__ == "__main__":
    raise SystemExit(main())
