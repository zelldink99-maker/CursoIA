"""Verifica la evidencia de ejecución completa sin levantar los servicios."""

# Registro de la ejecucion completa de la solucion

import re
import subprocess
import sys

from scripts.qa.escenarios import ESCENARIOS
from scripts.qa.registrar_ejecucion import FIN, INICIO, REGISTRO, con_forma_de_secreto

SECCIONES = ("Qué se observó", "Qué no se probó", "Siguiente paso")
COMMIT = re.compile(r"^\| Commit del código \| ([0-9a-f]{7,64}) \(([^)]*)\) \|$", re.M)
CIFRA = re.compile(r"^[-*] Escenarios: (\d+) de (\d+) cumplidos", re.M)
PRUEBAS = re.compile(r"^[-*] Pruebas automáticas: (\d+) pasan, (\d+) fallan", re.M)
FILA = re.compile(r"^\| (E-\d+) \| [^|\n]+ \| ([^\n]+) \|$", re.M)


def zona(texto):
    return texto.partition(INICIO)[2].partition(FIN)[0]


def seccion(texto, titulo):
    manual = texto.partition(FIN)[2]
    patron = rf"^## {re.escape(titulo)}\n(.*?)(?=^## |\Z)"
    coincidencia = re.search(patron, manual, re.M | re.S)
    return coincidencia[1].strip() if coincidencia else None


def git(*args):
    resultado = subprocess.run(
        ["git", *args], capture_output=True, encoding="utf-8", check=True
    )
    return resultado.stdout.strip()


def estructura(texto):
    if texto.count(INICIO) != 1 or texto.count(FIN) != 1 or not zona(texto).strip():
        return False, "faltan marcas AUTO válidas o la zona automática está vacía"
    if texto.index(INICIO) > texto.index(FIN):
        return False, "las marcas AUTO están desordenadas"
    faltan = [titulo for titulo in SECCIONES if seccion(texto, titulo) is None]
    if faltan:
        return False, f"faltan las secciones manuales {faltan}"
    return True, "zona automática y tres secciones manuales"


def manual_completo(texto):
    problemas = []
    for titulo in SECCIONES:
        cuerpo = seccion(texto, titulo) or ""
        if "[COMPLETAR]" in cuerpo:
            problemas.append(f"'{titulo}' sigue sin completar")
        elif len(cuerpo) < 40:
            problemas.append(f"'{titulo}' tiene menos de 40 caracteres")
    if problemas:
        return False, ". ".join(problemas)
    return True, "las tres secciones están escritas"


def commit_vigente(texto):
    coincidencia = COMMIT.search(zona(texto))
    if not coincidencia:
        return False, "el registro no trae un commit del código"
    commit, estado = coincidencia.groups()
    if estado != "sin cambios":
        return False, f"se ejecutó {estado}"
    try:
        git("rev-parse", "--verify", f"{commit}^{{commit}}")
    except subprocess.CalledProcessError:
        return False, f"el commit {commit} no existe en este repositorio"

    alcance = (".", ":(exclude)docs/**")
    cambios = {
        *git("diff", "--name-only", "--no-renames", commit, "HEAD", "--", *alcance).splitlines(),
        *git("diff", "--cached", "--name-only", "--no-renames", "--", *alcance).splitlines(),
        *git("diff", "--name-only", "--no-renames", "--", *alcance).splitlines(),
        *git("ls-files", "--others", "--exclude-standard", "--", *alcance).splitlines(),
    }
    if cambios:
        return False, f"el código cambió después de {commit}: {sorted(cambios)[:3]}"
    return True, f"{commit} sigue siendo el código actual"


def cifras_coherentes(texto):
    datos = zona(texto)
    cifra, pruebas = CIFRA.search(datos), PRUEBAS.search(datos)
    if not cifra or not pruebas:
        return False, "faltan las cifras de escenarios o de pruebas"
    cumplidos, total = map(int, cifra.groups())
    filas = FILA.findall(datos)
    ids = [ident for ident, _ in filas]
    esperados = {escenario["id"] for escenario in ESCENARIOS}
    pasan = sum(resultado.strip() == "pasa" for _, resultado in filas)
    if total != len(ESCENARIOS) or set(ids) != esperados or len(ids) != total:
        return False, "la tabla debe incluir cada escenario de scripts/qa/escenarios.py una sola vez"
    if pasan != cumplidos:
        return False, f"la tabla suma {pasan} de {total} y la cifra dice {cumplidos} de {total}"
    aprobadas, fallidas = map(int, pruebas.groups())
    if not aprobadas or fallidas:
        return False, f"las pruebas registran {aprobadas} aprobadas y {fallidas} fallidas"
    return True, f"{cumplidos} de {total} escenarios y {aprobadas} pruebas aprobadas"


def respaldos_declarados(texto):
    componentes = re.findall(r"^\| ([^|\n]+) \| respaldo \|", zona(texto), re.M)
    if not componentes:
        return True, "no se usó ningún respaldo"
    limites = (seccion(texto, "Qué no se probó") or "").casefold()
    for componente in componentes:
        nombre = componente.strip()
        if not re.search(r"\brespaldo\b", limites) or not re.search(
            rf"(?<!\w){re.escape(nombre.casefold())}(?!\w)", limites
        ):
            return False, f"«Qué no se probó» debe nombrar «{nombre}» y «respaldo»"
    return True, f"respaldo declarado para {', '.join(componentes)}"


def sin_secretos(texto):
    if con_forma_de_secreto(texto):
        return False, "el registro tiene forma de secreto"
    if git("ls-files", "--", ".env"):
        return False, ".env está versionado"
    return True, "sin valores con forma de secreto y .env sin versionar"


COMPROBACIONES = [
    ("REG-1", "estructura del registro", estructura),
    ("REG-2", "secciones manuales escritas", manual_completo),
    ("REG-3", "commit vigente", commit_vigente),
    ("REG-4", "cifras coherentes con la tabla", cifras_coherentes),
    ("REG-5", "respaldos declarados", respaldos_declarados),
    ("REG-6", "sin secretos", sin_secretos),
]


def ejecutar():
    if not REGISTRO.is_file():
        print(f"FALLA REG-1 no existe {REGISTRO}")
        return False
    texto = REGISTRO.read_text(encoding="utf-8")
    cumplidas = 0
    for ident, descripcion, comprobar in COMPROBACIONES:
        try:
            ok, evidencia = comprobar(texto)
        except (OSError, subprocess.CalledProcessError):
            ok, evidencia = False, "no se pudo consultar el repositorio"
        estado = "PASA " if ok else "FALLA"
        print(f"{estado} {ident} {descripcion} -> {evidencia}")
        cumplidas += ok
    total = len(COMPROBACIONES)
    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
    return cumplidas == total


if __name__ == "__main__":
    sys.exit(0 if ejecutar() else 1)
