"""Busca valores con apariencia de secreto en el proyecto y en metadatos Docker."""

import argparse
import re
import subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CLAVE_GOOGLE = re.compile(r"AIza[0-9A-Za-z_-]{35}")
NOMBRE_SECRETO = re.compile(r"KEY|TOKEN|SECRET|PASSWORD")
ASIGNACION = re.compile(
    r"""\b(?P<nombre>[A-Z_][A-Z0-9_]*)\s*=\s*(?:"(?P<doble>[^"]*)"|'(?P<simple>[^']*)'|(?P<literal>[^\s"'=]+))"""
)


def valores_sospechosos(linea: str, *, python: bool = False, imagen: bool = False):
    yield from (coincidencia.group() for coincidencia in CLAVE_GOOGLE.finditer(linea))
    for campo in ASIGNACION.finditer(linea):
        nombre = campo["nombre"]
        if not NOMBRE_SECRETO.search(nombre) or (imagen and nombre == "GPG_KEY"):
            continue
        if python and campo["literal"] is not None:
            continue
        valor = campo["doble"] or campo["simple"] or campo["literal"] or ""
        valor = valor.strip()
        if python and valor == "[secreto omitido]":
            continue
        if valor and not valor.startswith(("$", "<", "#")) and not CLAVE_GOOGLE.search(valor):
            yield valor


def comando(*argumentos: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        argumentos, cwd=RAIZ, capture_output=True, text=True,
        encoding="utf-8", errors="replace",
    )


def archivos_limpios() -> tuple[bool, str]:
    listado = comando("git", "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    if listado.returncode:
        return False, "no se pudieron listar los archivos del repositorio"

    hallazgos = []
    for nombre in sorted(set(listado.stdout.split("\0")) - {"", ".env"}):
        ruta = RAIZ / nombre
        if ruta.is_symlink() or not ruta.is_file():
            continue
        contenido = ruta.read_bytes()
        if b"\0" in contenido:
            continue
        for numero, linea in enumerate(contenido.decode("utf-8", errors="replace").splitlines(), 1):
            for valor in valores_sospechosos(linea, python=ruta.suffix == ".py"):
                vista = f"{valor[:3]}***" if len(valor) > 6 else "***"
                hallazgos.append(f"{nombre}:{numero} valor {vista}")
    if hallazgos:
        return False, f"{len(hallazgos)} hallazgos; " + ", ".join(hallazgos[:3])
    return True, "ningun valor con apariencia de secreto"


def env_ignorado() -> tuple[bool, str]:
    estado = comando("git", "check-ignore", "-q", ".env").returncode
    return estado == 0, ".env ignorado" if estado == 0 else "git no confirma que .env este ignorado"


def env_no_versionado() -> tuple[bool, str]:
    resultado = comando("git", "ls-files", "--", ".env")
    if resultado.returncode:
        return False, "no se pudo consultar el indice de git"
    if resultado.stdout:
        return False, "git sigue el archivo .env"
    return True, "git no sigue el archivo .env"


def ejemplo_sin_valores() -> tuple[bool, str]:
    ruta = RAIZ / ".env.example"
    if not ruta.is_file():
        return False, "falta .env.example"
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        if CLAVE_GOOGLE.search(linea):
            return False, ".env.example contiene un valor con formato de clave"
        nombre, separador, valor = linea.strip().removeprefix("export ").partition("=")
        nombre = nombre.strip()
        if (separador and re.fullmatch(r"[A-Z_][A-Z0-9_]*", nombre)
                and NOMBRE_SECRETO.search(nombre) and valor.strip() not in ("", '""', "''")):
            return False, f".env.example contiene un valor para {nombre}"
    return True, ".env.example tiene los secretos vacios"


def imagen_limpia(imagen: str) -> tuple[bool, str]:
    entorno = comando(
        "docker", "image", "inspect", "--format",
        "{{range .Config.Env}}{{println .}}{{end}}", "--", imagen,
    )
    if entorno.returncode:
        return False, "Docker no pudo inspeccionar la imagen"
    historial = comando("docker", "history", "--no-trunc", "--format", "{{.CreatedBy}}", "--", imagen)
    if historial.returncode:
        return False, "Docker no pudo consultar el historial"
    cantidad = sum(
        1 for linea in (entorno.stdout + "\n" + historial.stdout).splitlines()
        for _ in valores_sospechosos(linea, imagen=True)
    )
    if cantidad:
        return False, f"{cantidad} valores sospechosos en los metadatos de la imagen"
    return True, "sin valores sospechosos en el entorno ni el historial de la imagen"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("imagen", nargs="?", help="etiqueta de una imagen local")
    argumentos = parser.parse_args()
    comprobaciones = [
        ("SEC-1", "archivos sin secretos", archivos_limpios),
        ("SEC-2", ".env ignorado por git", env_ignorado),
        ("SEC-3", ".env fuera del indice", env_no_versionado),
        ("SEC-4", ".env.example sin secretos", ejemplo_sin_valores),
    ]
    if argumentos.imagen:
        comprobaciones.append(("SEC-5", "imagen sin secretos", lambda: imagen_limpia(argumentos.imagen)))

    cumplidas = 0
    for codigo, descripcion, prueba in comprobaciones:
        try:
            ok, evidencia = prueba()
        except (OSError, UnicodeError):
            ok, evidencia = False, "no se pudieron leer los archivos o ejecutar el comando"
        print(f"{'PASA' if ok else 'FALLA':5} {codigo} {descripcion} -> {evidencia}")
        cumplidas += int(ok)
    if not argumentos.imagen:
        print("OMITE SEC-5 imagen sin secretos -> indica una etiqueta para revisarla")
    print(f"\n{cumplidas} de {len(comprobaciones)} comprobaciones cumplidas")
    return 0 if cumplidas == len(comprobaciones) else 1


if __name__ == "__main__":
    raise SystemExit(main())
