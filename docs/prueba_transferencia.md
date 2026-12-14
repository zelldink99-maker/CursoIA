# Prueba de transferencia

**Lector:** Pendiente de confirmar.

**Meta:** Llegar a la primera respuesta en 30 minutos o menos con un máximo de 0 preguntas al autor.

Huella del registro: 16720500dcfa

## Antes de la sesión

Comprueba que `git status --short` esté vacío, ejecuta `python -m scripts.documentacion.generar_api_md --comprobar` y `python -m scripts.entrega.probar_en_frio`, y comparte el commit probado con una persona nueva en el proyecto.

La persona usa el [README](../README.md) y la [referencia de la API](api.md). Cronometra desde el inicio de la clonación. Observa en silencio. Si pasan dos minutos sin avance, registra lo ocurrido y deja que pregunte. Anota una observación por cada pregunta al autor. Registra el tiempo de la primera respuesta y continúa con las cinco tareas.

| Tarea | Criterio de finalización |
|---|---|
| 1. Arrancar el servicio | GET /salud devuelve HTTP 200 y estado `ok`. |
| 2. Consultar las ventas de noviembre de 2026 | Obtiene un total de 300, dos pedidos y la fuente del CSV. |
| 3. Consultar la calidad del CSV | Identifica dos filas procesadas y dos rechazadas. |
| 4. Provocar un error | Envía un cuerpo sin `pregunta` e identifica el 422 y el campo que debe corregir. |
| 5. Hacer dos preguntas propias de ventas o calidad | Contrasta los resultados con los casos de referencia. |

Clasifica lo observado como documentación, entorno, expectativa o producto. Comprueba las correcciones en los archivos y vincula los hallazgos de producto a una limitación. Repite la sesión con los documentos actualizados, idealmente con otra persona.

## Preparación técnica

| Revisión | Evidencia en el proyecto |
|---|---|
| Campos de salud | [docs/api.md](../docs/api.md) · Campos de la respuesta |
| Ejemplos compatibles con PowerShell | [docs/api.md](../docs/api.md) · En Windows PowerShell |
| Diagnóstico del 503 | [docs/api.md](../docs/api.md) · Si aparece un 503 |
| Resultado de calidad del CSV | [docs/api.md](../docs/api.md) · Reporte de calidad del CSV de prueba |
| Alternativa para solicitudes JSON | [README.md](../README.md) · los bloques de Python de la referencia para enviar JSON |

## Pasadas

Pendiente la primera sesión con un compañero.

## Observaciones

Las observaciones se registrarán durante la sesión.
