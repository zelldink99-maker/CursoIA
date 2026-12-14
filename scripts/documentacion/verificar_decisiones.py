"""Cruza decisiones y limitaciones con el README, las fuentes y los riesgos."""

import re
import textwrap
from importlib.util import find_spec
from pathlib import Path

from scripts.qa import riesgos
from scripts.documentacion import transferencia
from scripts.qa.alucinaciones import SONDAS
from scripts.qa.ataques import ATAQUES
from scripts.qa.ejecutar_matriz import cargar
from servicio.cadena import LIMITACIONES_RECUPERACION
from ventas_etl.ayuda import CASO_SIN_EVIDENCIA

RAIZ = Path(__file__).resolve().parents[2]
DECISIONES = RAIZ / "docs" / "decisiones.md"
LIMITACIONES = RAIZ / "docs" / "limitaciones.md"
README = RAIZ / "README.md"
CAMPOS = ("Estado", "Contexto", "Decisión", "Alternativas descartadas", "Costo")
COLUMNAS = ("que", "origen", "riesgo", "efecto", "decision")
ID_D = re.compile(r"(?<![\w-])D-\d{2}(?![\w-])")
ID_L = re.compile(r"(?<![\w-])LIM-\d{2}(?![\w-])")
ORIGEN = re.compile(r"[a-z_]+:[\w-]+")
MIN_TEXTO = 30


def leer_decisiones():
    partes = re.split(r"^## (D-\d{2})[ \t]+[^\n]+$", DECISIONES.read_text(encoding="utf-8"), flags=re.M)
    decisiones = {}
    for identificador, bloque in zip(partes[1::2], partes[2::2]):
        if identificador in decisiones:
            raise ValueError(f"decisión repetida: {identificador}")
        campos = {}
        actual = None
        for linea in bloque.splitlines():
            campo = re.match(r"^- \*\*(.+?):\*\*\s*(.*)$", linea)
            if campo:
                actual, valor = campo.groups()
                if actual in campos:
                    raise ValueError(f"{identificador}: campo repetido {actual}")
                campos[actual] = valor.strip()
            elif actual and linea.startswith("  ") and linea.strip():
                campos[actual] += " " + linea.strip()
            else:
                actual = None
        decisiones[identificador] = campos
    return decisiones


def leer_limitaciones():
    filas = {}
    for linea in LIMITACIONES.read_text(encoding="utf-8").splitlines():
        if not linea.startswith("|"):
            continue
        celdas = [celda.strip().replace(r"\|", "|") for celda in re.split(r"(?<!\\)\|", linea.strip("|"))]
        identificador = celdas[0]
        if not ID_L.fullmatch(identificador):
            if identificador.startswith("LIM-"):
                raise ValueError(f"identificador de limitación inválido: {identificador}")
            continue
        if identificador in filas or len(celdas) != len(COLUMNAS) + 1:
            raise ValueError(f"{identificador}: fila repetida o con columnas incompletas")
        filas[identificador] = dict(zip(COLUMNAS, celdas[1:]))
    return filas


def declaradas():
    origenes = {
        f"ataques:{a['id']}" for a in ATAQUES
        if a.get("hallazgo", {}).get("clasificacion") == "limitacion"
    }
    origenes.update(f"alucinaciones:{s['id']}" for s in SONDAS if "decision" in s)
    origenes.update(f"limitacion:{caso}" for caso in LIMITACIONES_RECUPERACION)
    if CASO_SIN_EVIDENCIA:
        origenes.add("ventas_etl:ayuda_lexica")
    for nombre in ("matriz_pruebas", "matriz_modelo"):
        if nombre == "matriz_pruebas" or find_spec(nombre) is not None:
            origenes.update(
                f"{nombre}:{e['id']}" for e in cargar(nombre)
                if e.get("hallazgo", {}).get("clasificacion") == "limitacion"
            )
    origenes.update(f"transferencia:{o['id']}" for o in transferencia.OBSERVACIONES if o["causa"] == "producto")
    return origenes


def resultado(problemas, mensaje):
    return not problemas, ". ".join(problemas) if problemas else mensaje


def decisiones_completas(decisiones):
    problemas = []
    if len(decisiones) < 5:
        problemas.append(f"hay {len(decisiones)} decisiones, se requieren al menos cinco")
    for identificador, campos in decisiones.items():
        faltan = [campo for campo in CAMPOS if not campos.get(campo, "").strip()]
        if faltan:
            problemas.append(f"{identificador}: faltan {', '.join(faltan)}")
        if campos.get("Estado") not in {"vigente", "reemplazada"}:
            problemas.append(f"{identificador}: estado inválido")
    return resultado(problemas, f"{len(decisiones)} decisiones con sus cinco campos")


