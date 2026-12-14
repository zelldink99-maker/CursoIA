# Referencia de la API

Documento generado por `scripts/documentacion/generar_api_md.py` desde OpenAPI y respuestas reales del servicio.

Dirección base local: `http://127.0.0.1:8000`. Los comandos `curl` usan sintaxis de Bash.

En Windows PowerShell, usa el bloque de Python de cada ejemplo con el entorno virtual activo. Para un GET simple también puedes usar `curl.exe`.

## GET /salud

Comprobar el servicio

Indica si la API esta disponible.

**Respuestas**

| Estado | Significado |
|---|---|
| 200 | Respuesta correcta. |
| 404 | La ruta solicitada no existe. |
| 405 | El método HTTP no está permitido. |
| 500 | Error interno no previsto. |
| 503 | Modelo no disponible. |

### Campos de la respuesta

| Campo | Significado |
|---|---|
| `estado` | `ok` cuando se puede seleccionar un modelo, `error` cuando no. |
| `entorno` | Valor de `ENTORNO`, con `desarrollo` como valor predeterminado. |
| `modelo` | `configurado` si hay una clave en `GEMINI_API_KEY`, o `sin clave`. |
| `modelo_activo` | Modelo seleccionado para soporte: `simulado`, `real`, `respaldo` o `ninguno`. |
| `motivo` | Causa de la indisponibilidad. Solo aparece en la respuesta 503. |

Si aparece un 503 al iniciar con `MODELO=real`, revisa `motivo`. Para la prueba local, vuelve a iniciar con `MODELO=simulado`.

### Ejemplos

#### E-01. El servicio está listo

```bash
curl -s http://127.0.0.1:8000/salud
```

```powershell
@'
import httpx2
r = httpx2.request('GET', 'http://127.0.0.1:8000/salud')
print(r.status_code, r.text)
'@ | python -
```

Respuesta HTTP **200**.

```json
{
  "entorno": "desarrollo",
  "modelo": "sin clave",
  "estado": "ok",
  "modelo_activo": "simulado"
}
```

#### E-02. Se solicita el modelo real sin credenciales

Inicia el servicio con `MODELO=real`, sin `GEMINI_API_KEY` y con `PERMITIR_RESPALDO=0`.

```bash
curl -s http://127.0.0.1:8000/salud
```

```powershell
@'
import httpx2
r = httpx2.request('GET', 'http://127.0.0.1:8000/salud')
print(r.status_code, r.text)
'@ | python -
```

Respuesta HTTP **503**.

```json
{
  "entorno": "desarrollo",
  "modelo": "sin clave",
  "estado": "error",
  "modelo_activo": "ninguno",
  "motivo": "falta GEMINI_API_KEY"
}
```

## POST /consultas

Generar un reporte

Clasifica la pregunta y devuelve el reporte calculado con su fuente.

**Cuerpo JSON**

| Campo | Obligatorio | Regla | Descripción |
|---|---|---|---|
| `pregunta` | Sí | 3 a 500 caracteres | Pregunta sobre la calidad o las ventas del archivo, entre 3 y 500 caracteres. |

**Respuestas**

| Estado | Significado |
|---|---|
| 200 | Respuesta correcta. |
| 404 | La ruta solicitada no existe. |
| 405 | El método HTTP no está permitido. |
| 500 | Error interno no previsto. |
| 422 | La entrada no cumple las reglas de validación. |

Los ejemplos usan `data/ventas_prueba.csv`. Compara el total y la cantidad de pedidos con E-03 y las filas procesadas y rechazadas con E-08. Si un período carece de ventas, el servicio devuelve HTTP 200 con `metricas` vacío, como en E-09.

**LIM-01.** La API genera reportes de ventas y calidad del CSV. Usa palabras clave para seleccionar calidad y genera un reporte de ventas en los demás casos. Consulta el [registro de limitaciones](limitaciones.md) para ver su origen y efecto.

### Ejemplos

#### E-03. Reporte de ventas de noviembre de 2026

```bash
curl -s -X POST http://127.0.0.1:8000/consultas -H 'Content-Type: application/json' -d '{"pregunta": "Cuanto se vendio en noviembre de 2026?"}'
```

```powershell
@'
import httpx2
r = httpx2.request('POST', 'http://127.0.0.1:8000/consultas', json={'pregunta': 'Cuanto se vendio en noviembre de 2026?'})
print(r.status_code, r.text)
'@ | python -
```

Respuesta HTTP **200**.

```json
{
  "respuesta": {
    "tipo_reporte": "ventas",
    "resumen": "Ventas totales en 2026-11: 300; pedidos: 2.",
    "periodo": "2026-11",
    "metricas": {
      "ventas_totales": 300,
      "cantidad_pedidos": 2
    }
  },
  "fuentes": [
    "data/ventas_prueba.csv"
  ]
}
```

