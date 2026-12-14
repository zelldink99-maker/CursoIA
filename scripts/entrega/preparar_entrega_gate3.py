"""Indexa el proyecto y construye un ZIP verificable para la entrega Gate 3."""

import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path, PurePosixPath
from zipfile import ZIP_DEFLATED, ZipFile

from scripts.buscar_secretos import archivos_limpios

ROOT = Path(__file__).resolve().parents[2]
INDICE = "docs/inventario_gate3.md"
DESTINO = ROOT / "entrega" / "VentasETL-Gate3.zip"
REQUERIDOS = {
    "README.md", "CHANGELOG.md", "docs/entrega_gate3.md",
    "docs/decisiones.md", "docs/limitaciones.md", "docs/matriz_riesgos_bloque43.md",
    "ventas_etl/README.md", "ventas_etl/compose.yaml", "ventas_etl/docs/demo_respaldo.json",
    "ventas_etl/docs/manual_operacion.md", "ventas_etl/docs/arquitectura_gate3.md",
    "ventas_etl/docs/puesta_en_marcha.webm", "ventas_etl/verificar_demo.py",
}


def permitido(nombre):
    ruta = PurePosixPath(nombre)
    return (
        not ruta.is_absolute() and ".." not in ruta.parts
        and ruta.parts[:1] != ("entrega",)
        and not set(ruta.parts) & {".git", ".aws", ".codex", ".agents", "venv", ".venv", "node_modules",
                                   "vectorstore", "vectorstore_ejemplo", "local_data", ".pytest_cache"}
        and not (ruta.name.startswith(".env") and ruta.name != ".env.example")
        and ruta.suffix.lower() not in {".key", ".pem", ".p12", ".pfx", ".sqlite3", ".log"}
    )


def archivos_repositorio():
    raw = subprocess.check_output(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=ROOT)
    candidatos = set(filter(None, raw.decode("utf-8").split("\0")))
    return sorted(nombre for nombre in candidatos if permitido(nombre) and (ROOT / nombre).is_file()
                  and (ROOT / nombre).resolve().is_relative_to(ROOT) and not (ROOT / nombre).is_symlink())


def inventario(archivos):
    md = sorted({nombre for nombre in archivos if nombre.lower().endswith(".md")} | {INDICE})
    gate2 = [nombre for nombre in archivos if nombre.startswith("src/GATE_2/")]
    app = [nombre for nombre in archivos if nombre.startswith("ventas_etl/") and nombre not in md]
    texto = ["# Inventario de la entrega Gate 3", "",
             f"El repositorio contiene {len(gate2)} archivos del laboratorio Gate 2 y {len(md)} documentos Markdown.",
             "", "## Puntos de entrada", "",
             "- [Aplicación Excel y PostgreSQL](../ventas_etl/README.md).",
             "- [Video de puesta en marcha](../ventas_etl/docs/puesta_en_marcha.webm).",
             "- [Servicio CSV y API de soporte](api.md).",
             "- [Evaluación Gate 3](entrega_gate3.md) y [changelog](../CHANGELOG.md).",
             "- [Pruebas](../tests) y [herramientas](../scripts).",
             "", "## Aplicación VentasETL", ""]
    texto.extend(f"- [{nombre.removeprefix('ventas_etl/')}](../{nombre})" for nombre in app)
    texto += ["", "## Código íntegro de Gate 2", ""]
    texto.extend(f"- [{Path(nombre).name}](../{nombre})" for nombre in gate2)
    texto += ["", "## Documentación Markdown", ""]
    texto.extend(f"- [{nombre}](../{nombre})" for nombre in md)
    return "\n".join(texto) + "\n", len(gate2), len(md)


def crear_zip(archivos, destino):
    faltantes = REQUERIDOS.difference(archivos)
    if faltantes or not any(nombre.startswith("src/GATE_2/") for nombre in archivos):
        raise ValueError("faltan archivos de entrega: " + ", ".join(sorted(faltantes)))
    limpio, evidencia = archivos_limpios()
    if not limpio:
        raise ValueError(evidencia)
    destino.parent.mkdir(parents=True, exist_ok=True)
    temporal = destino.with_suffix(".parcial")
    hashes = {}
    try:
        with ZipFile(temporal, "w", ZIP_DEFLATED) as zip_:
            for nombre in archivos:
                contenido = (ROOT / nombre).read_bytes()
                hashes[nombre] = hashlib.sha256(contenido).hexdigest()
                zip_.writestr("VentasETL-Gate3/" + nombre, contenido)
            zip_.writestr("VentasETL-Gate3/manifest_gate3.json", json.dumps(hashes, indent=2, ensure_ascii=False) + "\n")
        with ZipFile(temporal) as zip_:
            if zip_.testzip() or any(hashlib.sha256(zip_.read("VentasETL-Gate3/" + nombre)).hexdigest() != esperado
                                     for nombre, esperado in hashes.items()):
                raise ValueError("la verificación de integridad del ZIP falló")
        os.replace(temporal, destino)
    finally:
        temporal.unlink(missing_ok=True)


def main(argumentos=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--solo-indice", action="store_true")
    args = parser.parse_args(argumentos)
    try:
        archivos = archivos_repositorio()
        texto, gate2, md = inventario(archivos)
        (ROOT / INDICE).write_text(texto, encoding="utf-8")
        if not args.solo_indice:
            crear_zip(sorted(set(archivos) | {INDICE}), DESTINO)
            print("ZIP verificado en entrega/VentasETL-Gate3.zip")
        print(f"Inventario: {gate2} archivos Gate 2 y {md} Markdown")
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"No se pudo preparar la entrega: {error}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
