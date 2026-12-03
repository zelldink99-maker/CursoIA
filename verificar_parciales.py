"""Verifica el plan y las pruebas parciales del Bloque 39."""

import ast
import re
import subprocess
import sys
import tempfile
from pathlib import Path

PLAN = Path("docs/pruebas_parciales.md")
COLUMNAS = (
    "Componente", "Entrada", "Salida", "Doble", "Archivo",
    "Defecto introducido", "Detectado",
)
DEPENDENCIAS = {
    "httpx", "httpx2", "requests", "socket", "urllib", "subprocess", "docker",
    "dotenv", "TestClient",
}


def leer_plan():
    filas = []
    encabezado = False
    for linea in PLAN.read_text(encoding="utf-8").splitlines():
        if not linea.strip().startswith("|"):
            if encabezado:
                break
            continue
        celdas = tuple(celda.strip() for celda in linea.strip().strip("|").split("|"))
        if celdas == COLUMNAS:
            encabezado = True
        elif encabezado and not all(re.fullmatch(r"[: -]+", celda) for celda in celdas):
            if len(celdas) != len(COLUMNAS):
                raise ValueError("cada fila del plan debe tener siete columnas")
            filas.append(celdas)
    return filas


def revisar_estructura(arboles):
    problemas = []
    for archivo, arbol in arboles.items():
        pruebas = [
            nodo.name for nodo in arbol.body
            if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef))
            and nodo.name.startswith("test_")
        ]
        if len(pruebas) < 3 or not any(nombre.startswith("test_contrato") for nombre in pruebas):
            problemas.append(f"{archivo.name}: se requieren 3+ pruebas y test_contrato")
    return problemas


def revisar_aislamiento(arboles):
    problemas = []
    for archivo, arbol in arboles.items():
        alias_os = {"os"}
        for nodo in ast.walk(arbol):
            if isinstance(nodo, ast.Import):
                alias_os.update(n.asname for n in nodo.names if n.name == "os" and n.asname)
        for nodo in ast.walk(arbol):
            nombres = []
            if isinstance(nodo, ast.Import):
                nombres = [n.name for n in nodo.names]
            elif isinstance(nodo, ast.ImportFrom):
                modulo = nodo.module or ""
                nombres = [modulo] + [f"{modulo}.{n.name}" for n in nodo.names]
            elif isinstance(nodo, ast.Attribute) and isinstance(nodo.value, ast.Name):
                if nodo.value.id in alias_os:
                    nombres = [f"os.{nodo.attr}"]
            if any(
                DEPENDENCIAS.intersection(nombre.split("."))
                or nombre in {"servicio.main", "os.environ", "os.getenv", "os.environb", "os.getenvb"}
                for nombre in nombres
            ):
                problemas.append(f"{archivo.name}:{nodo.lineno}: dependencia de integración o del entorno")
    return problemas


def ejecutar_pruebas(archivos):
    problemas = []
    total = 0
    with tempfile.TemporaryDirectory() as temporal:
        for indice, archivo in enumerate(archivos):
            resultado = subprocess.run(
                [
                    sys.executable, "-m", "pytest", str(archivo), "-q", "--tb=no",
                    "-p", "no:cacheprovider", "--basetemp", str(Path(temporal) / str(indice)),
                ],
                capture_output=True, text=True,
            )
            resumen = (resultado.stdout.strip().splitlines() or [resultado.stderr.strip()])[-1]
            pasan = re.search(r"(\d+) passed", resumen)
            if resultado.returncode or not pasan:
                problemas.append(f"{archivo.name}: {resumen}")
            else:
                total += int(pasan.group(1))
    return problemas, f"pasan {total} pruebas"


def main():
    controles = {}
    try:
        filas = leer_plan()
        archivos = [Path(fila[4]) for fila in filas]
        carpeta_pruebas = Path("tests/parciales").resolve()
        if len(filas) < 4 or len({fila[0] for fila in filas}) != len(filas):
            raise ValueError("se requieren al menos cuatro componentes únicos")
        if len({archivo.resolve() for archivo in archivos}) != len(archivos):
            raise ValueError("cada componente debe tener un archivo propio")
        for fila, archivo in zip(filas, archivos):
            if not all(fila[:5]) or not archivo.is_file() or not archivo.resolve().is_relative_to(carpeta_pruebas):
                raise ValueError(f"fila incompleta o archivo inválido: {fila[0]} ({archivo})")
    except (OSError, ValueError) as error:
        controles["PAR-1"] = ([str(error)], "")
        for regla in ("PAR-2", "PAR-3", "PAR-4", "PAR-5"):
            controles[regla] = (["requiere un plan válido"], "")
    else:
        controles["PAR-1"] = ([], f"{len(filas)} componentes con sus archivos")
        try:
            arboles = {
                archivo: ast.parse(archivo.read_text(encoding="utf-8"), filename=str(archivo))
                for archivo in archivos
            }
        except (SyntaxError, OSError, UnicodeError) as error:
            for regla in ("PAR-2", "PAR-3", "PAR-4"):
                controles[regla] = ([str(error)], "")
        else:
            controles["PAR-2"] = (revisar_estructura(arboles), "3+ pruebas y contrato por archivo")
            aislamiento = revisar_aislamiento(arboles)
            controles["PAR-3"] = (aislamiento, "sin dependencias prohibidas en los archivos")
            controles["PAR-4"] = (
                (["omitido por incumplimientos de aislamiento"], "")
                if aislamiento else ejecutar_pruebas(archivos)
            )
        pendientes = [
            f"{fila[0]}: falta registrar un defecto detectado"
            for fila in filas if not fila[5] or fila[6].casefold() not in {"sí", "si"}
        ]
        controles["PAR-5"] = (pendientes, f"{len(filas)} defectos registrados como detectados")

    cumplidas = 0
    for regla, (problemas, evidencia) in controles.items():
        if problemas:
            print(f"FALLA {regla} -> {'; '.join(problemas)}")
        else:
            print(f"PASA  {regla} -> {evidencia}")
            cumplidas += 1
    print(f"\n{cumplidas} de 5 comprobaciones cumplidas")
    return 0 if cumplidas == 5 else 1


if __name__ == "__main__":
    sys.exit(main())
