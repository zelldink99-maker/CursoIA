"""Verifica que el README sea completo y consistente con el proyecto.

Uso:
    python -m scripts.documentacion.verificar_readme
Se ejecuta desde la raiz del repositorio.
"""

import re
import subprocess
import sys
import textwrap
from pathlib import Path

from scripts import buscar_secretos
from scripts.documentacion.contar_friccion import normal, secciones

ROOT_DIR = Path(__file__).resolve().parents[2]
README = ROOT_DIR / "README.md"
SECCIONES = {
    "requisitos": "Requisitos",
    "instalacion": "Instalación",
    "configuracion": "Configuración",
    "arrancar": "Cómo arrancar",
    "comprobar": "Cómo comprobar",
    "pruebas": "Pruebas",
    "decisiones": "Decisiones",
    "limitaciones": "Limitaciones",
    "estructura": "Estructura",
    "problemas": "Problemas frecuentes",
}
MODULOS = {"pip", "pytest", "scripts", "src", "uvicorn", "venv"}
EXTENSIONES = (
    ".bat", ".csv", ".css", ".example", ".html", ".json", ".md", ".pdf",
    ".png", ".ps1", ".py", ".txt", ".yaml", ".yml",
)
DIRECTORIOS_GENERADOS = {".git", ".pytest_cache", ".venv", "__pycache__", "venv"}


def _titulos(texto):
    return list(
        re.finditer(r"^(#{1,6})[ \t]+(.+?)\s*$", texto, flags=re.MULTILINE)
    )


def cuerpo_de(texto, clave):
    """Devuelve el cuerpo de una sección, incluidos sus subtítulos."""
    titulos = _titulos(texto)
    objetivo = normal(clave)
    for indice, titulo in enumerate(titulos):
        if objetivo not in normal(titulo.group(2)):
            continue
        nivel = len(titulo.group(1))
        fin = len(texto)
        for siguiente in titulos[indice + 1:]:
            if len(siguiente.group(1)) <= nivel:
                fin = siguiente.start()
                break
        return texto[titulo.end():fin]
    return ""


def candidatos(texto):
    """Reúne comandos de bloques y código en línea."""
    comandos = []
    bloques = re.findall(r"```[^\n]*\n(.*?)```", texto, flags=re.DOTALL)
    for bloque in bloques:
        comandos.extend(linea.strip() for linea in bloque.splitlines())
    sin_bloques = re.sub(r"```.*?```", "", texto, flags=re.DOTALL)
    comandos.extend(re.findall(r"`([^`\n]+)`", sin_bloques))
    return [
        comando.strip()
        for comando in dict.fromkeys(comandos)
        if comando.strip() and not comando.strip().startswith("#")
    ]


def secciones_presentes(texto):
    titulos = list(secciones(texto))
    faltan = [
        nombre for clave, nombre in SECCIONES.items()
        if not any(clave in titulo for titulo in titulos)
    ]
    if faltan:
        return False, "faltan las secciones: " + ", ".join(faltan)
    return True, f"{len(SECCIONES)} secciones presentes"


def variables(texto, raiz=ROOT_DIR):
    archivo_env = Path(raiz) / ".env.example"
    if not archivo_env.is_file():
        return False, "falta .env.example"

    declaradas = set(
        re.findall(
            r"^([A-Za-z_][A-Za-z0-9_]*)=",
            archivo_env.read_text(encoding="utf-8"),
            flags=re.MULTILINE,
        )
    )
    leidas = set()
    patron = re.compile(
        r"""(?:os\.environ\.get|os\.getenv)\s*\(\s*["']([A-Za-z_][A-Za-z0-9_]*)"""
    )
    for carpeta in (Path(raiz) / "servicio", Path(raiz) / "src" / "GATE_2"):
        if not carpeta.is_dir():
            continue
        for ruta in carpeta.rglob("*.py"):
            leidas.update(patron.findall(ruta.read_text(encoding="utf-8")))

    cuerpo = cuerpo_de(texto, "configuracion")
    lineas = {}
    variables_en_readme = set()
    for linea in cuerpo.splitlines():
        nombres = re.findall(r"`([A-Za-z_][A-Za-z0-9_]*)`", linea)
        for nombre in nombres:
            if nombre == nombre.upper() or re.search(r"[a-z][A-Z]", nombre):
                variables_en_readme.add(nombre)
            if nombre in declaradas:
                lineas[nombre] = linea

    problemas = []
    for nombre in sorted(leidas - declaradas):
        problemas.append(f"{nombre} se lee en el codigo y no esta en .env.example")
    for nombre in sorted(declaradas - set(lineas)):
        problemas.append(f"{nombre} no esta documentada en el README")
    for nombre in sorted(variables_en_readme - declaradas):
        problemas.append(f"{nombre} esta en el README y no existe en .env.example")

    etiqueta = re.compile(r"\((secreto|configuracion)(?:;[^)]*)?\)")
    for nombre, linea in sorted(lineas.items()):
        if not etiqueta.search(normal(linea)):
            problemas.append(f"{nombre} no indica si es secreto o configuracion")
    if problemas:
        return False, "; ".join(problemas)
    return True, f"{len(declaradas)} variables, todas documentadas"


