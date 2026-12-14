"""Verifica la Matriz de Pruebas y su registro de ejecucion."""

import re
import sys
import textwrap

from scripts.qa.ejecutar_matriz import (
    CLASIFICACIONES,
    abrir_cliente,
    cargar,
    ejecutar,
    huella,
    registro_de,
    valor,
)

TIPOS = {"valido", "invalido", "borde"}
MINIMO = 4
CAMPOS = ("id", "tipo", "escenario", "peticion", "esperado", "cubre")
FICHA = "docs/ficha_diseno_funcional.md"
CODIGO = re.compile(r"\b(?:RF|RNF|CA)-\d{2}\b")
IMPRESCINDIBLE = re.compile(r"^Imprescindible: (.*)$", re.M)
HUELLA = re.compile(r"Huella de la matriz: ([0-9a-f]{12})")
MIN_DECISION = 20


def estructura(matriz):
    problemas, vistos = [], set()
    for escenario in matriz:
        falta = [campo for campo in CAMPOS if campo not in escenario]
        if falta:
            problemas.append(f"{escenario.get('id', '?')}: faltan {falta}")
            continue
        if escenario["id"] in vistos:
            problemas.append(f"{escenario['id']}: id repetido")
        vistos.add(escenario["id"])
        if escenario["tipo"] not in TIPOS:
            problemas.append(f"{escenario['id']}: tipo {escenario['tipo']!r}")
    if len(matriz) < MINIMO:
        problemas.append(f"hay {len(matriz)}, se piden {MINIMO}")
    tipos = {escenario["tipo"] for escenario in matriz if "tipo" in escenario}
    if not TIPOS <= tipos:
        problemas.append(f"faltan tipos {sorted(TIPOS - tipos)}")
    if problemas:
        return False, "; ".join(problemas)
    return True, f"{len(matriz)} escenarios, los tres tipos"


def esperado_verificable(matriz):
    malos = []
    for escenario in matriz:
        esperado = escenario["esperado"]
        if "estado" not in esperado:
            malos.append(f"{escenario['id']}: sin estado")
        elif not (esperado.get("contiene") or "fuentes" in esperado):
            malos.append(f"{escenario['id']}: solo comprueba el estado")
    if malos:
        return False, "; ".join(malos)
    return True, "estado y contenido en cada esperado"


def trazabilidad(matriz):
    try:
        ficha = open(FICHA, encoding="utf-8").read()
    except OSError:
        return False, f"no existe {FICHA}"
    codigos = set(CODIGO.findall(ficha))
    usados, malos = set(), []
    for escenario in matriz:
        if not escenario["cubre"]:
            malos.append(f"{escenario['id']}: no cubre nada")
        for codigo in escenario["cubre"]:
            usados.add(codigo)
            if codigo not in codigos:
                malos.append(f"{escenario['id']}: {codigo} no esta en la ficha")
    coincidencia = IMPRESCINDIBLE.search(ficha)
    if not coincidencia:
        return False, "no existe la linea Imprescindible:"
    exigidos = set(CODIGO.findall(coincidencia[1]))
    sin = sorted(exigidos - usados)
    if sin:
        malos.append(f"imprescindibles sin escenario: {sin}")
    if malos:
        return False, "; ".join(malos)
    return True, f"{len(usados)} requisitos, con los imprescindibles"


def registro_vigente(matriz, ruta):
    try:
        texto = ruta.read_text(encoding="utf-8")
    except OSError:
        return False, f"no existe {ruta}"
    coincidencia = HUELLA.search(texto)
    if not coincidencia:
        return False, "el registro no trae huella"
    if coincidencia.group(1) != huella(matriz):
        return False, (
            f"huella {coincidencia.group(1)}, la matriz es {huella(matriz)}"
        )
    return True, f"registro de la matriz {coincidencia.group(1)}"


def clasificadas(resultados):
    malos = []
    for resultado in resultados:
        if resultado["resultado"] == "PASA":
            continue
        hallazgo = resultado["hallazgo"]
        if not hallazgo or hallazgo["clasificacion"] not in CLASIFICACIONES:
            malos.append(f"{resultado['id']}: falla sin clasificar")
        elif hallazgo["clasificacion"] != "limitacion":
            malos.append(f"{resultado['id']}: {hallazgo['clasificacion']} abierta")
        elif len(hallazgo["decision"]) < MIN_DECISION:
            malos.append(f"{resultado['id']}: decision demasiado corta")
    if malos:
        return False, "; ".join(malos)
    fallas = sum(
        resultado["resultado"] == "FALLA" for resultado in resultados
    )
    if fallas == 0:
        return True, "ninguna falla"
    return True, f"{fallas} limitacion(es) declarada(s)"


def sin_errores_5xx(resultados):
    malos = [
        resultado["id"]
        for resultado in resultados
        if resultado["estado"] >= 500
    ]
    if malos:
        return False, f"respuestas 5xx en {malos}"
    return True, "ningun escenario provoca un 5xx"


def main(argumentos):
    nombre = valor(argumentos, "--matriz", "matriz_pruebas")
    matriz = cargar(nombre)
    resultados = ejecutar(abrir_cliente(), matriz)
    comprobaciones = [
        ("MAT-1", "estructura", estructura(matriz)),
        ("MAT-2", "esperado claro", esperado_verificable(matriz)),
        ("MAT-3", "trazabilidad", trazabilidad(matriz)),
        (
            "MAT-4",
            "registro vigente",
            registro_vigente(matriz, registro_de(nombre)),
        ),
        ("MAT-5", "fallas clasificadas", clasificadas(resultados)),
        ("MAT-6", "sin errores 5xx", sin_errores_5xx(resultados)),
    ]
    cumplidas = 0
    for identificador, nombre_comprobacion, (ok, evidencia) in comprobaciones:
        cumplidas += ok
        marca = "PASA " if ok else "FALLA"
        linea = (
            f"{marca} {identificador} {nombre_comprobacion} -> {evidencia}"
        )
        print(textwrap.fill(linea, 70, subsequent_indent="      "))
    total = len(comprobaciones)
    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
    return 0 if cumplidas == total else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
