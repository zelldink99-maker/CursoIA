"""Ejecuta cada etapa del asistente de soporte y muestra su forma."""

import sys

from servicio import cadena
from servicio.contratos import ContratoIncumplido


def forma(valor):
    if isinstance(valor, list):
        claves = sorted({
            clave if clave in ("fuente", "texto", "contenido") else "<campo>"
            for elemento in valor
            if isinstance(elemento, dict)
            for clave in elemento
        })
        return f"lista de {len(valor)} elemento(s), claves {claves}"
    return type(valor).__name__


def paso(nombre, funcion, *args):
    try:
        resultado = funcion(*args)
    except Exception as error:
        detalle = type(error).__name__
        if isinstance(error, ContratoIncumplido):
            detalle = str(error)
        elif isinstance(error, KeyError) and error.args == ("texto",):
            detalle = "KeyError: falta la clave 'texto'"
        print(f"FALLA {nombre} -> {detalle}")
        raise SystemExit(1) from None
    print(f"ok {nombre} -> {forma(resultado)}")
    return resultado


def main(pregunta):
    modelo = cadena.ModeloSimulado()
    fragmentos = paso("recuperar", cadena.recuperar, pregunta)
    prompt = paso("construir_prompt", cadena.construir_prompt, pregunta, fragmentos)
    texto = paso("generar", modelo.generar, prompt)
    paso("empaquetar", cadena.empaquetar, texto, fragmentos)


if __name__ == "__main__":
    main(" ".join(sys.argv[1:]) or "¿Cuál es el plazo para devolver?")
