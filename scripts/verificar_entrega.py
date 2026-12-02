"""Verifica los siete requisitos de la entrega de contenedores del Gate 3."""

import json
import re
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
SECCIONES = (
    "Requisitos", "Configuración", "Cómo arrancar", "Cómo comprobar que funciona",
    "Cómo detener", "Problemas frecuentes",
)
CRITERIOS = tuple(f"VC-{n}" for n in range(1, 7))


def comando(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        args, cwd=RAIZ, capture_output=True, text=True,
        encoding="utf-8", errors="replace",
    )


def composicion() -> dict:
    resultado = comando(
        "docker", "compose", "--env-file", ".env.example", "config",
        "--no-interpolate", "--format", "json",
    )
    if resultado.returncode:
        raise RuntimeError("Docker Compose no pudo validar compose.yaml")
    return json.loads(resultado.stdout)["services"]


def version_fija(imagen: str) -> bool:
    nombre, separador, digest = imagen.partition("@")
    if separador:
        return bool(digest)
    etiqueta = nombre.rsplit("/", 1)[-1].partition(":")[2]
    return bool(etiqueta) and etiqueta.lower() != "latest"


def composicion_valida(servicios: dict) -> tuple[bool, str]:
    if len(servicios) < 2:
        return False, "se requieren al menos dos servicios"
    sin_version = [nombre for nombre, datos in servicios.items() if not version_fija(datos.get("image", ""))]
    if sin_version:
        return False, "imágenes sin versión fija: " + ", ".join(sin_version)
    if not any(datos.get("depends_on") for datos in servicios.values()):
        return False, "falta declarar depends_on"
    return True, "servicios con imágenes versionadas: " + ", ".join(sorted(servicios))


def secciones_readme() -> dict[str, str]:
    partes = re.split(r"^## (.+?)\s*$", (RAIZ / "README.md").read_text(encoding="utf-8"), flags=re.M)
    return dict(zip(partes[1::2], partes[2::2]))


def informe(faltan, correcto: str, error: str) -> tuple[bool, str]:
    return (False, error + ", ".join(faltan)) if faltan else (True, correcto)


def variables_documentadas(configuracion: str) -> tuple[bool, str]:
    ejemplo = (RAIZ / ".env.example").read_text(encoding="utf-8")
    nombres = re.findall(r"^\s*(?:export +)?([A-Za-z_][A-Za-z0-9_]*)\s*=", ejemplo, re.M)
    faltan = [nombre for nombre in nombres if not re.search(rf"\b{re.escape(nombre)}\b", configuracion)]
    return informe(faltan, "variables de .env.example documentadas", "variables sin documentar: ")


def archivos_existentes(documentacion: str) -> tuple[bool, str]:
    citados = re.findall(
        r"(?<![\w/])(?:[\w.-]+/)*(?:[\w.-]+\.(?:py|md|txt|csv|ya?ml)|Dockerfile|\.dockerignore|\.gitignore|\.env\.example)\b",
        documentacion,
    )
    faltan = sorted({ruta for ruta in citados if not (RAIZ / ruta).is_file()})
    return informe(faltan, f"{len(set(citados))} archivos citados existen", "archivos inexistentes: ")


def puertos_documentados(servicios: dict, arranque: str) -> tuple[bool, str]:
    puertos = {
        str(puerto["published"]) for datos in servicios.values()
        for puerto in datos.get("ports", []) if "published" in puerto
    }
    faltan = sorted(puerto for puerto in puertos if not re.search(rf"https?://[^\s/]+:{re.escape(puerto)}\b", arranque))
    return informe(faltan, "puertos publicados documentados: " + ", ".join(sorted(puertos)), "puertos sin documentar: ")


