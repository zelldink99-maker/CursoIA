"""Muestra un resumen o genera docs/prueba_transferencia.md."""

import argparse
import hashlib
import json
from pathlib import Path

from scripts.documentacion import transferencia as t

RAIZ = Path(__file__).resolve().parents[2]
REGISTRO = RAIZ / "docs" / "prueba_transferencia.md"


def huella():
    datos = {
        "lector": t.LECTOR, "meta": t.META, "causas": t.CAUSAS,
        "estados": t.ESTADOS, "tareas": t.TAREAS, "preparacion": t.PREPARACION,
        "pasadas": t.PASADAS, "observaciones": t.OBSERVACIONES,
    }
    texto = json.dumps(datos, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:12]


def cumple(pasada):
    return (
        pasada["llego_a_respuesta"]
        and pasada["minutos"] <= t.META["minutos"]
        and pasada["preguntas_al_autor"] <= t.META["preguntas"]
    )


def resumen():
    lineas = []
    for pasada in t.PASADAS:
        resultado = "cumple la meta" if cumple(pasada) else "no cumple"
        lineas.append(f"Pasada {pasada['numero']}. {pasada['minutos']} min, "
                      f"{pasada['preguntas_al_autor']} preguntas, {resultado}.")
    if not lineas:
        lineas.append("Pendiente la primera sesión con un compañero.")
    estados = [observacion["estado"] for observacion in t.OBSERVACIONES]
    lineas.append(f"{len(estados)} observaciones, {estados.count('resuelta')} resueltas "
                  f"y {estados.count('declarada')} declaradas.")
    return lineas


def fila(*celdas):
    return "| " + " | ".join(str(celda).replace("|", r"\|").replace("\n", "<br>") for celda in celdas) + " |"


def documento():
    lineas = [
        "# Prueba de transferencia", "",
        f"**Lector:** {t.LECTOR or 'Pendiente de confirmar'}.", "",
        f"**Meta:** Llegar a la primera respuesta en {t.META['minutos']} minutos o menos "
        f"con un máximo de {t.META['preguntas']} preguntas al autor.", "",
        f"Huella del registro: {huella()}", "",
        "## Antes de la sesión", "",
        "Comprueba que `git status --short` esté vacío, ejecuta `python -m scripts.documentacion.generar_api_md --comprobar` "
        "y `python -m scripts.entrega.probar_en_frio`, y comparte el commit probado con una persona nueva en el proyecto.", "",
        "La persona usa el [README](../README.md) y la [referencia de la API](api.md). "
        "Cronometra desde el inicio de la clonación. Observa en silencio. Si pasan dos minutos "
        "sin avance, registra lo ocurrido y deja que pregunte. Anota una observación por cada pregunta al autor. "
        "Registra el tiempo de la primera respuesta y continúa con las cinco tareas.", "",
        "| Tarea | Criterio de finalización |", "|---|---|",
    ]
    lineas.extend(fila(f"{n}. {tarea}", criterio) for n, (tarea, criterio) in enumerate(t.TAREAS, 1))
    lineas += [
        "", "Clasifica lo observado como documentación, entorno, expectativa o producto. "
        "Comprueba las correcciones en los archivos y vincula los hallazgos de producto a una limitación. "
        "Repite la sesión con los documentos actualizados, idealmente con otra persona.", "",
        "## Preparación técnica", "",
        "| Revisión | Evidencia en el proyecto |", "|---|---|",
    ]
    lineas.extend(fila(nombre, f"[{archivo}](../{archivo}) · {frase}") for nombre, archivo, frase in t.PREPARACION)
    lineas += ["", "## Pasadas", ""]
    if t.PASADAS:
        lineas += [
            "| Pasada | Lector | Commit | Minutos | Preguntas | Llegó a una respuesta | Tareas completadas | Meta |",
            "|---|---|---|---|---|---|---|---|",
        ]
        for p in t.PASADAS:
            lineas.append(fila(p["numero"], p.get("lector", t.LECTOR), p.get("commit", "—"),
                                p["minutos"], p["preguntas_al_autor"], "Sí" if p["llego_a_respuesta"] else "No",
                                p.get("tareas_completadas", "—"), "Cumple" if cumple(p) else "No cumple"))
    else:
        lineas.append("Pendiente la primera sesión con un compañero.")
    lineas += ["", "## Observaciones", ""]
    if t.OBSERVACIONES:
        lineas += ["| ID | Pasada | Momento | Qué pasó | Preguntó | Causa | Arreglo | Evidencia | Estado |",
                   "|---|---|---|---|---|---|---|---|---|"]
        for o in t.OBSERVACIONES:
            archivo, frase = o.get("verificacion", ("", ""))
            evidencia = f"[{archivo}](../{archivo}) · {frase}" if archivo else o.get("ref", "—")
            lineas.append(fila(o["id"], o["pasada"], o["momento"], o["que_paso"],
                                "Sí" if o["pregunto"] else "No", o["causa"], o["arreglo"], evidencia, o["estado"]))
    else:
        lineas.append("Las observaciones se registrarán durante la sesión.")
    return "\n".join(lineas) + "\n"


def main(argumentos=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--escribir", action="store_true", help="Regenera el registro Markdown.")
    opciones = parser.parse_args(argumentos)
    print("\n".join(resumen()))
    if opciones.escribir:
        REGISTRO.write_text(documento(), encoding="utf-8")
        print("Registro escrito en docs/prueba_transferencia.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