#### E-04. Falta el campo pregunta

```bash
curl -s -X POST http://127.0.0.1:8000/consultas -H 'Content-Type: application/json' -d '{"question": "ventas de noviembre"}'
```

```powershell
@'
import httpx2
r = httpx2.request('POST', 'http://127.0.0.1:8000/consultas', json={'question': 'ventas de noviembre'})
print(r.status_code, r.text)
'@ | python -
```

Respuesta HTTP **422**.

```json
{
  "codigo": "entrada_invalida",
  "mensaje": "La petición no cumple el formato esperado.",
  "campos": [
    {
      "campo": "pregunta",
      "problema": "Field required"
    }
  ]
}
```

#### E-05. El archivo de ventas no está disponible

Ejemplo ejecutado con el CSV de ventas ausente en un directorio temporal.

```bash
curl -s -X POST http://127.0.0.1:8000/consultas -H 'Content-Type: application/json' -d '{"pregunta": "Reporte de calidad"}'
```

```powershell
@'
import httpx2
r = httpx2.request('POST', 'http://127.0.0.1:8000/consultas', json={'pregunta': 'Reporte de calidad'})
print(r.status_code, r.text)
'@ | python -
```

Respuesta HTTP **500**.

```json
{
  "codigo": "error_interno",
  "mensaje": "Ocurrió un error inesperado."
}
```

#### E-08. Reporte de calidad del CSV de prueba

```bash
curl -s -X POST http://127.0.0.1:8000/consultas -H 'Content-Type: application/json' -d '{"pregunta": "Reporte de calidad del archivo"}'
```

```powershell
@'
import httpx2
r = httpx2.request('POST', 'http://127.0.0.1:8000/consultas', json={'pregunta': 'Reporte de calidad del archivo'})
print(r.status_code, r.text)
'@ | python -
```

Respuesta HTTP **200**.

```json
{
  "respuesta": {
    "tipo_reporte": "calidad",
    "resumen": "Se procesaron 2 filas y se rechazaron 2.",
    "periodo": "2026-11",
    "metricas": {
      "filas_analizadas": 4,
      "filas_procesadas": 2,
      "filas_rechazadas": 2,
      "duplicados": 1,
      "valores_faltantes": 1,
      "valores_invalidos": 0
    }
  },
  "fuentes": [
    "data/ventas_prueba.csv"
  ]
}
```

#### E-09. Ventas de un período sin datos

```bash
curl -s -X POST http://127.0.0.1:8000/consultas -H 'Content-Type: application/json' -d '{"pregunta": "Ventas de 2020-01"}'
```

```powershell
@'
import httpx2
r = httpx2.request('POST', 'http://127.0.0.1:8000/consultas', json={'pregunta': 'Ventas de 2020-01'})
print(r.status_code, r.text)
'@ | python -
```

Respuesta HTTP **200**.

```json
{
  "respuesta": {
    "tipo_reporte": "ventas",
    "resumen": "No hay datos de ventas para 2020-01.",
    "periodo": "2020-01",
    "metricas": {}
  },
  "fuentes": [
    "data/ventas_prueba.csv"
  ]
}
```

## Formato de los errores

Los manejadores HTTP comunes devuelven los campos de `ErrorRespuesta`. La respuesta 503 de `/salud` informa la configuración y el motivo en su propio cuerpo.

| Campo | Descripción |
|---|---|
| `codigo` | Código estable que identifica el tipo de error. |
| `mensaje` | Explicación segura y legible del error. |
| `campos` | Detalles de validación, si el error corresponde a entradas. |

### Ejemplos de errores de enrutamiento

#### E-06. La ruta no existe

```bash
curl -s http://127.0.0.1:8000/ruta-inexistente
```

```powershell
@'
import httpx2
r = httpx2.request('GET', 'http://127.0.0.1:8000/ruta-inexistente')
print(r.status_code, r.text)
'@ | python -
```

Respuesta HTTP **404**.

```json
{
  "codigo": "no_encontrado",
  "mensaje": "No existe la ruta solicitada."
}
```

#### E-07. El método no está permitido

```bash
curl -s http://127.0.0.1:8000/consultas
```

```powershell
@'
import httpx2
r = httpx2.request('GET', 'http://127.0.0.1:8000/consultas')
print(r.status_code, r.text)
'@ | python -
```

Respuesta HTTP **405**.

```json
{
  "codigo": "metodo_no_permitido",
  "mensaje": "El método no está permitido en esta ruta."
}
```
