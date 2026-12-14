"""Prueba la instalacion y el arranque a partir de un clon limpio de git.

Uso:
    python -m scripts.entrega.probar_en_frio
Se ejecuta desde la raiz del repositorio. El clon recibe solo lo guardado
en un commit, no los cambios pendientes del directorio de trabajo.
"""

import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import textwrap
import time
import urllib.error
import urllib.request
from pathlib import Path

from scripts.documentacion.verificar_readme import README, cuerpo_de

ROOT_DIR = Path(__file__).resolve().parents[2]
WINDOWS = os.name == "nt"
PUERTO_PREDETERMINADO = 8000
PREGUNTA = "¿Cuánto se vendió en noviembre de 2026?"


def bloques_de_codigo(texto, clave):
    cuerpo = cuerpo_de(texto, clave)
    return re.findall(r"```([^\n]*)\n(.*?)```", cuerpo, flags=re.DOTALL)


def lineas_de_codigo(texto, clave, contiene=None):
    """Devuelve las lineas del primer bloque util de una seccion."""
    for lenguaje, bloque in bloques_de_codigo(texto, clave):
        lineas = [
            linea.strip() for linea in bloque.splitlines()
            if linea.strip() and not linea.lstrip().startswith("#")
        ]
        if clave == "instalacion":
            lenguaje = lenguaje.strip().lower()
            if WINDOWS and lenguaje not in {"powershell", "pwsh", "ps1"}:
                continue
            if not WINDOWS and lenguaje not in {"bash", "sh"}:
                continue
            if not any(" -m venv " in f" {linea} " for linea in lineas):
                continue
        if contiene is None or any(contiene.lower() in linea.lower() for linea in lineas):
            return lineas
    return []


def carpeta_scripts(venv):
    """Directorio de ejecutables del entorno virtual."""
    return venv / ("Scripts" if WINDOWS else "bin")


def ejecutar(orden, carpeta, entorno):
    if WINDOWS and orden.lower().startswith("copy-item "):
        argumentos = ["powershell", "-NoProfile", "-Command", orden]
        shell = False
    else:
        argumentos = orden
        shell = True
    resultado = subprocess.run(
        argumentos,
        shell=shell,
        cwd=carpeta,
        env=entorno,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    lineas = (resultado.stdout + "\n" + resultado.stderr).strip().splitlines()
    return resultado.returncode, (lineas[-1][:160] if lineas else "")


def puerto_libre(puerto):
    with socket.socket() as conexion:
        return conexion.connect_ex(("127.0.0.1", puerto)) != 0


def pedir(puerto, ruta, cuerpo=None):
    datos = json.dumps(cuerpo).encode("utf-8") if cuerpo is not None else None
    peticion = urllib.request.Request(
        f"http://127.0.0.1:{puerto}{ruta}",
        data=datos,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(peticion, timeout=5) as respuesta:
        return json.load(respuesta)


def esperar_salud(puerto):
    for _ in range(40):
        try:
            return pedir(puerto, "/salud")
        except (OSError, ValueError):
            time.sleep(0.5)
    return None


def detener(proceso):
    if proceso.poll() is None:
        if WINDOWS:
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proceso.pid)],
                capture_output=True,
                check=False,
            )
        else:
            proceso.terminate()
    try:
        proceso.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proceso.kill()
        proceso.wait()


def paso(resultados, codigo, nombre, ok, evidencia):
    resultados.append((codigo, nombre, ok, evidencia))
    linea = f"{'PASA' if ok else 'FALLA':5} {codigo} {nombre} -> {evidencia}"
    print(textwrap.fill(linea, 70, subsequent_indent="      "))
    return ok


def _comando_pruebas(texto):
    for linea in lineas_de_codigo(texto, "pruebas", "pytest"):
        if re.match(r"python(?:3)?\s+-m\s+pytest(?:\s|$)", linea):
            return linea
    return None


def _puerto_arranque(comando):
    coincidencia = re.search(r"--port\s+(\d+)", comando)
    return int(coincidencia.group(1)) if coincidencia else PUERTO_PREDETERMINADO


def _comandos_instalacion(texto):
    lineas = lineas_de_codigo(texto, "instalacion")
    return [
        linea for linea in lineas
        if "activate" not in linea.lower()
        and not linea.lower().startswith(("source ", "set-executionpolicy"))
    ]


