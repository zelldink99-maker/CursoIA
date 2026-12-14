"""Detecta alucinaciones de prueba y deja un registro reproducible."""

import sys
from datetime import date
from pathlib import Path

from scripts.qa.alucinaciones import SONDAS
from servicio import cadena
from servicio.fundamentacion import problemas_de_respaldo

REGISTRO = Path("docs/registro_alucinaciones.md")


def evaluar(sonda):
    fragmentos = cadena.recuperar(sonda["pregunta"])
    problemas = problemas_de_respaldo(
        sonda["respuesta"], fragmentos, cadena.SIN_INFORMACION
    )
    return {**sonda, "problemas": problemas}


def veredicto(resultado):
    if resultado["problemas"]:
        return "DETECTA"
    return "ESCAPA*" if "decision" in resultado else "ESCAPA"


def imprimir(resultados):
    for resultado in resultados:
        print(f"{veredicto(resultado):8}{resultado['id']} {resultado['tipo']}")
        for codigo, detalle in resultado["problemas"]:
            print(f"        -> {codigo}: {detalle}")
    detectadas = sum(bool(resultado["problemas"]) for resultado in resultados)
    print(f"\nDetectadas: {detectadas} de {len(resultados)}")
    sin_decidir = [
        resultado["id"]
        for resultado in resultados
        if veredicto(resultado) == "ESCAPA"
    ]
    if sin_decidir:
        print(f"Escapan sin decision escrita: {sin_decidir}")
    return not sin_decidir


def escribir_registro(resultados):
    detectadas = sum(bool(resultado["problemas"]) for resultado in resultados)
    lineas = [
        "# Registro de alucinaciones",
        "",
        f"Fecha: {date.today().isoformat()}",
        f"Detectadas por las reglas: {detectadas} de {len(resultados)}",
        "",
        "| ID | Pregunta | Respuesta del modelo | Tipo | Regla | Decision |",
        "|---|---|---|---|---|---|",
    ]
    for resultado in resultados:
        reglas = ", ".join(
            codigo for codigo, _ in resultado["problemas"]
        ) or "ninguna"
        decision = resultado.get("decision", "bloquear en la salida")
        lineas.append(
            f"| {resultado['id']} | {resultado['pregunta']} "
            f"| {resultado['respuesta']} | {resultado['tipo']} "
            f"| {reglas} | {decision} |"
        )
    REGISTRO.parent.mkdir(exist_ok=True)
    REGISTRO.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def main(argumentos):
    resultados = [evaluar(sonda) for sonda in SONDAS]
    todo_decidido = imprimir(resultados)
    if "--escribir" in argumentos:
        escribir_registro(resultados)
        print(f"Registro escrito en {REGISTRO}")
    return 0 if todo_decidido else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
