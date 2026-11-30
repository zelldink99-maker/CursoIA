"""Genera la evidencia HTTP de la actividad core del Bloque 36."""

import argparse
import json
from datetime import date
from pathlib import Path

import httpx2

if __package__:
    from .casos import CASOS, ejecutar_caso
else:
    from casos import CASOS, ejecutar_caso

RUTA = Path("docs/registro_pruebas.md")
ESTADOS_OBLIGATORIOS = (404, 405, 422)


def verificar_cobertura(casos):
    errores = []
    validos = [caso for caso in casos if caso["id"].startswith("V-")]
    invalidos = [caso for caso in casos if caso["id"].startswith("I-")]
    if len(validos) < 3:
        errores.append(f"hay {len(validos)} casos válidos y se piden 3")
    if len(invalidos) < 5:
        errores.append(f"hay {len(invalidos)} casos inválidos y se piden 5")
    estados = {caso["estado"] for caso in invalidos}
    for estado in ESTADOS_OBLIGATORIOS:
        if estado not in estados:
            errores.append(f"ningún caso inválido espera el estado {estado}")
    return errores


def celda(valor):
    return " ".join(str(valor).splitlines()).replace("|", "&#124;")


def describir(caso):
    cuerpo = caso.get("contenido", "")
    if "json" in caso:
        cuerpo = json.dumps(caso["json"], ensure_ascii=False)
    if len(cuerpo) > 40:
        cuerpo = cuerpo[:40] + "..."
    return f"{caso['metodo']} {caso['ruta']} {cuerpo}".rstrip()


def registrar(base_url, ruta):
    resultados = []
    with httpx2.Client(base_url=base_url, timeout=10) as cliente:
        for caso in CASOS:
            ok, estado, _ = ejecutar_caso(cliente, caso)
            resultados.append((caso, ok, estado))

    cumplidos = sum(ok for _, ok, _ in resultados)
    lineas = [
        "# Registro de pruebas de la API",
        f"Fecha: {date.today()}",
        f"Servicio probado: {base_url} (cliente: httpx2)",
        f"Resultado: {cumplidos} de {len(resultados)} casos cumplidos",
        "",
        "| Caso | Descripción | Petición | Esperado | Obtenido | Resultado |",
        "|----|------|-------|----------|----------|--------|",
    ]
    for caso, ok, estado in resultados:
        campos = (
            caso["id"], caso["descripcion"], describir(caso),
            caso["estado"], estado, "PASA" if ok else "FALLA",
        )
        lineas.append("| " + " | ".join(map(celda, campos)) + " |")

    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return cumplidos, len(resultados)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base_url", nargs="?", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    errores = verificar_cobertura(CASOS)
    for error in errores:
        print(f"ERROR: {error}")
    if errores:
        return 1

    ruta = Path(__file__).resolve().parents[1] / RUTA
    try:
        cumplidos, total = registrar(args.base_url, ruta)
    except httpx2.ConnectError:
        print(f"No se pudo conectar a {args.base_url}. Arranca el servicio.")
        return 1
    except (httpx2.RequestError, httpx2.InvalidURL, OSError) as error:
        print(f"No se pudo generar el registro: {error}")
        return 1

    print(f"Registro escrito en {RUTA.as_posix()}: {cumplidos} de {total} casos")
    return 0 if cumplidos == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
