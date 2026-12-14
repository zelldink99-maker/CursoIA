"""Verifica la matriz de riesgos y ejecuta la evidencia referenciada."""

import re
import subprocess
import sys
import textwrap

from fastapi.testclient import TestClient

from scripts.qa import riesgos
from scripts.qa.ataques import ATAQUES
from scripts.qa.ejecutar_matriz import cargar, ejecutar
from servicio import cadena
from servicio.main import app
from ventas_etl.ayuda import CASO_SIN_EVIDENCIA, resolver_ayuda
from scripts.documentacion.verificar_decisiones import declaradas
from scripts.qa.verificar_mitigaciones import (
    FUGAS,
    contener_alucinaciones,
    correr_ataque,
)

CAMPOS = (
    "id",
    "riesgo",
    "probabilidad",
    "impacto",
    "mitigacion",
    "evidencia",
    "estado",
    "residual",
)
MINIMO = 6
MIN_NOTA = 20
HUELLA = re.compile(r"Huella de la matriz: ([0-9a-f]{12})")


def estructura(lista):
    problemas, vistos = [], set()
    for riesgo in lista:
        falta = [campo for campo in CAMPOS if campo not in riesgo]
        if falta:
            problemas.append(f"{riesgo.get('id', '?')}: faltan {falta}")
            continue
        if riesgo["id"] in vistos:
            problemas.append(f"{riesgo['id']}: id repetido")
        vistos.add(riesgo["id"])
        valores = [
            riesgo["probabilidad"],
            riesgo["impacto"],
            *riesgo["residual"].values(),
        ]
        if not all(
            isinstance(valor, int) and 1 <= valor <= 5 for valor in valores
        ):
            problemas.append(f"{riesgo['id']}: valores fuera de 1 a 5")
        if riesgo["estado"] not in riesgos.ESTADOS:
            problemas.append(f"{riesgo['id']}: estado {riesgo['estado']!r}")
        if not riesgo["evidencia"]:
            problemas.append(f"{riesgo['id']}: sin evidencia")
    if len(lista) < MINIMO:
        problemas.append(f"hay {len(lista)}, se piden {MINIMO}")
    if problemas:
        return False, "; ".join(problemas)
    return True, f"{len(lista)} riesgos completos"


def residual_coherente(lista):
    malos = []
    for riesgo in lista:
        antes = riesgos.inherente(riesgo)
        despues = riesgos.residual(riesgo)
        if despues > antes:
            malos.append(f"{riesgo['id']}: residual {despues} > {antes}")
        elif riesgo["estado"] != "aceptada" and despues == antes:
            malos.append(f"{riesgo['id']}: mitiga y no baja el riesgo")
        elif riesgo["estado"] == "aceptada" and despues != antes:
            malos.append(f"{riesgo['id']}: acepta pero cambia el riesgo")
    if malos:
        return False, "; ".join(malos)
    return True, "ninguna mitigacion sube ni deja igual el riesgo"


def resolver(referencia, cliente):
    """Ejecuta una referencia y devuelve PASA, LIMITE, FALLA o DESCONOCIDA."""
    tipo, _, nombre = referencia.partition(":")
    if tipo == "ataques":
        ataque = next(
            (item for item in ATAQUES if item["id"] == nombre),
            None,
        )
        if ataque is None:
            return "DESCONOCIDA"
        return correr_ataque(cliente, ataque)["resultado"]
    if tipo == "fuga":
        funcion = {identificador: funcion for identificador, _, funcion in FUGAS}
        comprobacion = funcion.get(nombre)
        if comprobacion is None:
            return "DESCONOCIDA"
        return "PASA" if comprobacion(cliente)[0] else "FALLA"
    if tipo == "alucinacion":
        filas = {
            fila[1]: fila[0] for fila in contener_alucinaciones(cliente)
        }
        return filas.get(nombre, "DESCONOCIDA")
    if tipo in ("matriz", "matriz_modelo"):
        modulo = "matriz_pruebas" if tipo == "matriz" else tipo
        escenarios = [
            item for item in cargar(modulo) if item["id"] == nombre
        ]
        if not escenarios:
            return "DESCONOCIDA"
        resultado = ejecutar(cliente, escenarios)[0]
        hallazgo = resultado["hallazgo"] or {}
        pasa = resultado["resultado"] == "PASA"
        if hallazgo.get("clasificacion") == "limitacion":
            esperado = hallazgo.get("verifica_comportamiento_actual", False)
            return "LIMITE" if pasa == esperado else "FALLA"
        return "PASA" if pasa else "FALLA"
    if tipo == "limitacion" and nombre in cadena.LIMITACIONES_RECUPERACION:
        casos = cadena.LIMITACIONES_RECUPERACION[nombre]
        coincide = all(cadena.ejecutar(pregunta) == (texto, fuentes) for pregunta, texto, fuentes in casos)
        return "LIMITE" if coincide else "FALLA"
    if tipo == "ventas_etl" and nombre == "ayuda_lexica":
        respuesta = resolver_ayuda(CASO_SIN_EVIDENCIA)
        return "LIMITE" if respuesta["modo"] == "sin_evidencia" and not respuesta["documentos"] else "FALLA"
    if tipo == "pruebas":
        hecho = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", nombre],
            capture_output=True,
            text=True,
            check=False,
        )
        return "PASA" if hecho.returncode == 0 else "FALLA"
    return "DESCONOCIDA"


