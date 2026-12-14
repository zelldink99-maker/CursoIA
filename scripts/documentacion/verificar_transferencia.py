"""Verifica las seis reglas de la prueba cruzada de transferencia."""

import re
from collections import Counter

from scripts.documentacion import registrar_transferencia as reg
from scripts.documentacion import transferencia as t
from scripts.documentacion.verificar_decisiones import leer_limitaciones


def resultado(problemas, evidencia):
    return not problemas, ". ".join(problemas) if problemas else evidencia


def estructura():
    problemas = []
    numeros = set()
    anterior = 0
    for p in t.PASADAS:
        numero = p.get("numero")
        if type(numero) is not int or numero <= anterior:
            problemas.append("las pasadas deben tener números positivos en orden creciente")
        else:
            numeros.add(numero)
            anterior = numero
        for campo in ("minutos", "preguntas_al_autor"):
            valor = p.get(campo)
            if type(valor) is not int or valor < 0:
                problemas.append(f"pasada {numero}: {campo} debe ser un entero no negativo")
        lector = p.get("lector", t.LECTOR)
        if type(p.get("llego_a_respuesta")) is not bool or not isinstance(lector, str) or not lector.strip():
            problemas.append(f"pasada {numero}: faltan lector o resultado de llegada")

    identificadores = set()
    for o in t.OBSERVACIONES:
        identificador = o.get("id", "?")
        if not isinstance(identificador, str):
            problemas.append("el identificador de la observación debe ser texto")
            continue
        if not re.fullmatch(r"T-\d{2,}", identificador) or identificador in identificadores:
            problemas.append(f"identificador inválido o repetido: {identificador}")
        identificadores.add(identificador)
        pasada = o.get("pasada")
        if type(pasada) is not int or pasada not in numeros or type(o.get("pregunto")) is not bool:
            problemas.append(f"{identificador}: pasada o indicador de pregunta inválido")
        if o.get("causa") not in t.CAUSAS or o.get("estado") not in t.ESTADOS:
            problemas.append(f"{identificador}: causa o estado inválido")
        for campo in ("momento", "que_paso", "arreglo"):
            if not isinstance(o.get(campo), str) or not o[campo].strip():
                problemas.append(f"{identificador}: falta {campo}")
        if "verificacion" in o:
            verificacion = o["verificacion"]
            if not isinstance(verificacion, (tuple, list)) or len(verificacion) != 2 or not all(
                isinstance(parte, str) and parte.strip() for parte in verificacion
            ):
                problemas.append(f"{identificador}: verificación inválida")
    return resultado(problemas, f"{len(t.PASADAS)} pasadas y {len(t.OBSERVACIONES)} observaciones registradas")


def meta_cumplida():
    if not t.PASADAS:
        return False, "pendiente la sesión con un compañero"
    p = t.PASADAS[-1]
    llegada = "llegó a una respuesta" if p["llego_a_respuesta"] else "terminó sin una respuesta"
    return reg.cumple(p), f"pasada {p['numero']}: {llegada} en {p['minutos']} min con {p['preguntas_al_autor']} preguntas"


def preguntas_coherentes():
    contadas = Counter(o["pasada"] for o in t.OBSERVACIONES if o["pregunto"])
    problemas = [
        f"pasada {p['numero']}: dice {p['preguntas_al_autor']} y las observaciones suman {contadas[p['numero']]}"
        for p in t.PASADAS if contadas[p["numero"]] != p["preguntas_al_autor"]
    ]
    return resultado(problemas, "los totales de preguntas coinciden con el registro")


def arreglos_aplicados():
    verificaciones = list(t.PREPARACION)
    problemas = []
    for o in t.OBSERVACIONES:
        if o["causa"] == "producto":
            continue
        if o["estado"] != "resuelta" or not o.get("verificacion"):
            problemas.append(f"{o['id']}: falta una corrección verificable")
        else:
            archivo, frase = o["verificacion"]
            verificaciones.append((o["id"], archivo, frase))
    for etiqueta, archivo, frase in verificaciones:
        try:
            texto = (reg.RAIZ / archivo).read_text(encoding="utf-8")
        except OSError:
            problemas.append(f"{etiqueta}: no se pudo leer {archivo}")
            continue
        if frase not in texto:
            problemas.append(f"{etiqueta}: {archivo} no contiene {frase!r}")
    return resultado(problemas, f"{len(verificaciones)} evidencias encontradas")


def productos_declarados():
    productos = [o for o in t.OBSERVACIONES if o["causa"] == "producto"]
    try:
        limitaciones = leer_limitaciones() if productos else {}
    except (OSError, ValueError) as error:
        return False, f"no se pudo leer el registro de limitaciones: {error}"
    problemas = [
        f"{o['id']}: falta una limitación LIM-xx declarada en docs/limitaciones.md"
        for o in productos
        if o["estado"] != "declarada" or not re.fullmatch(r"LIM-\d{2}", str(o.get("ref", "")))
        or o["ref"] not in limitaciones
    ]
    return resultado(problemas, f"{len(productos)} observaciones de producto con limitación registrada")


def registro_vigente():
    try:
        texto = reg.REGISTRO.read_text(encoding="utf-8")
    except OSError:
        return False, "falta docs/prueba_transferencia.md"
    if texto != reg.documento():
        return False, "registro desactualizado, ejecuta python -m scripts.documentacion.registrar_transferencia --escribir"
    return True, f"registro {reg.huella()}"


def main():
    estructura_valida = estructura()
    reglas = [
        ("TRA-1", "estructura", lambda: estructura_valida),
        ("TRA-2", "meta cumplida", meta_cumplida),
        ("TRA-3", "preguntas", preguntas_coherentes),
        ("TRA-4", "arreglos aplicados", arreglos_aplicados),
        ("TRA-5", "producto declarado", productos_declarados),
        ("TRA-6", "registro vigente", registro_vigente),
    ]
    aprobadas = 0
    for codigo, nombre, comprobar in reglas:
        if codigo == "TRA-1" or estructura_valida[0]:
            ok, evidencia = comprobar()
        else:
            ok, evidencia = False, "corrige primero la estructura"
        aprobadas += ok
        print(f"{'PASA' if ok else 'FALLA':5} {codigo} {nombre} -> {evidencia}")
    print(f"\n{aprobadas} de {len(reglas)} comprobaciones cumplidas")
    return int(aprobadas != len(reglas))


if __name__ == "__main__":
    raise SystemExit(main())
