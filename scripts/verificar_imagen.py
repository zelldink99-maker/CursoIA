"""Ejecuta comprobaciones funcionales y de seguridad sobre una imagen Docker."""

import argparse
import json
import re
import subprocess
import time
import uuid

import httpx2

if __package__:
    from .casos import CASOS, ejecutar_caso
else:
    from casos import CASOS, ejecutar_caso

PUERTO = 8099
SECRETOS = re.compile(r"KEY|TOKEN|SECRET|PASSWORD", re.IGNORECASE)


class ErrorDocker(RuntimeError):
    """Error de un comando Docker necesario para la verificacion."""


def _docker(*argumentos: str) -> str:
    resultado = subprocess.run(
        ["docker", *argumentos],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    salida = (resultado.stdout + resultado.stderr).strip()
    if resultado.returncode:
        raise ErrorDocker(f"docker {' '.join(argumentos)}: {salida}")
    return resultado.stdout.strip()


def _esperar_salud(base_url: str, segundos: int = 30) -> bool:
    limite = time.monotonic() + segundos
    while time.monotonic() < limite:
        try:
            respuesta = httpx2.get(f"{base_url}/salud", timeout=2)
            if respuesta.status_code == 200:
                return True
        except httpx2.HTTPError:
            pass
        time.sleep(0.5)
    return False


def _verificar_casos(base_url: str) -> tuple[bool, str]:
    cumplidos = 0
    try:
        with httpx2.Client(base_url=base_url, timeout=10) as cliente:
            for caso in CASOS:
                ok, estado, detalle = ejecutar_caso(cliente, caso)
                print(
                    f"{'PASA' if ok else 'FALLA'} {caso['id']} "
                    f"{caso['metodo']} {caso['ruta']} "
                    f"-> esperado {caso['estado']}, obtenido {estado}"
                )
                if not ok:
                    print(f"  {detalle}")
                cumplidos += int(ok)
    except httpx2.HTTPError as error:
        print(f"FALLA al ejecutar los casos HTTP: {error}")
        return False, f"error HTTP; {cumplidos} de {len(CASOS)} casos"

    return (
        cumplidos == len(CASOS),
        f"{cumplidos} de {len(CASOS)} casos",
    )


def _env_sin_secretos(imagen: str) -> bool:
    datos = json.loads(
        _docker("image", "inspect", "--format", "{{json .Config.Env}}", imagen)
    )
    nombres = [variable.partition("=")[0] for variable in datos or []]
    return not any(
        SECRETOS.search(nombre) and nombre != "GPG_KEY"
        for nombre in nombres
    )


def _esperar_healthcheck(contenedor: str, segundos: int = 40) -> str:
    limite = time.monotonic() + segundos
    estado = "sin healthcheck"
    while time.monotonic() < limite:
        estado = _docker(
            "inspect",
            "--format",
            "{{if .State.Health}}{{.State.Health.Status}}{{else}}sin healthcheck{{end}}",
            contenedor,
        )
        if estado in ("healthy", "unhealthy", "sin healthcheck"):
            return estado
        time.sleep(0.5)
    return estado


def _archivos_sensibles_ausentes(contenedor: str) -> tuple[bool, str]:
    listado = _docker(
        "exec",
        contenedor,
        "find",
        "/app",
        "(",
        "-name",
        ".env",
        "-o",
        "-name",
        ".git",
        "-o",
        "-name",
        ".venv",
        "-o",
        "-name",
        "venv",
        ")",
        "-print",
    )
    return not listado, listado or "no se encontraron archivos sensibles"


def verificar(imagen: str) -> bool:
    _docker("info", "--format", "{{.ServerVersion}}")
    _docker("image", "inspect", imagen)
    nombre = f"verificacion-imagen-{uuid.uuid4().hex[:12]}"
    contenedor = ""
    cumplidas = 0
    puerto_url = f"http://127.0.0.1:{PUERTO}"
    comprobaciones = []

    try:
        contenedor = _docker(
            "create",
            "--name",
            nombre,
            "-p",
            f"127.0.0.1:{PUERTO}:8000",
            imagen,
        )
        _docker("start", contenedor)

        salud_ok = _esperar_salud(puerto_url)
        comprobaciones.append(
            ("IMG-1", "la imagen existe", True, f"imagen {imagen}")
        )
        comprobaciones.append(
            (
                "IMG-2",
                "el contenedor responde en /salud",
                salud_ok,
                f"GET /salud en el puerto {PUERTO}",
            )
        )

        uid = _docker("exec", contenedor, "id", "-u")
        comprobaciones.append(
            ("IMG-3", "no corre como administrador", uid != "0", f"uid: {uid}")
        )

        archivos_ok, archivos_detalle = _archivos_sensibles_ausentes(contenedor)
        env_ok = _env_sin_secretos(imagen)
        comprobaciones.append(
            (
                "IMG-4",
                "sin claves, .env, .git ni entornos virtuales",
                archivos_ok and env_ok,
                archivos_detalle if archivos_ok else f"elementos encontrados: {archivos_detalle}",
            )
        )

        if salud_ok:
            casos_ok, casos_detalle = _verificar_casos(puerto_url)
        else:
            casos_ok, casos_detalle = False, "no se ejecutaron: /salud no responde"
        comprobaciones.append(
            ("IMG-5", "la tabla de casos pasa", casos_ok, casos_detalle)
        )

        estado = _esperar_healthcheck(contenedor)
        comprobaciones.append(
            ("IMG-6", "el contenedor se declara sano", estado == "healthy", estado)
        )

        for identificador, descripcion, ok, evidencia in comprobaciones:
            print(
                f"{'PASA' if ok else 'FALLA'} {identificador} "
                f"{descripcion} -> {evidencia}"
            )
            cumplidas += int(ok)
    finally:
        if contenedor:
            _docker("rm", "-f", contenedor)

    print(f"\n{cumplidas} de 6 comprobaciones cumplidas")
    return cumplidas == 6


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("imagen", nargs="?", default="asistente-post-etl:1.0")
    argumentos = parser.parse_args()
    try:
        return 0 if verificar(argumentos.imagen) else 1
    except ErrorDocker as error:
        print(f"Error de Docker: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
