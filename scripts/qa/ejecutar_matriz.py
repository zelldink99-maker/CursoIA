"""Ejecuta una Matriz de Pruebas y deja el resultado en un registro.

Uso:
    python -m scripts.qa.ejecutar_matriz [--matriz matriz_pruebas]
                              [--url http://127.0.0.1:8000]
                              [--escribir]
"""

import hashlib
import importlib
import json
import sys
import time
from datetime import date
from pathlib import Path

CLASIFICACIONES = ("defecto", "expectativa", "limitacion", "entorno")


def cargar(nombre="matriz_pruebas"):
    """Importa el módulo que define MATRIZ."""
    modulo = "scripts.qa.matriz_pruebas" if nombre == "matriz_pruebas" else nombre
    return importlib.import_module(modulo).MATRIZ


def registro_de(nombre):
    return Path("docs") / f"{nombre}.md"


def abrir_cliente(url=None):
    """Devuelve un cliente con .request(), en memoria o por red."""
    if url:
        import httpx2

        return httpx2.Client(base_url=url, timeout=10)
    from fastapi.testclient import TestClient

    from servicio.main import app

    return TestClient(app)


def motivos_de_falla(esperado, respuesta):
    """Devuelve por qué no se cumple lo esperado (vacía: cumple)."""
    motivos = []
    if respuesta.status_code != esperado["estado"]:
        motivos.append(
            f"estado {respuesta.status_code}, se esperaba {esperado['estado']}"
        )
    for texto in esperado.get("contiene", []):
        if texto not in respuesta.text:
            motivos.append(f"falta {texto!r}")
    for texto in esperado.get("no_contiene", []):
        if texto in respuesta.text:
            motivos.append(f"no debia aparecer {texto!r}")
    if "fuentes" in esperado:
        try:
            fuentes = respuesta.json().get("fuentes")
        except ValueError:
            fuentes = None
        if fuentes != esperado["fuentes"]:
            motivos.append(f"fuentes {fuentes}, se esperaba {esperado['fuentes']}")
    return motivos


def ejecutar(cliente, matriz):
    """Ejecuta cada escenario y devuelve su resultado."""
    resultados = []
    for escenario in matriz:
        peticion = escenario["peticion"]
        inicio = time.perf_counter()
        try:
            respuesta = cliente.request(
                peticion["metodo"],
                peticion["ruta"],
                json=peticion.get("json"),
            )
            motivos = motivos_de_falla(escenario["esperado"], respuesta)
            estado = respuesta.status_code
        except Exception as error:
            motivos = [f"sin respuesta: {type(error).__name__}"]
            estado = 0
        ms = round((time.perf_counter() - inicio) * 1000)
        resultados.append(
            {
                "id": escenario["id"],
                "tipo": escenario["tipo"],
                "estado": estado,
                "ms": ms,
                "resultado": "PASA" if not motivos else "FALLA",
                "motivos": motivos,
                "hallazgo": escenario.get("hallazgo"),
            }
        )
    return resultados


def huella(matriz):
    """Identifica la matriz: cambia si cambia cualquier escenario."""
    texto = json.dumps(matriz, sort_keys=True, ensure_ascii=True)
    return hashlib.sha256(texto.encode()).hexdigest()[:12]


def resumen(resultados):
    pasan = sum(1 for resultado in resultados if resultado["resultado"] == "PASA")
    return pasan, len(resultados)


def imprimir(resultados):
    for resultado in resultados:
        print(
            f"{resultado['resultado']:5} {resultado['id']} "
            f"{resultado['tipo']:8} {resultado['estado']:3} "
            f"{resultado['ms']:4} ms"
        )
        for motivo in resultado["motivos"]:
            print(f"      -> {motivo}")
    pasan, total = resumen(resultados)
    print(f"\nEscenarios: {pasan} de {total} cumplidos")


def describir_peticion(peticion):
    cuerpo = ""
    if "json" in peticion:
        cuerpo = " " + json.dumps(peticion["json"], ensure_ascii=False)
    texto = f"{peticion['metodo']} {peticion['ruta']}{cuerpo}"
    return texto if len(texto) <= 60 else texto[:57] + "..."


def describir_esperado(esperado):
    partes = [str(esperado["estado"])]
    for texto in esperado.get("contiene", []):
        partes.append(f"contiene {texto!r}")
    if "fuentes" in esperado:
        partes.append(f"fuentes {esperado['fuentes']}")
    return "; ".join(partes)


def escribir_registro(resultados, matriz, ruta):
    pasan, total = resumen(resultados)
    por_id = {escenario["id"]: escenario for escenario in matriz}
    lineas = [
        "# Matriz de Pruebas",
        "",
        f"Fecha: {date.today().isoformat()}",
        f"Huella de la matriz: {huella(matriz)}",
        f"Escenarios: {pasan} de {total} cumplidos",
        "",
        "| ID | Tipo | Escenario | Peticion | Esperado | Cubre "
        "| Resultado | Hallazgo |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for resultado in resultados:
        escenario = por_id[resultado["id"]]
        hallazgo = ""
        if resultado["hallazgo"]:
            hallazgo = (
                f"{resultado['hallazgo']['clasificacion']}: "
                f"{resultado['hallazgo']['decision']}"
            )
        lineas.append(
            f"| {resultado['id']} | {resultado['tipo']} "
            f"| {escenario['escenario']} "
            f"| `{describir_peticion(escenario['peticion'])}` "
            f"| {describir_esperado(escenario['esperado'])} "
            f"| {', '.join(escenario['cubre'])} "
            f"| {resultado['resultado']} | {hallazgo} |"
        )
    ruta.parent.mkdir(exist_ok=True)
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def valor(argumentos, opcion, por_omision=None):
    if opcion in argumentos:
        return argumentos[argumentos.index(opcion) + 1]
    return por_omision


def main(argumentos):
    nombre = valor(argumentos, "--matriz", "matriz_pruebas")
    matriz = cargar(nombre)
    cliente = abrir_cliente(valor(argumentos, "--url"))
    resultados = ejecutar(cliente, matriz)
    imprimir(resultados)
    if "--escribir" in argumentos:
        ruta = registro_de(nombre)
        escribir_registro(resultados, matriz, ruta)
        print(f"Registro escrito en {ruta}")
    pasan, total = resumen(resultados)
    return 0 if pasan == total else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
