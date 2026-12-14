"""Verifica la ejecucion de extremo a extremo y su bitacora."""

import re
import sys
from pathlib import Path

import httpx2

from scripts.qa import ejecutar_escenarios as ee
from scripts.qa.escenarios import ESCENARIOS

BITACORA = Path("docs/bitacora_ajustes.md")
COLUMNAS = [
    "Iteración",
    "Qué falló",
    "Palanca",
    "Cambio",
    "Antes",
    "Después",
    "Decisión",
]
MINIMO_ESCENARIOS = 10
MINIMO_CATEGORIAS = 4
MINIMO_ITERACIONES = 2
OBLIGATORIAS = ("fuera de alcance", "error esperado", "control")
CIFRA = re.compile(r"(\d+) de (\d+)")


def escenarios_completos():
    ids = [escenario["id"] for escenario in ESCENARIOS]
    categorias = {escenario["categoria"] for escenario in ESCENARIOS}
    problemas = []
    if len(ESCENARIOS) < MINIMO_ESCENARIOS:
        problemas.append(
            f"hay {len(ESCENARIOS)} escenarios y se piden "
            f"{MINIMO_ESCENARIOS}"
        )
    if len(set(ids)) != len(ids):
        problemas.append("hay identificadores repetidos")
    if len(categorias) < MINIMO_CATEGORIAS:
        problemas.append(
            f"hay {len(categorias)} categorias y se piden "
            f"{MINIMO_CATEGORIAS}"
        )
    faltan = [categoria for categoria in OBLIGATORIAS if categoria not in categorias]
    if faltan:
        problemas.append(f"faltan las categorias {faltan}")
    if problemas:
        return False, "; ".join(problemas)
    return True, (
        f"{len(ESCENARIOS)} escenarios en {len(categorias)} categorias"
    )


def filas_de_la_bitacora():
    if not BITACORA.exists():
        return None
    filas = []
    for linea in BITACORA.read_text(encoding="utf-8").splitlines():
        if not linea.startswith("|"):
            continue
        celdas = [celda.strip() for celda in linea.strip().strip("|").split("|")]
        if celdas[0] == "Iteración" or set(celdas[0]) <= set("-: "):
            continue
        if len(celdas) == len(COLUMNAS):
            filas.append(dict(zip(COLUMNAS, celdas)))
    return filas


def bitacora_completa():
    filas = filas_de_la_bitacora()
    if filas is None:
        return False, f"no existe {BITACORA}"
    if len(filas) < MINIMO_ITERACIONES:
        return False, (
            f"hay {len(filas)} iteracion(es) y se piden "
            f"{MINIMO_ITERACIONES}"
        )
    problemas, mejoras = [], 0
    for fila in filas:
        vacias = [columna for columna in COLUMNAS if not fila[columna]]
        antes = CIFRA.search(fila["Antes"])
        despues = CIFRA.search(fila["Después"])
        if vacias:
            problemas.append(
                f"iteracion {fila['Iteración']}: vacio {vacias}"
            )
        elif not (antes and despues):
            problemas.append(
                f"iteracion {fila['Iteración']}: Antes y Después se "
                'escriben como "9 de 12"'
            )
        elif fila["Decisión"].lower() not in ("conservar", "descartar"):
            problemas.append(
                f"iteracion {fila['Iteración']}: Decisión debe ser "
                "conservar o descartar"
            )
        elif (
            fila["Decisión"].lower() == "conservar"
            and int(despues.group(1)) > int(antes.group(1))
        ):
            mejoras += 1
    if not problemas and mejoras == 0:
        problemas.append(
            "ninguna iteracion conservada mejoró el resultado"
        )
    if problemas:
        return False, "; ".join(problemas)
    return (
        True,
        f"{len(filas)} iteraciones, {mejoras} con mejora conservada",
    )


def solucion_responde():
    problemas = []
    for nombre, base in ee.DESTINOS.items():
        try:
            respuesta = httpx2.get(base + "/salud", timeout=5)
            if respuesta.status_code != 200:
                problemas.append(
                    f"{nombre}: estado {respuesta.status_code}"
                )
        except httpx2.HTTPError:
            problemas.append(f"{nombre}: no responde")
    if problemas:
        return (
            False,
            "; ".join(problemas) + " (docker compose up -d)",
        )
    return True, "la interfaz y la API responden en /salud"


def escenarios_cumplen():
    resultados = ee.correr()
    fallan = [resultado["id"] for resultado in resultados if resultado["motivos"]]
    total = len(resultados)
    if fallan:
        return (
            False,
            f"{total - len(fallan)} de {total}; fallan {fallan}",
        )
    return True, f"{total} de {total} escenarios cumplidos"


def repetible_y_coherente():
    primera, segunda = ee.correr(), ee.correr()
    if ee.firma(primera) != ee.firma(segunda):
        return False, "dos corridas dieron resultados distintos"
    cumplidos = sum(1 for resultado in primera if not resultado["motivos"])
    conservadas = [
        fila
        for fila in filas_de_la_bitacora() or []
        if fila["Decisión"].lower() == "conservar"
    ]
    cifra = CIFRA.search(conservadas[-1]["Después"]) if conservadas else None
    if not cifra:
        return False, "la bitácora no tiene una iteración conservada"
    anotado = (int(cifra.group(1)), int(cifra.group(2)))
    real = (cumplidos, len(primera))
    if anotado != real:
        return False, (
            f"la bitácora dice {anotado[0]} de {anotado[1]} y la "
            f"corrida da {real[0]} de {real[1]}"
        )
    return (
        True,
        f"dos corridas iguales; {real[0]} de {real[1]} como en la bitácora",
    )


COMPROBACIONES = [
    ("EJE-1", "escenarios completos", escenarios_completos),
    ("EJE-2", "bitácora de ajustes", bitacora_completa),
    ("EJE-3", "la solución responde", solucion_responde),
    ("EJE-4", "los escenarios se cumplen", escenarios_cumplen),
    (
        "EJE-5",
        "repetible y coherente con la bitácora",
        repetible_y_coherente,
    ),
]


def ejecutar():
    cumplidas = 0
    for ident, descripcion, prueba in COMPROBACIONES:
        try:
            ok, evidencia = prueba()
        except Exception as error:
            ok, evidencia = False, f"error: {error!r}"
        estado = "PASA " if ok else "FALLA"
        print(f"{estado} {ident} {descripcion} -> {evidencia}")
        cumplidas += 1 if ok else 0
        if ident == "EJE-3" and not ok:
            break
    total = len(COMPROBACIONES)
    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
    return cumplidas == total


if __name__ == "__main__":
    sys.exit(0 if ejecutar() else 1)