def comandos_validos(texto, raiz=ROOT_DIR):
    problemas, vistos = [], 0
    raiz = Path(raiz)
    for comando in candidatos(texto):
        coincidencia = re.match(
            r"(?:python(?:3)?\s+-m\s+)?pip\s+install\s+-r\s+([^\s]+)",
            comando,
        )
        if coincidencia:
            vistos += 1
            archivo = raiz / coincidencia.group(1)
            if not archivo.is_file():
                problemas.append(f"no existe {coincidencia.group(1)}")
            continue

        coincidencia = re.match(r"cp\s+([^\s]+)\s+[^\s]+", comando)
        if not coincidencia:
            coincidencia = re.match(
                r"Copy-Item\s+([^\s]+)\s+[^\s]+", comando, flags=re.IGNORECASE
            )
        if coincidencia:
            vistos += 1
            archivo = raiz / coincidencia.group(1)
            if not archivo.is_file():
                problemas.append(f"no existe {coincidencia.group(1)}")
            continue

        coincidencia = re.match(
            r"python(?:3)?\s+-m\s+([A-Za-z_][A-Za-z0-9_.]*)", comando
        )
        if coincidencia:
            vistos += 1
            modulo = coincidencia.group(1).split(".", 1)[0]
            if modulo not in MODULOS:
                problemas.append(f"modulo desconocido: {comando}")
            continue

        coincidencia = re.match(r"python(?:3)?\s+([^\s]+\.py)(?:\s|$)", comando)
        if coincidencia:
            vistos += 1
            archivo = raiz / coincidencia.group(1).replace("\\", "/")
            if not archivo.is_file():
                problemas.append(f"no existe {coincidencia.group(1)}")
            continue

        if re.match(r"python(?:3)?\s+--version(?:\s|$)", comando):
            vistos += 1

    if vistos == 0:
        return False, "el README no trae ningun comando que comprobar"
    if problemas:
        return False, "; ".join(sorted(set(problemas)))
    return True, f"{vistos} comandos apuntan a archivos o modulos validos"


def rutas_validas(texto, raiz=ROOT_DIR):
    problemas, vistas = [], set()
    raiz = Path(raiz)
    for candidato in re.findall(r"`([^`\s]+)`", texto):
        ruta = candidato.rstrip(".,;:)")
        if ruta.startswith(("/", "http")) or re.search(r"[{}*&<>=$]", ruta):
            continue
        if ruta in {".env", ".venv", "venv"} or ruta.startswith(
            (".venv/", ".venv\\", "venv/", "venv\\")
        ):
            continue
        if ruta.casefold() == "activate.ps1":
            continue
        if (
            "/" not in ruta
            and "\\" not in ruta
            and ruta not in {".dockerignore", ".gitignore"}
            and not ruta.endswith(EXTENSIONES)
        ):
            continue
        normalizada = ruta.replace("\\", "/").rstrip("/")
        vistas.add(ruta)
        objetivo = raiz / normalizada
        existe = objetivo.exists()
        if not existe and "/" not in normalizada:
            for directorio in raiz.iterdir():
                if not directorio.is_dir() or directorio.name in DIRECTORIOS_GENERADOS:
                    continue
                if next(directorio.rglob(normalizada), None) is not None:
                    existe = True
                    break
        if not existe:
            problemas.append(f"no existe {ruta}")
    if not vistas:
        return False, "el README no cita ningun archivo del proyecto"
    if problemas:
        return False, "; ".join(sorted(set(problemas)))
    return True, f"{len(vistas)} rutas citadas, todas existen"


