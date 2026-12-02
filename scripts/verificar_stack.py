"""Levanta una composición de prueba, verifica ambos servicios y la apaga."""

import json
import os
import subprocess
from pathlib import Path
from uuid import uuid4

import httpx2

if __package__:
    from .casos import CASOS, ejecutar_caso
else:
    from casos import CASOS, ejecutar_caso

RAIZ = Path(__file__).resolve().parents[1]
API = "http://127.0.0.1:8000"
INTERFAZ = "http://127.0.0.1:8080"
PREGUNTA = "¿Cuánto se vendió en noviembre de 2026?"


class ErrorCompose(RuntimeError):
    """Un comando necesario de Compose no se pudo completar."""


def compose(proyecto: str, *argumentos: str) -> str:
    proceso = subprocess.run(
        ["docker", "compose", "--project-name", proyecto, "--env-file",
         ".env.example", *argumentos],
        cwd=RAIZ, env={**os.environ, "GEMINI_API_KEY": "", "ENTORNO": "desarrollo"},
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if proceso.returncode:
        raise ErrorCompose(f"docker compose {argumentos[0]} falló (código {proceso.returncode})")
    return proceso.stdout.strip()


def sanos(proyecto: str) -> tuple[bool, str]:
    salida = compose(proyecto, "ps", "--all", "--format", "json")
    if salida.startswith("["):
        filas = json.loads(salida)
    else:
        filas = [json.loads(linea) for linea in salida.splitlines() if linea.strip()]
    estados = {fila["Service"]: fila.get("Health") or fila["State"] for fila in filas}
    return estados == {"api": "healthy", "interfaz": "healthy"}, str(estados)


def arrancar(proyecto: str) -> tuple[bool, str]:
    compose(proyecto, "up", "-d", "--build", "--wait", "--wait-timeout", "120")
    return True, "docker compose up --wait"


def api_responde() -> tuple[bool, str]:
    respuesta = httpx2.get(API + "/salud", timeout=5)
    esperado = {"estado": "ok", "entorno": "desarrollo", "modelo": "sin clave"}
    return respuesta.status_code == 200 and respuesta.json() == esperado, (
        f"GET /salud devolvió HTTP {respuesta.status_code}"
    )


def interfaz_llega_a_api() -> tuple[bool, str]:
    with httpx2.Client(base_url=INTERFAZ, timeout=10) as cliente:
        pagina = cliente.get("/")
        valida = cliente.get("/preguntar", params={"texto": PREGUNTA})
        invalida = cliente.get("/preguntar", params={"texto": "a"})
    ok = (
        pagina.status_code == 200 and "text/html" in pagina.headers.get("content-type", "")
        and valida.status_code == 200 and bool(valida.json().get("fuentes"))
        and invalida.status_code == 422 and invalida.json().get("codigo") == "entrada_invalida"
    )
    return ok, f"inicio HTTP {pagina.status_code}, consulta válida HTTP {valida.status_code}, inválida HTTP {invalida.status_code}"


def casos_pasan() -> tuple[bool, str]:
    with httpx2.Client(base_url=API, timeout=10) as cliente:
        fallos = [caso["id"] for caso in CASOS if not ejecutar_caso(cliente, caso)[0]]
    evidencia = f"{len(CASOS) - len(fallos)} de {len(CASOS)} casos HTTP"
    if fallos:
        evidencia += "; fallaron " + ", ".join(fallos)
    return not fallos, evidencia


def apagar(proyecto: str) -> tuple[bool, str]:
    compose(proyecto, "down")
    limpio = not compose(proyecto, "ps", "--all", "--quiet")
    return limpio, "sin contenedores del proyecto" if limpio else "quedan contenedores del proyecto"


def comprobar(codigo, descripcion, prueba) -> bool:
    try:
        ok, evidencia = prueba()
    except ErrorCompose as error:
        ok, evidencia = False, str(error)
    except (OSError, httpx2.HTTPError, ValueError, KeyError, AttributeError) as error:
        ok, evidencia = False, type(error).__name__
    print(f"{'PASA' if ok else 'FALLA':5} {codigo} {descripcion} -> {evidencia}")
    return ok


def ejecutar() -> bool:
    proyecto = f"asistente-prueba-{uuid4().hex[:12]}"
    cumplidas = 0
    if comprobar("STK-1", "configuración válida", lambda: (
        compose(proyecto, "config", "--quiet") == "", "compose.yaml"
    )):
        cumplidas += 1
        try:
            if comprobar("STK-2", "arranque", lambda: arrancar(proyecto)):
                cumplidas += 1
                cumplidas += comprobar("STK-3", "servicios sanos", lambda: sanos(proyecto))
                cumplidas += comprobar("STK-4", "respuesta de la API", api_responde)
                cumplidas += comprobar("STK-5", "interfaz comunica con la API", interfaz_llega_a_api)
                cumplidas += comprobar("STK-6", "casos de la API", casos_pasan)
        finally:
            cumplidas += comprobar("STK-7", "apagado limpio", lambda: apagar(proyecto))
    print(f"\n{cumplidas} de 7 comprobaciones cumplidas")
    return cumplidas == 7


if __name__ == "__main__":
    raise SystemExit(0 if ejecutar() else 1)