def costos_reales(decisiones):
    problemas = [
        f"{identificador}: {campo} insuficiente"
        for identificador, campos in decisiones.items()
        for campo in ("Alternativas descartadas", "Costo")
        if len(campos.get(campo, "").strip()) < MIN_TEXTO
        or re.match(r"^(?:ningun[oa]|sin costo|n/a)\b", campos[campo].strip(), flags=re.I)
    ]
    return resultado(problemas, "cada decisión explica lo que descartó y su costo")


def readme_cita(decisiones):
    texto = README.read_text(encoding="utf-8")
    citadas = set(ID_D.findall(texto))
    vigentes = {identificador for identificador, campos in decisiones.items() if campos.get("Estado") == "vigente"}
    problemas = [f"el README no cita {identificador}" for identificador in sorted(vigentes - citadas)]
    problemas.extend(f"el README cita una decisión inexistente: {i}" for i in sorted(citadas - decisiones.keys()))
    for ruta in ("docs/decisiones.md", "docs/limitaciones.md"):
        if f"]({ruta})" not in texto:
            problemas.append(f"el README no enlaza {ruta}")
    return resultado(problemas, f"el README cita {len(citadas)} decisiones y enlaza los dos documentos")


def origenes_de(fila):
    return {origen.strip() for origen in fila.get("origen", "").split(",")}


def limitaciones_completas(filas):
    en_codigo = declaradas()
    registradas = {origen for fila in filas.values() for origen in origenes_de(fila)}
    problemas = [f"{origen} se declara y no se registra" for origen in sorted(en_codigo - registradas)]
    problemas.extend(f"{origen} se registra y no se declara" for origen in sorted(registradas - en_codigo))
    return resultado(problemas, f"{len(en_codigo)} orígenes declarados en {len(filas)} limitaciones")


def limitaciones_utiles(filas):
    por_id = {r["id"]: r for r in riesgos.RIESGOS}
    problemas = []
    for identificador, fila in filas.items():
        if not fila.get("que", "").strip():
            problemas.append(f"{identificador}: falta la descripción")
        for campo in ("efecto", "decision"):
            if len(fila.get(campo, "").strip()) < MIN_TEXTO:
                problemas.append(f"{identificador}: {campo} insuficiente")
        id_riesgo = fila.get("riesgo")
        riesgo = por_id.get(id_riesgo)
        if riesgo is None:
            problemas.append(f"{identificador}: el riesgo {id_riesgo} no existe")
            continue
        if riesgo["estado"] not in {"parcial", "aceptada"}:
            problemas.append(f"{identificador}: {id_riesgo} tiene estado {riesgo['estado']}")
        for origen in sorted(origenes_de(fila)):
            if not ORIGEN.fullmatch(origen):
                problemas.append(f"{identificador}: origen inválido {origen!r}")
                continue
            corto = origen.split(":", 1)[1]
            if corto not in riesgo.get("limites", []):
                problemas.append(f"{identificador}: {id_riesgo} no lista {corto}")
    return resultado(problemas, "cada limitación explica su efecto y apunta a un riesgo que cubre sus orígenes")


def readme_limitaciones(filas):
    citadas = set(ID_L.findall(README.read_text(encoding="utf-8")))
    problemas = [f"el README no cita {i}" for i in sorted(filas.keys() - citadas)]
    problemas.extend(f"el README cita una limitación inexistente: {i}" for i in sorted(citadas - filas.keys()))
    return resultado(problemas, f"el README cita las {len(filas)} limitaciones")


def transferencia_registrada(filas):
    problemas = []
    productos = [o for o in transferencia.OBSERVACIONES if o["causa"] == "producto"]
    for observacion in productos:
        ref = observacion.get("ref")
        if ref not in filas or f"transferencia:{observacion['id']}" not in origenes_de(filas[ref]):
            problemas.append(f"{observacion['id']}: {ref} no registra el origen de la observación")
    return resultado(problemas, f"{len(productos)} hallazgos de producto asociados a su limitación")


def main():
    try:
        decisiones = leer_decisiones()
        filas = leer_limitaciones()
        reglas = (
            ("decisiones", decisiones_completas(decisiones)),
            ("costos reales", costos_reales(decisiones)),
            ("README cita", readme_cita(decisiones)),
            ("limitaciones", limitaciones_completas(filas)),
            ("limitaciones útiles", limitaciones_utiles(filas)),
            ("README las lista", readme_limitaciones(filas)),
            ("transferencia", transferencia_registrada(filas)),
        )
    except (OSError, ValueError) as error:
        print(f"FALLA al leer el registro: {error}")
        return 1
    for numero, (nombre, (ok, evidencia)) in enumerate(reglas, 1):
        linea = f"{'PASA' if ok else 'FALLA':5} DEC-{numero} {nombre} -> {evidencia}"
        print(textwrap.fill(linea, 72, subsequent_indent="      "))
    aprobadas = sum(ok for _, (ok, _) in reglas)
    print(f"\n{aprobadas} de {len(reglas)} comprobaciones cumplidas")
    return int(aprobadas != len(reglas))


if __name__ == "__main__":
    raise SystemExit(main())