def puertos(texto, raiz=ROOT_DIR):
    archivo = Path(raiz) / "compose.yaml"
    if not archivo.is_file():
        return False, "falta compose.yaml"
    compose = archivo.read_text(encoding="utf-8")
    reales = set(re.findall(r'"127\.0\.0\.1:(\d+):\d+"', compose))
    citados = set(re.findall(r"127\.0\.0\.1:(\d+)", texto))
    if not reales:
        return False, "compose.yaml no declara puertos loopback"
    problemas = []
    for puerto in sorted(reales - citados):
        problemas.append(f"el puerto {puerto} de compose.yaml no esta en el README")
    for puerto in sorted(citados - reales):
        problemas.append(f"el README usa {puerto} y compose.yaml no")
    if problemas:
        return False, "; ".join(problemas)
    return True, "puertos del README: " + ", ".join(sorted(reales))


def sin_secretos(texto):
    hallazgos = []
    for numero, linea in enumerate(texto.splitlines(), start=1):
        valores = list(buscar_secretos.valores_sospechosos(linea))
        if buscar_secretos.CLAVE_GOOGLE.search(linea):
            hallazgos.append(f"linea {numero}: clave")
        if valores:
            hallazgos.append(f"linea {numero}: valor de secreto")
    if hallazgos:
        return False, "; ".join(hallazgos)
    return True, "ninguna clave ni valor de secreto"


def version_de_python(texto, raiz=ROOT_DIR):
    docker = Path(raiz) / "Dockerfile"
    if not docker.is_file():
        return False, "falta Dockerfile"
    imagen = re.search(
        r"^\s*FROM\s+python:(\d+\.\d+)", docker.read_text(encoding="utf-8"),
        flags=re.MULTILINE | re.IGNORECASE,
    )
    if not imagen:
        return False, "no se encontro la version de Python en Dockerfile"
    citadas = re.findall(r"Python\s+(\d+\.\d+)", texto, flags=re.IGNORECASE)
    if imagen.group(1) not in citadas:
        dice = ", ".join(citadas) or "ninguna"
        return False, f"la imagen usa {imagen.group(1)}; el README dice {dice}"
    return True, f"el README y la imagen coinciden: Python {imagen.group(1)}"


def pruebas_ejecutan(texto, raiz=ROOT_DIR):
    if "python -m pytest -q" not in texto:
        return False, "el README no indica como ejecutar las pruebas"
    try:
        resultado = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-x"],
            cwd=raiz,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=180,
        )
    except subprocess.TimeoutExpired:
        return False, "pytest supero el limite de 180 segundos"
    salida = (resultado.stdout + "\n" + resultado.stderr).strip().splitlines()
    ultima = salida[-1] if salida else "sin salida"
    if resultado.returncode:
        return False, f"pytest termina con {resultado.returncode}: {ultima}"
    return True, "pytest termina bien: " + ultima


def main():
    texto = README.read_text(encoding="utf-8")
    comprobaciones = [
        ("README-1", "secciones", secciones_presentes(texto)),
        ("README-2", "variables", variables(texto)),
        ("README-3", "comandos", comandos_validos(texto)),
        ("README-4", "rutas", rutas_validas(texto)),
        ("README-5", "puertos", puertos(texto)),
        ("README-6", "secretos", sin_secretos(texto)),
        ("README-7", "version de Python", version_de_python(texto)),
        ("README-8", "pruebas", pruebas_ejecutan(texto)),
    ]
    cumplidas = 0
    for codigo, nombre, (ok, evidencia) in comprobaciones:
        cumplidas += int(ok)
        linea = f"{'PASA' if ok else 'FALLA':5} {codigo} {nombre} -> {evidencia}"
        print(textwrap.fill(linea, 70, subsequent_indent="      "))
    total = len(comprobaciones)
    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
    return 0 if cumplidas == total else 1


if __name__ == "__main__":
    sys.exit(main())
