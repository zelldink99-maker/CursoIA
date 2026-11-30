# Bloque 36 — Validación de entradas desde un cliente HTTP externo

Las pruebas de FastAPI con `TestClient` ejecutan la aplicación dentro del proceso
de pytest. El cliente externo usa la misma tabla contra Uvicorn y comprueba la
conexión, el puerto, las cabeceras y la codificación a través de HTTP.

Desde la raíz del repositorio, con el entorno virtual activado y las
dependencias de `requirements.txt` instaladas, inicia el servidor en una
terminal. El servicio usa el CSV local y funciona sin una clave de Gemini.

```console
python -m uvicorn servicio.main:app --reload
```

## 1. Comprobaciones rápidas con curl

En otra terminal, comprueba la salud y envía una consulta válida y una vacía.
En macOS o Linux usa estos comandos.

```bash
curl -isS http://127.0.0.1:8000/salud
curl -isS -X POST http://127.0.0.1:8000/consultas -H 'Content-Type: application/json' -d '{"pregunta":"Ventas de noviembre de 2026"}'
curl -isS -X POST http://127.0.0.1:8000/consultas -H 'Content-Type: application/json' -d '{"pregunta":""}'
```

Espera `200` con `{"estado":"ok"}`, `200` con el reporte de ventas y
`422` con `codigo: entrada_invalida`, respectivamente. Las tres respuestas
deben declarar `Content-Type: application/json`.

En Windows usa `curl.exe`. En CMD, pasa el cuerpo como
`-d "{\"pregunta\":\"Ventas de noviembre de 2026\"}"`. En PowerShell guarda el
cuerpo en un archivo para que funcione igual en las versiones 5.1 y 7.

```powershell
curl.exe -isS http://127.0.0.1:8000/salud
'{"pregunta":"Ventas de noviembre de 2026"}' | Set-Content -Encoding ascii cuerpo.json
curl.exe -isS -X POST http://127.0.0.1:8000/consultas -H "Content-Type: application/json" -d "@cuerpo.json"
```

Para preguntas con tildes, guarda el archivo en UTF-8 sin BOM desde el editor.
Para la consulta vacía usa `{"pregunta":""}` en el archivo. Si omites
`-H`, curl envía el cuerpo como formulario y el servicio devuelve `422` para
el campo `cuerpo`. Si declaras JSON con comillas simples dentro del objeto o
dejas una llave sin cerrar, el mismo estado viene con `JSON decode error`.

## 2. Exploración opcional con un cliente gráfico

En Postman o Thunder Client, usa la descripción de OpenAPI en
`http://127.0.0.1:8000/openapi.json` o copia los ejemplos de `/docs`.
Configura `base_url` con `http://127.0.0.1:8000` y guarda solicitudes para
`GET {{base_url}}/salud` y `POST {{base_url}}/consultas`. Para la consulta vacía,
comprueba el estado `422` y el código `entrada_invalida`. En Postman puedes
automatizarlo con una prueba de respuesta.

```javascript
pm.test("rechaza una pregunta vacía", function () {
    pm.response.to.have.status(422);
    pm.expect(pm.response.json().codigo).to.eql("entrada_invalida");
});
```

## 3. Ejecución automatizada

[La tabla de casos](../scripts/casos.py) cubre cuatro peticiones válidas y
diez inválidas. Los casos de éxito comprueban ventas, calidad, un periodo sin
datos y salud. Los casos inválidos cubren campos ausentes, vacíos o de tipo y
longitud incorrectos, JSON mal formado, cuerpo enviado como formulario o
como lista, método incorrecto y ruta inexistente.

```console
python -m scripts.cliente_externo
python -m pytest tests/test_api.py -q
```

El cliente externo usa `httpx2`, comprueba primero `/salud` e imprime el
resultado de cada caso. El resultado esperado es `14 de 14 casos cumplidos`
y un código de salida `0`. Si Uvicorn corre en otro puerto, pásalo en la
dirección completa.

```console
python -m scripts.cliente_externo http://127.0.0.1:8001
```

Para comprobar que se detecta una regresión, haz una prueba local temporal
retirando `min_length=3` de la pregunta en `servicio/esquemas.py`. Una vez que
Uvicorn recargue el código, los casos I-02 e I-03 deben fallar porque esperan
`422`. El cliente debe terminar con código `1`. Restaura la restricción y
confirma que vuelven a pasar los 14 casos.

Si apagas Uvicorn o indicas un puerto sin servicio, el cliente muestra un
mensaje de conexión y termina con código `1`. Si el servidor responde pero
falla un caso, revisa la ruta, el código de estado y el detalle que imprime el
cliente.

## 4. Actividad core y evidencia para Gate 3

Ejecuta la tabla compartida desde dentro y desde fuera. Los dos ?ltimos
comandos requieren Uvicorn en ejecuci?n.

```console
python -m pytest tests/test_api.py -q
python -m scripts.cliente_externo
python -m scripts.registrar_pruebas
```

El registrador exige al menos tres casos v?lidos, cinco inv?lidos y cobertura
de 404, 405 y 422. Si falta cobertura o falla la conexi?n, termina con c?digo
1 y conserva el registro anterior. Si completa las peticiones, escribe el
[registro de pruebas](registro_pruebas.md) con la fecha, el servicio y el
resultado en l?neas consecutivas, seguidos de una tabla de seis columnas
con una fila por caso. Si alguna
fila indica FALLA, el c?digo de salida tambi?n es 1.

El 404 de la API de reportes corresponde a una ruta inexistente. Una consulta
por un mes sin ventas devuelve 200 con m?tricas vac?as, seg?n CA-06.
