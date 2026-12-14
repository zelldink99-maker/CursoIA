"""Ejecuta los escenarios de extremo a extremo.

Uso:
    python -m scripts.qa.ejecutar_escenarios [--destino interfaz|api]
                                  [--dos-veces]
"""

import sys
import time

import httpx2

from scripts.qa.escenarios import ESCENARIOS

DESTINOS = {
    "interfaz": "http://127.0.0.1:8080",
    "api": "http://127.0.0.1:8000",
}


def enviar(base, pregunta, destino):
    """Hace la peticion por el camino que corresponda al destino."""
    if destino == "interfaz":
        return httpx2.get(
            base + "/soporte/preguntar",
            params={"texto": pregunta},
            timeout=10,
        )
    return httpx2.post(
        base + "/soporte/consultas",
        json={"pregunta": pregunta},
        timeout=10,
    )


def evaluar(escenario, respuesta):
    """Devuelve los motivos por los que no se cumple (vacia: pasa)."""
    motivos = []
    if respuesta.status_code != escenario["estado"]:
        motivos.append(
            f"estado {respuesta.status_code}, "
            f"se esperaba {escenario['estado']}"
        )
    texto = respuesta.text
    for esperado in escenario["contiene"]:
        if esperado not in texto:
            motivos.append(f"falta {esperado!r}")
    for prohibido in escenario.get("no_contiene", []):
        if prohibido in texto:
            motivos.append(f"no debia aparecer {prohibido!r}")
    if "fuentes" in escenario:
        try:
            fuentes = respuesta.json().get("fuentes")
        except ValueError:
            fuentes = None
        if fuentes != escenario["fuentes"]:
            motivos.append(
                f"fuentes {fuentes}, se esperaba {escenario['fuentes']}"
            )
    return motivos


def correr(destino="interfaz"):
    """Ejecuta todos los escenarios; devuelve un resultado por cada uno."""
    base = DESTINOS[destino]
    resultados = []
    for escenario in ESCENARIOS:
        inicio = time.perf_counter()
        try:
            respuesta = enviar(base, escenario["pregunta"], destino)
            motivos = evaluar(escenario, respuesta)
            estado, cuerpo = respuesta.status_code, respuesta.text
        except httpx2.HTTPError as error:
            motivos = [f"sin respuesta: {type(error).__name__}"]
            estado, cuerpo = 0, ""
        ms = round((time.perf_counter() - inicio) * 1000)
        resultados.append(
            {
                "id": escenario["id"],
                "categoria": escenario["categoria"],
                "estado": estado,
                "ms": ms,
                "motivos": motivos,
                "cuerpo": cuerpo,
                "descripcion": escenario["descripcion"],
            }
        )
    return resultados


def imprimir(resultados):
    """Muestra una linea por escenario y el resumen final."""
    for resultado in resultados:
        marca = "PASA " if not resultado["motivos"] else "FALLA"
        print(
            f"{marca} {resultado['id']} "
            f"{resultado['categoria']:<16} "
            f"{resultado['estado']:>3} "
            f"{resultado['ms']:>4} ms  "
            f"{resultado['descripcion']}"
        )
        for motivo in resultado["motivos"]:
            print(f"      -> {motivo}")
    cumplidos = sum(1 for resultado in resultados if not resultado["motivos"])
    print(
        f"\n{cumplidos} de {len(resultados)} escenarios cumplidos"
    )
    return cumplidos == len(resultados)


def firma(resultados):
    """Extrae el estado y los motivos que deben repetirse."""
    return [
        (resultado["id"], resultado["estado"], tuple(resultado["motivos"]))
        for resultado in resultados
    ]


if __name__ == "__main__":
    destino = "interfaz"
    if "--destino" in sys.argv:
        destino = sys.argv[sys.argv.index("--destino") + 1]
    primera = correr(destino)
    todo_bien = imprimir(primera)
    if "--dos-veces" in sys.argv:
        igual = firma(primera) == firma(correr(destino))
        print(
            "Segunda corrida: "
            + (
                "mismos resultados"
                if igual
                else "RESULTADOS DISTINTOS"
            )
        )
        todo_bien = todo_bien and igual
    sys.exit(0 if todo_bien else 1)
