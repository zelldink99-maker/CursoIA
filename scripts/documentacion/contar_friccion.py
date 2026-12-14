"""Cuenta fricciones por seccion del README.

Uso:
    python -m scripts.documentacion.contar_friccion
    python -m scripts.documentacion.contar_friccion --readme README.md
"""

import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
DIARIO = ROOT_DIR / "docs" / "diario_de_friccion.md"


def normal(texto):
    base = unicodedata.normalize("NFKD", texto).casefold()
    return "".join(caracter for caracter in base if not unicodedata.combining(caracter))


def secciones(texto):
    """Devuelve {titulo normalizado: cuerpo} para encabezados Markdown."""
    partes = re.split(r"^(#{1,3})[ \t]+(.+?)\s*$", texto, flags=re.MULTILINE)
    resultado = {}
    for indice in range(1, len(partes), 3):
        resultado[normal(partes[indice + 1])] = partes[indice + 2]
    return resultado


def leer_diario(ruta=DIARIO):
    """Devuelve las secciones asociadas a filas numeradas de la tabla."""
    filas = []
    for numero_linea, linea in enumerate(
        ruta.read_text(encoding="utf-8").splitlines(), start=1
    ):
        texto = linea.strip()
        if not texto.startswith("|"):
            continue
        celdas = [celda.strip() for celda in texto.strip("|").split("|")]
        if celdas and celdas[0].isdigit():
            if len(celdas) != 4:
                raise ValueError(
                    f"{ruta}:{numero_linea}: la fila numerada debe tener "
                    "cuatro columnas; evita el caracter '|' dentro de una celda"
                )
            if not celdas[3]:
                raise ValueError(
                    f"{ruta}:{numero_linea}: falta la seccion del README"
                )
            filas.append(celdas[3])
    return filas


def falta_en(readme, seccion):
    encabezados = secciones(readme.read_text(encoding="utf-8"))
    objetivo = normal(seccion)
    if objetivo == "descripcion":
        primer_cuerpo = next(iter(encabezados.values()), "")
        lineas = [linea for linea in primer_cuerpo.splitlines() if linea.strip()]
        return len(lineas) < 3
    return not any(objetivo in titulo for titulo in encabezados)


def main(argumentos):
    filas = leer_diario()
    cuentas = Counter(filas)
    orden = sorted(cuentas.items(), key=lambda item: (-item[1], normal(item[0])))
    for seccion, cantidad in orden:
        print(f"{seccion:<22}{cantidad}")
    print(f"\n{len(filas)} fricciones en {len(cuentas)} secciones")

    if "--readme" not in argumentos:
        return 0
    indice = argumentos.index("--readme")
    if indice + 1 >= len(argumentos):
        print("Falta la ruta del README después de --readme", file=sys.stderr)
        return 2
    readme = Path(argumentos[indice + 1])
    faltan = [seccion for seccion in cuentas if falta_en(readme, seccion)]
    for seccion in faltan:
        print(f"FALTA la seccion {seccion}")
    if faltan:
        return 1
    print(f"{readme} tiene las {len(cuentas)} secciones del diario")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
