"""Comprueba las reglas de seguridad y construcción del Dockerfile del proyecto."""

import re
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
SECRETOS = re.compile(r"KEY|TOKEN|SECRET|PASSWORD", re.IGNORECASE)

Instruccion = tuple[str, str]


def _leer(ruta: Path) -> str | None:
    try:
        return ruta.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None


def _instrucciones(texto: str) -> list[Instruccion]:
    unido = texto.replace("\\\r\n", " ").replace("\\\n", " ")
    resultado = []
    for linea in unido.splitlines():
        partes = linea.strip().split(maxsplit=1)
        if partes and not partes[0].startswith("#"):
            resto = partes[1].strip() if len(partes) == 2 else ""
            resultado.append((partes[0].upper(), resto))
    return resultado


def _base_fija(instrucciones: list[Instruccion]) -> tuple[bool, str]:
    imagenes = [resto.split()[0] for nombre, resto in instrucciones if nombre == "FROM"]
    if not imagenes:
        return False, "no hay instruccion FROM"
    imagen = imagenes[0]
    etiqueta = imagen.partition(":")[2].partition("@")[0]
    if not etiqueta or etiqueta.casefold() == "latest":
        return False, f"{imagen} no fija una version"
    return True, f"imagen base {imagen}"


def _dependencias_antes(instrucciones: list[Instruccion]) -> tuple[bool, str]:
    copia_requisitos = None
    instalacion = None
    copias_codigo = []
    for indice, (nombre, resto) in enumerate(instrucciones):
        if nombre == "COPY":
            partes = resto.split()
            while partes and partes[0].startswith("--"):
                partes.pop(0)
            origenes = partes[:-1]
            if any(origen in (".", "./") for origen in origenes):
                return False, "COPY de la raiz: copia solo las carpetas necesarias"
            es_requisitos = any(
                "requirements" in parte.casefold() for parte in origenes
            )
            if es_requisitos and copia_requisitos is None:
                copia_requisitos = indice
            elif not es_requisitos:
                copias_codigo.append(indice)
        elif nombre == "RUN" and re.search(r"\bpip(?:3)?\s+install\b", resto):
            if instalacion is None:
                instalacion = indice

    if instalacion is None:
        return False, "no hay RUN pip install"
    if copia_requisitos is None or copia_requisitos > instalacion:
        return False, "el archivo de requisitos no se copia antes de pip install"
    if not copias_codigo:
        return False, "no se copia el codigo de la aplicacion"
    if any(indice < instalacion for indice in copias_codigo):
        return False, "se copia el codigo antes de instalar las librerias"
    return True, "requisitos, pip install y despues el codigo"


def _escucha_afuera(instrucciones: list[Instruccion]) -> tuple[bool, str]:
    if any(
        nombre in ("CMD", "ENTRYPOINT") and "0.0.0.0" in resto
        for nombre, resto in instrucciones
    ):
        return True, "el comando escucha en 0.0.0.0"
    return False, "ningun CMD o ENTRYPOINT escucha en 0.0.0.0"


def _usuario_comun(instrucciones: list[Instruccion]) -> tuple[bool, str]:
    usuarios = [resto.split()[0] for nombre, resto in instrucciones if nombre == "USER"]
    if not usuarios:
        return False, "no hay USER: el contenedor puede correr como root"
    if usuarios[-1] in ("root", "0"):
        return False, "el ultimo USER es root"
    return True, f"corre como {usuarios[-1]}"


def _sin_secretos(instrucciones: list[Instruccion]) -> tuple[bool, str]:
    sospechosos = []
    for nombre, resto in instrucciones:
        if nombre not in ("ENV", "ARG"):
            continue
        for declaracion in resto.split():
            clave = declaracion.partition("=")[0]
            if SECRETOS.search(clave):
                sospechosos.append(clave)
    if sospechosos:
        return False, f"nombres de variables sospechosos: {sospechosos}"
    return True, "sin ENV ni ARG con nombres de secretos"


def _ignora_sensible(ruta: Path) -> tuple[bool, str]:
    especifico = ruta.with_name(ruta.name + ".dockerignore")
    texto = _leer(especifico if especifico.is_file() else ruta.parent / ".dockerignore")
    if texto is None:
        return False, "no existe .dockerignore"
    lineas = {linea.strip() for linea in texto.splitlines()}
    faltan = [nombre for nombre in (".env", ".git", ".venv") if nombre not in lineas]
    if faltan:
        return False, f".dockerignore no excluye {faltan}"
    return True, "excluye .env, .git y .venv"


def _con_salud(instrucciones: list[Instruccion]) -> tuple[bool, str]:
    existe = any(nombre == "HEALTHCHECK" for nombre, _ in instrucciones)
    return existe, "HEALTHCHECK declarado" if existe else "falta HEALTHCHECK"


def ejecutar(ruta: Path) -> bool:
    texto = _leer(ruta)
    if texto is None:
        print(f"No se encontro {ruta}.")
        return False

    instrucciones = _instrucciones(texto)
    cumplidas = 0
    comprobaciones = [
        ("DF-1", "imagen base con version fija", _base_fija),
        ("DF-2", "dependencias antes del codigo", _dependencias_antes),
        ("DF-3", "el servicio escucha hacia afuera", _escucha_afuera),
        ("DF-4", "usuario sin privilegios", _usuario_comun),
        ("DF-5", "sin secretos en la imagen", _sin_secretos),
        ("DF-6", ".dockerignore con lo sensible", lambda _: _ignora_sensible(ruta)),
        ("DF-7", "comprobacion de salud", _con_salud),
    ]
    for identificador, descripcion, comprobacion in comprobaciones:
        ok, evidencia = comprobacion(instrucciones)
        print(f"{'PASA' if ok else 'FALLA'} {identificador} {descripcion} -> {evidencia}")
        cumplidas += int(ok)

    print(f"\n{cumplidas} de {len(comprobaciones)} reglas cumplidas")
    return cumplidas == len(comprobaciones)


def main() -> int:
    ruta = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT_DIR / "Dockerfile"
    return 0 if ejecutar(ruta) else 1


if __name__ == "__main__":
    raise SystemExit(main())