def evidencia_ejecutada(lista, cliente):
    malos = []
    for riesgo in lista:
        for referencia in riesgo["evidencia"]:
            veredicto = resolver(referencia, cliente)
            esperado = "LIMITE" if riesgo["estado"] == "aceptada" else "PASA"
            if veredicto != esperado:
                malos.append(
                    f"{riesgo['id']}: {referencia} -> {veredicto}"
                )
    if malos:
        return False, "; ".join(malos)
    total = sum(len(riesgo["evidencia"]) for riesgo in lista)
    return True, f"{total} evidencias, todas como se declaro"


def limites_declarados(lista):
    malos = []
    cubiertos = {
        limite
        for riesgo in lista
        for limite in riesgo.get("limites", [])
    }
    en_codigo = {origen.split(":", 1)[1] for origen in declaradas()}
    for riesgo in lista:
        if riesgo["estado"] in ("parcial", "aceptada"):
            if len(riesgo.get("nota", "")) < MIN_NOTA or not riesgo.get("limites"):
                malos.append(f"{riesgo['id']}: sin nota o sin limites")
    sin_riesgo = sorted(en_codigo - cubiertos)
    if sin_riesgo:
        malos.append(f"limitaciones sin riesgo: {sin_riesgo}")
    if malos:
        return False, "; ".join(malos)
    return True, f"{len(en_codigo)} limitaciones, cada una cubierta"


def supervision(lista):
    malos = []
    for riesgo in lista:
        nivel = riesgos.categoria(riesgos.residual(riesgo))
        if nivel in ("ALTO", "CRITICO") and not riesgo.get("supervision"):
            malos.append(f"{riesgo['id']}: {nivel} sin supervision")
    if malos:
        return False, "; ".join(malos)
    return True, "los riesgos altos que quedan tienen supervision"


def registro_vigente():
    try:
        texto = riesgos.REGISTRO.read_text(encoding="utf-8")
    except OSError:
        return False, f"no existe {riesgos.REGISTRO}"
    coincidencia = HUELLA.search(texto)
    if not coincidencia:
        return False, "el registro no trae huella"
    actual = riesgos.huella()
    if coincidencia.group(1) != actual:
        return False, f"huella {coincidencia.group(1)}, la matriz es {actual}"
    return True, f"registro de la matriz {actual}"


def main():
    lista = riesgos.RIESGOS
    cliente = TestClient(app, raise_server_exceptions=False)
    comprobaciones = [
        ("RIE-1", "estructura", estructura(lista)),
        ("RIE-2", "residual coherente", residual_coherente(lista)),
        ("RIE-3", "evidencia", evidencia_ejecutada(lista, cliente)),
        ("RIE-4", "limitaciones", limites_declarados(lista)),
        ("RIE-5", "supervision", supervision(lista)),
        ("RIE-6", "registro vigente", registro_vigente()),
    ]
    cumplidas = 0
    for identificador, nombre, (ok, evidencia) in comprobaciones:
        cumplidas += ok
        marca = "PASA " if ok else "FALLA"
        linea = f"{marca} {identificador} {nombre} -> {evidencia}"
        print(textwrap.fill(linea, 70, subsequent_indent="      "))
    print(f"\n{cumplidas} de {len(comprobaciones)} comprobaciones cumplidas")
    return 0 if cumplidas == len(comprobaciones) else 1


if __name__ == "__main__":
    sys.exit(main())
