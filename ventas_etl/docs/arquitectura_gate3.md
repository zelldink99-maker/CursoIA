# Ficha funcional y arquitectura de VentasETL

## Problema y alcance

Operadores y analistas comerciales reciben archivos Excel con formatos, hojas y columnas variables. Revisar filas y conciliar cifras manualmente obliga a repetir el trabajo cada vez que cambia el archivo o el período. El objetivo de esta entrega es que un operador pueda cargar un libro, explicar sus rechazos y publicar las filas válidas, y que un analista pueda reproducir el total desde el panel, el detalle y la exportación.

La unidad documentada es la venta completada o pagada en CLP enteros. Los casos de devolución y anulación quedan excluidos de las métricas. Las cifras de aceptación pertenecen a archivos sintéticos. La entrega carece de un estudio de tiempos de usuarios en producción.

| Requisito | Aceptación observable |
|---|---|
| Cargar, revisar y validar Excel | Vista por hoja y mapeo. El archivo con errores separa 2 aceptadas y 4 rechazadas. |
| Publicar con idempotencia | Un reintento de la publicación válida reutiliza la ejecución. |
| Consultar y exportar | Noviembre de 2026 concilia CLP 44.000 y 3 órdenes. El Excel y PDF corresponden al mismo filtro. |
| Responder con evidencia | El chat usa agregados con ejecuciones de origen. `ayuda:` cita archivo y sección o se abstiene. |
| Operar con acceso controlado | Sesión, organización, roles y token de formulario gobiernan las rutas correspondientes. |
| Trazar una petición | La API devuelve `X-Trace-Id`. El mismo identificador aparece en el log técnico. |
| Conservar la operación local | Las métricas funcionan con el proveedor deshabilitado. El diagnóstico explícito responde 503 si Gemini carece de configuración. |

## Recorrido de un archivo y de una consulta

```mermaid
flowchart LR
    UI[React: operador o analista] --> API[FastAPI: sesión, rol y contrato]
    API --> ETL[Excel: hoja, mapeo y validación]
    ETL --> DB[(PostgreSQL: publicación y auditoría)]
    ETL --> Archivo[(Volumen de archivos)]
    API --> Filtro[Filtro de entrada y traza]
    Filtro -->|Consulta de ventas| SQL[Agregados y filtros SQL]
    SQL --> DB
    SQL -->|Intención y agregados| Gemini[Gemini opcional]
    SQL --> Reporte[Panel, Excel y PDF]
    Filtro -->|Prefijo ayuda| RAG[Recuperación léxica por secciones]
    RAG --> Manual[Manual Markdown versionado]
    RAG --> Cita[Pasaje con cita o abstención]
```

Las decisiones D-08 y D-09 registran este diseño. El laboratorio [Gate 2](../../src/GATE_2) conserva la recuperación semántica, el agente, las evaluaciones y la instrumentación experimental. La aplicación usa el filtro compartido de `servicio/seguridad.py`, el reconocimiento de períodos en español de `servicio/logica.py` y su propio corpus documentado. [Registro de decisiones](../../docs/decisiones.md).

La traza técnica almacena ruta, método, estado, modo y duración. El historial de chat almacena la consulta y su respuesta bajo la cuenta que las creó. El usuario puede borrar una sesión de chat. La narrativa del proveedor puede contener errores de interpretación, por lo que la interfaz conserva los agregados calculados como evidencia. [Riesgos](../../docs/matriz_riesgos_bloque43.md). [Limitaciones](../../docs/limitaciones.md).

## API de la aplicación

FastAPI expone el contrato desplegado en `/openapi.json`. Los errores HTTP usan `codigo`, `mensaje` y `trace_id`, con `campos` cuando hay errores de validación. `detail` preserva el mensaje que usan clientes anteriores. El [README de VentasETL](../README.md) explica el arranque y las credenciales de la demo.

| Ruta | Uso |
|---|---|
| `GET /api/v1/salud` | Comprueba la base y declara el modo de IA configurado. |
| `POST /api/v1/uploads` | Recibe un Excel. Requiere rol de operador o administrador. |
| `POST /api/v1/etl/validate` | Devuelve la revisión de filas sin publicarlas. |
| `POST /api/v1/etl/runs` | Publica una carga de forma idempotente. |
| `GET /api/v1/analytics/summary` | Calcula métricas, filtros y ejecuciones de origen. |
| `GET /api/v1/reports/{kind}` | Exporta la selección en Excel o PDF. |
| `POST /api/v1/chat/sessions` | Consulta ventas o ayuda documental bajo la sesión autenticada. |
| `GET /api/v1/ai/status?requerir_gemini=true` | Devuelve 503 si la configuración de Gemini está ausente. |

La referencia generada de los bloques anteriores describe el [servicio CSV de soporte](../../docs/api.md). La matriz de pruebas de ese servicio conserva su propia numeración y sus escenarios.