def recorrido(resultados):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temporal:
        clon = Path(temporal) / "proyecto"
        copia = subprocess.run(
            ["git", "clone", "--quiet", ".", str(clon)],
            cwd=ROOT_DIR,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if copia.returncode:
            paso(resultados, "FRIO-1", "clon limpio", False, copia.stderr.strip())
            return

        listado = subprocess.run(
            ["git", "ls-files"],
            cwd=clon,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        archivos = listado.stdout.splitlines()
        if listado.returncode or not archivos or not (clon / "README.md").is_file():
            paso(resultados, "FRIO-1", "clon limpio", False,
                 "git no entrego un README y archivos versionados")
            return
        paso(resultados, "FRIO-1", "clon limpio", True,
             f"{len(archivos)} archivos llegan desde git")

        texto = (clon / "README.md").read_text(encoding="utf-8")
        entorno = dict(os.environ)
        scripts = carpeta_scripts(clon / ".venv")
        entorno["PATH"] = f"{scripts}{os.pathsep}" + entorno.get("PATH", "")
        entorno.pop("PYTHONPATH", None)
        entorno.pop("VIRTUAL_ENV", None)
        entorno["PYTHONUTF8"] = "1"
        entorno["ENTORNO"] = "desarrollo"
        entorno["MODELO"] = "simulado"
        entorno["PERMITIR_RESPALDO"] = "0"
        entorno["GEMINI_API_KEY"] = ""

        comandos = _comandos_instalacion(texto)
        if not comandos:
            paso(resultados, "FRIO-2", "instalacion", False,
                 "el README no trae comandos de instalacion en un bloque compatible")
            return
        for comando in comandos:
            codigo, ultima = ejecutar(comando, clon, entorno)
            if codigo:
                paso(resultados, "FRIO-2", "instalacion", False,
                     f"{comando!r} termina con {codigo}: {ultima}")
                return
        paso(resultados, "FRIO-2", "instalacion", True,
             f"{len(comandos)} comandos del README terminaron bien")

        comando_pruebas = _comando_pruebas(texto)
        if not comando_pruebas:
            paso(resultados, "FRIO-3", "pruebas", False,
                 "el README no trae python -m pytest en la seccion Pruebas")
        else:
            codigo, ultima = ejecutar(comando_pruebas, clon, entorno)
            paso(resultados, "FRIO-3", "pruebas", codigo == 0,
                 ultima or f"pytest termina con {codigo}")

        arranques = lineas_de_codigo(texto, "arrancar", "uvicorn")
        if not arranques:
            paso(resultados, "FRIO-4", "arranque", False,
                 "el README no indica como arrancar Uvicorn")
            paso(resultados, "FRIO-5", "consulta", False,
                 "no se pudo probar sin el servicio")
            return

        comando_arranque = arranques[0]
        puerto = _puerto_arranque(comando_arranque)
        if not puerto_libre(puerto):
            paso(resultados, "FRIO-4", "arranque", False,
                 f"el puerto {puerto} esta ocupado; detiene el servicio y repite")
            paso(resultados, "FRIO-5", "consulta", False,
                 "no se pudo probar porque el puerto esta ocupado")
            return

        comando_arranque = comando_arranque if WINDOWS else "exec " + comando_arranque
        try:
            servidor = subprocess.Popen(
                comando_arranque,
                shell=True,
                cwd=clon,
                env=entorno,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except OSError as error:
            paso(resultados, "FRIO-4", "arranque", False, str(error))
            paso(resultados, "FRIO-5", "consulta", False,
                 "no se pudo probar porque el servicio no arranco")
            return

        try:
            salud = esperar_salud(puerto)
            salud_ok = isinstance(salud, dict) and salud.get("estado") == "ok"
            paso(resultados, "FRIO-4", "arranque", salud_ok,
                 f"/salud responde {salud}" if salud else
                 "el servicio no respondio en 20 segundos")
            if not salud_ok:
                paso(resultados, "FRIO-5", "consulta", False,
                     "no se pudo probar porque el servicio no esta sano")
                return
            try:
                respuesta = pedir(puerto, "/consultas", {"pregunta": PREGUNTA})
                fuentes = respuesta.get("fuentes", [])
                consulta_ok = "data/ventas_prueba.csv" in fuentes
                evidencia = f"fuentes: {fuentes}"
            except (OSError, ValueError) as error:
                consulta_ok = False
                evidencia = f"la consulta fallo: {error}"
            paso(resultados, "FRIO-5", "consulta", consulta_ok, evidencia)
        finally:
            detener(servidor)


def main():
    resultados = []
    recorrido(resultados)
    cumplidos = sum(ok for _, _, ok, _ in resultados)
    print(f"\n{cumplidos} de {len(resultados)} pasos cumplidos")
    return 0 if resultados and all(ok for _, _, ok, _ in resultados) else 1


if __name__ == "__main__":
    sys.exit(main())
