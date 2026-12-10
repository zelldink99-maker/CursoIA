# Referencia de la API

Documento generado por `generar_api_md.py` desde OpenAPI y respuestas reales del servicio.

Dirección base local: `http://127.0.0.1:8000`. Los comandos `curl` usan sintaxis de Bash.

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

### Ejemplos

#### E-01. El servicio está listo

```bash
curl -s http://127.0.0.1:8000/salud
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

### Ejemplos

#### E-03. Reporte de ventas de noviembre de 2026

```bash
curl -s -X POST http://127.0.0.1:8000/consultas -H 'Content-Type: application/json' -d '{"pregunta": "Cuanto se vendio en noviembre de 2026?"}'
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

Respuesta HTTP **500**.

```json
{
  "codigo": "error_interno",
  "mensaje": "Ocurrió un error inesperado."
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

Respuesta HTTP **405**.

```json
{
  "codigo": "metodo_no_permitido",
  "mensaje": "El método no está permitido en esta ruta."
}
```
