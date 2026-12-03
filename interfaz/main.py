"""Interfaz web para consultar la API de revisión post-ETL."""

import json
import os
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse

API_URL = os.environ.get("API_URL", "http://api:8000").rstrip("/")
app = FastAPI(title="Asistente de revisión post-ETL")

PAGINA = """<!doctype html>
<html lang="es">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Revisión de datos post-ETL</title>
<style>
  body { margin: 2rem auto; padding: 0 1rem; max-width: 48rem;
         font: 1rem/1.5 system-ui, sans-serif; color: #172632; background: #f5f8f7; }
  form { display: grid; gap: .75rem; }
  input, button { padding: .65rem; font: inherit; }
  button { justify-self: start; background: #145c51; color: white; border: 0; }
  pre { padding: 1rem; background: white; white-space: pre-wrap; overflow-wrap: anywhere; }
  pre:empty { display: none; }
</style>
<main>
  <h1>Revisión de datos post-ETL</h1>
  <form id="consulta">
    <label for="texto">Pregunta sobre ventas o calidad de datos</label>
    <input id="texto" name="texto" required maxlength="500"
           placeholder="¿Cuánto se vendió en noviembre de 2026?">
    <button>Preguntar</button>
  </form>
  <pre id="resultado" role="status"></pre>
</main>
<script>
  const formulario = document.querySelector("#consulta");
  const resultado = document.querySelector("#resultado");
  formulario.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    const boton = formulario.querySelector("button");
    boton.disabled = true;
    resultado.textContent = "Consultando…";
    try {
      const parametros = new URLSearchParams(new FormData(formulario));
      const respuesta = await fetch("/preguntar?" + parametros);
      resultado.textContent = JSON.stringify(await respuesta.json(), null, 2);
    } catch {
      resultado.textContent = "No se pudo obtener la respuesta.";
    } finally {
      boton.disabled = false;
    }
  });
</script>
</html>
"""


@app.get("/", response_class=HTMLResponse)
def inicio() -> str:
    return PAGINA


@app.get("/salud")
def salud() -> dict[str, str]:
    return {"estado": "ok", "api": API_URL}


@app.get("/preguntar")
def preguntar(texto: str) -> JSONResponse:
    return consultar_api("/consultas", texto)


@app.get("/soporte/preguntar")
def preguntar_soporte(texto: str) -> JSONResponse:
    return consultar_api("/soporte/consultas", texto)


def consultar_api(ruta: str, texto: str) -> JSONResponse:
    peticion = Request(
        API_URL + ruta,
        data=json.dumps({"pregunta": texto}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        try:
            respuesta = urlopen(peticion, timeout=5)
        except HTTPError as error:
            respuesta = error
        with respuesta:
            return JSONResponse(json.load(respuesta), status_code=respuesta.getcode())
    except (OSError, ValueError):
        return JSONResponse(
            {"codigo": "api_no_disponible", "mensaje": "No se pudo obtener respuesta de la API."},
            status_code=502,
        )
