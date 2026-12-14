# Decisiones de arquitectura

El [README](../README.md) resume las decisiones vigentes de la API de reportes y la cadena de soporte. Si una decisión cambia, conserva su identificador, márcala como reemplazada y crea otra con un identificador nuevo.

## D-01 Recuperación de soporte por coincidencias léxicas

- **Estado:** vigente
- **Contexto:** La cadena simulada usa dos fragmentos del manual y sus resultados deben poder repetirse sin credenciales.
- **Decisión:** Buscar cadenas de texto en minúsculas dentro de la pregunta. Los fragmentos elegidos pasan a la cadena de soporte.
- **Alternativas descartadas:** Los embeddings requieren un índice y un modelo adicional. La búsqueda de texto completo añade infraestructura y seguiría necesitando reglas para consultas ambiguas.
- **Costo:** Una paráfrasis o una pregunta en otro idioma puede quedar sin coincidencias y una palabra ambigua puede recuperar el fragmento equivocado. Ver [LIM-02 y LIM-06](limitaciones.md).

## D-02 Modelo simulado por omisión y respaldo explícito

- **Estado:** vigente
- **Contexto:** La cadena local de soporte debe funcionar con resultados repetibles aunque el proveedor esté indisponible.
- **Decisión:** Usar `MODELO=simulado` por omisión. Si se solicita `real` y está indisponible, el respaldo requiere `PERMITIR_RESPALDO=1`. `/salud` informa el modelo seleccionado o devuelve 503. VentasETL configura su proveedor Gemini aparte.
- **Alternativas descartadas:** Exigir siempre un proveedor externo impediría una ejecución sin clave. Un respaldo automático ocultaría el fallo del modelo solicitado.
- **Costo:** Quien pide el modelo real sin respaldo puede recibir un 503. La integración real de la cadena local de soporte queda pendiente. Ver [respaldos](respaldos.md).

## D-03 Contratos en los bordes y errores HTTP comunes

- **Estado:** vigente
- **Contexto:** Las entradas inválidas y los fallos internos requieren un diagnóstico consistente para el cliente.
- **Decisión:** Validar la pregunta con Pydantic y los intercambios de la cadena con contratos internos. Los manejadores comunes usan `codigo`, `mensaje` y detalles `campos` cuando aplican. El 503 de `/salud` tiene su propio cuerpo.
- **Alternativas descartadas:** Validar solo en el endpoint dejaría sin detectar contratos rotos dentro de la cadena. Mensajes libres por ruta obligarían a los clientes a interpretar formatos distintos.
- **Costo:** Hay esquemas que mantener en varios bordes y algunos detalles de validación usan los mensajes en inglés de Pydantic.

## D-04 Seguridad en capas y fundamentación por reglas

- **Estado:** vigente
- **Contexto:** La entrada, el contexto recuperado y la respuesta generada requieren controles independientes.
- **Decisión:** Filtrar preguntas y fragmentos, limpiar la salida, comprobar su respaldo y registrar metadatos de los hallazgos. Mantener la revisión manual anotada en las sondas.
- **Alternativas descartadas:** Una instrucción en el prompt depende de que el modelo la siga. Un filtro aplicado solo a la pregunta deja sin revisar los fragmentos y la salida.
- **Costo:** Las reglas tienen cobertura parcial ante variantes de entrada y afirmaciones sin respaldo. La revisión manual consume tiempo y cubre una muestra. Ver [LIM-03 a LIM-05](limitaciones.md).

## D-05 API e interfaz en dos contenedores

- **Estado:** vigente
- **Contexto:** El despliegue de demostración debe mantener las credenciales en el servicio que las consume.
- **Decisión:** Ejecutar `api` e `interfaz` como servicios separados en `compose.yaml`. La interfaz consulta a la API por la red interna y espera su comprobación de salud.
- **Alternativas descartadas:** Una imagen única uniría los ciclos de despliegue y la configuración de ambos procesos. Una interfaz estática servida desde la API eliminaría esta separación en la demostración.
- **Costo:** Hay dos imágenes que construir y diagnosticar. La interfaz depende del arranque saludable de la API.

## D-06 Referencia de API generada con peticiones ejecutables

- **Estado:** vigente
- **Contexto:** Al cambiar un esquema o una respuesta, los ejemplos escritos a mano pueden quedar viejos.
- **Decisión:** Generar la referencia desde OpenAPI y ejecutar las peticiones contra FastAPI en memoria. Usar `--comprobar` para detectar desfases.
- **Alternativas descartadas:** Mantener ejemplos manuales exige repetir la misma actualización en cada cambio. Publicar solo Swagger deja sin el recorrido reproducible en Bash y PowerShell.
- **Costo:** Cada nueva operación pública necesita un ejemplo. La generación requiere las dependencias de prueba y datos reproducibles.

## D-07 Reportes deterministas desde CSV

- **Estado:** vigente
- **Contexto:** Las cifras de ventas y calidad deben poder verificarse contra el archivo local.
- **Decisión:** Validar las filas, calcular métricas con Python y devolver la fuente del CSV. Las palabras clave seleccionan calidad y el camino predeterminado es ventas.
- **Alternativas descartadas:** Un modelo generativo podría devolver cifras que no coinciden con el archivo. Una consulta libre requeriría definir y mantener un lenguaje o un clasificador adicional.
- **Costo:** Los reportes cubren las métricas implementadas sobre ese CSV. Las preguntas fuera del dominio pueden devolver un reporte de ventas. Ver [LIM-01](limitaciones.md).

## D-08 Métricas transaccionales y explicación opcional

- **Estado:** vigente
- **Contexto:** El usuario necesita conciliar ventas publicadas y entender los filtros con acceso controlado por organización.
- **Decisión:** Validar Excel antes de publicar en PostgreSQL, usar consultas deterministas para métricas y exportaciones, y enviar a Gemini solo agregados y una intención reconocida. La narrativa tiene respaldo local ante fallas del proveedor.
- **Alternativas descartadas:** Enviar filas completas a Gemini aumentaría la exposición de datos y dificultaría conciliar cifras. Usar hojas como almacén operativo reduciría el control de concurrencia y auditoría.
- **Costo:** Se mantiene una base, migraciones y un volumen de archivos. La narrativa depende de la disponibilidad del proveedor y sus agregados no explican causas.

## D-09 Ayuda documental con citas y traza de petición

- **Estado:** vigente
- **Contexto:** Las preguntas de operación necesitan una fuente versionada y una respuesta que pueda contrastarse con el manual.
- **Decisión:** Enrutar el prefijo `ayuda:` a una búsqueda local, devolver el texto seleccionado con archivo y sección, y abstenerse cuando no hay evidencia. Asignar una traza por petición y registrar estado y modo sin guardar el texto en el log técnico.
- **Alternativas descartadas:** Generar ayuda de memoria podría dar instrucciones inexistentes. Usar un servicio vectorial para este manual corto agregaría dependencias al arranque local. El laboratorio Gate 2 conserva el RAG semántico.
- **Costo:** La persona debe seleccionar la ruta de ayuda y algunas consultas sin coincidencia se quedan sin evidencia. Ver [LIM-07](limitaciones.md).