def revision_valida() -> tuple[bool, str]:
    texto = (RAIZ / "docs/verificacion_cruzada.md").read_text(encoding="utf-8")
    texto = re.sub(r"^```[^\n]*\n.*?^```[ \t]*$", "", texto, flags=re.M | re.S)
    errores = []
    for campo in ("Revisor", "Repositorio revisado", "Fecha"):
        valor = re.search(rf"^{campo}:[ \t]*(\S[^\n]*)$", texto, re.M)
        if not valor or valor[1].strip().casefold() == "pendiente":
            errores.append(f"falta {campo}")
    if not re.search(r"^Se siguió únicamente: README\.md[ \t]*$", texto, re.M):
        errores.append("falta confirmar el uso exclusivo del README")

    estados = {}
    for criterio in CRITERIOS:
        resultados = re.findall(rf"^- {criterio} \([^)]+\): (PASA|FALLA) - \S.*$", texto, re.M)
        if len(resultados) == 1:
            estados[criterio] = resultados[0]
        else:
            errores.append(f"{criterio} requiere un resultado con evidencia")

    declarados = re.findall(r"^- Hallazgo \d+ .*$", texto, re.M)
    hallazgos = re.findall(
        r"^- Hallazgo (\d+) \((VC-[1-6])\): \S.*\n  Decisión: (?:aceptado|rechazado|aplazado) - \S.*$",
        texto, re.M,
    )
    if len(declarados) != len(hallazgos) or len({n for n, _ in hallazgos}) != len(hallazgos):
        errores.append("hay hallazgos sin criterio, sin decisión válida o con número repetido")
    citados = {criterio for _, criterio in hallazgos}
    errores.extend(f"{criterio} falla y no tiene hallazgo" for criterio, estado in estados.items()
                   if estado == "FALLA" and criterio not in citados)
    sin_hallazgos = bool(re.search(r"^Sin hallazgos\.?[ \t]*$", texto, re.M))
    if sin_hallazgos == bool(hallazgos):
        errores.append("registra los hallazgos o escribe «Sin hallazgos» si no hubo ninguno")
    return informe(errores, f"6 criterios y {len(hallazgos)} hallazgos registrados", "")


def sin_secretos() -> tuple[bool, str]:
    resultado = comando(sys.executable, "scripts/buscar_secretos.py")
    detalle = resultado.stdout.strip().splitlines()
    return resultado.returncode == 0, detalle[-1] if detalle else "falló buscar_secretos.py"


def main() -> int:
    servicios = {}
    secciones = {}
    error_compose = ""
    try:
        servicios = composicion()
    except (OSError, ValueError, KeyError, RuntimeError):
        error_compose = "no se pudo leer la configuración con Docker Compose"
    try:
        secciones = secciones_readme()
    except (OSError, UnicodeError):
        pass
    config = secciones.get("Configuración", "")
    arranque = secciones.get("Cómo arrancar", "")
    documentacion = "\n".join(secciones.get(titulo, "") for titulo in (*SECCIONES, "Verificación cruzada"))
    comprobaciones = (
        ("ENT-1", "composición", lambda: (False, error_compose) if error_compose else composicion_valida(servicios)),
        ("ENT-2", "secciones del README", lambda: informe(
            [titulo for titulo in SECCIONES if not secciones.get(titulo, "").strip()],
            "las seis secciones están completas", "faltan secciones con contenido: ",
        )),
        ("ENT-3", "variables documentadas", lambda: variables_documentadas(config)),
        ("ENT-4", "archivos citados", lambda: archivos_existentes(documentacion)),
        ("ENT-5", "puertos documentados", lambda: (False, error_compose) if error_compose else puertos_documentados(servicios, arranque)),
        ("ENT-6", "verificación cruzada", revision_valida),
        ("ENT-7", "repositorio sin secretos", sin_secretos),
    )
    cumplidas = 0
    for codigo, descripcion, prueba in comprobaciones:
        try:
            ok, evidencia = prueba()
        except (OSError, UnicodeError):
            ok, evidencia = False, "no se pudo leer un archivo o ejecutar el verificador"
        print(f"{'PASA' if ok else 'FALLA':5} {codigo} {descripcion} -> {evidencia}")
        cumplidas += int(ok)
    print(f"\n{cumplidas} de {len(comprobaciones)} comprobaciones cumplidas")
    return 0 if cumplidas == len(comprobaciones) else 1


if __name__ == "__main__":
    raise SystemExit(main())
